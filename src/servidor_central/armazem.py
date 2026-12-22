"""Armazém do servidor central: guarda as abas da "Planilha Central" num arquivo SQLite (24/11/2026, início da API).

Fala exatamente a mesma língua do `BackendGoogle` (central/sheets.py): mesmos métodos, mesmos argumentos, mesmas respostas.
Por isso o resto do Painel não precisa saber se atrás está o Google ou este servidor.

Como a planilha é guardada: cada linha é uma lista de textos (como o Google devolve, `FORMATTED_VALUE`). A linha 1 é o
cabeçalho, a 2 é a primeira de dados. O `planilha_id` separa uma planilha da outra (a Central, o Mail Analytics...).

Pontos que copiam o jeito do Google:
- ler devolve só até a última linha com algo; célula vazia no fim da linha não aparece;
- aba que não existe na leitura vai para o dicionário de erros, sem derrubar as outras;
- cada aba tem um **número de versão** que sobe a cada gravação; `esperar_mudanca` segura a chamada até a versão mudar (ou dar o
  tempo), e é assim que um PC "fica sabendo" de um pedido de envio no instante em que ele chega, sem perguntar de segundo em segundo;
- `anexar_linhas`, `apagar_linhas` e `inserir_no_topo` são atômicos (uma transação só): o que outro PC acrescentou no fim
  enquanto isso fica intacto. Aqui isso é de graça; no Google dependia de um pedido só.

Leitura fora da trava (22/12/2026, incidente das 11:27): ler e decodificar uma aba de 35 mil linhas acontecia com o banco trancado.
Com o notebook sem memória, as leituras formavam fila, cada PC desistia aos 20 s e pedia de novo, o servidor continuava lendo para
quem já tinha ido embora e o vigia encerrava tudo aos 2 min, em ciclo. Agora: (1) quem lê usa conexões próprias, só de leitura (o
WAL do SQLite deixa ler e gravar ao mesmo tempo); (2) no máximo `LEITORES` leituras de abas ao mesmo tempo; (3) pedido de quem já
desistiu é descartado; (4) a resposta é montada com o texto que já está no banco, sem decodificar linha por linha.

Inserir no topo sem renumerar (mesmo incidente): pôr UMA linha no topo do registro de envios regravava as 35 mil linhas dele, 2 a 3 s
com o banco trancado. Agora a linha `n` da aba fica guardada com o número `n + base` (tabela `bases`): inserir ou apagar no topo só
muda a base e o cabeçalho. Quem usa os métodos não percebe. Para voltar a um programa de antes disto, rodar `normalizar()` primeiro.
"""
import contextlib
import json
import queue
import re
import sqlite3
import threading
import time
import uuid

_CELULA = re.compile(r"^'((?:[^']|'')*)'!([A-Za-z]+)(\d+)$")           # 'Aba'!K5
_FAIXA = re.compile(r"^([A-Za-z]+)(\d*)(?::([A-Za-z]*)(\d*))?$")       # A100:H  ·  A1:C5  ·  A2


TEMPO_MAXIMO_DE_ESPERA = 25.0   # segundos que `esperar_mudanca` pode segurar uma chamada
LEITORES = 3                    # leituras de abas ao mesmo tempo, cada uma com a sua conexão; as outras esperam a vez
CONFERE_DESISTENCIA_A_CADA = 1.0   # segundos: quem espera a vez confere se o PC que pediu ainda está lá
_FORA = 10 ** 12                # número de linha que aba nenhuma alcança: por onde passam as linhas que estão mudando de número
ESPERA_DO_CHECKPOINT = 10.0     # segundos esperando as leituras em andamento terminarem para o WAL poder encolher


class ErroArmazem(Exception):
    """Pedido que o armazém não consegue atender (aba que não existe, endereço de célula inválido...)."""


class PedidoAbandonado(Exception):
    """Quem pediu já foi embora (passou do tempo dele e vai pedir de novo): ler para ninguém só atrasa os outros."""


def texto(valor):
    """O que o Google guardaria: números e textos viram texto; verdadeiro/falso viram TRUE/FALSE; nada vira vazio."""
    if valor is None:
        return ""
    if isinstance(valor, bool):
        return "TRUE" if valor else "FALSE"
    return str(valor)


def como_digitado(valor):
    """O que o Google guardaria se o valor fosse digitado na célula (USER_ENTERED): o apóstrofo do começo só serve para
    a planilha não converter o texto ("'031bbb2", "'26/11/2026 09:30") e não fica gravado. Sem isto o servidor guardava
    o apóstrofo, e o Painel achava que todo PC estava numa versão diferente da dele."""
    valor = texto(valor)
    return valor[1:] if valor.startswith("'") else valor


def coluna_para_indice(letras):
    """A -> 0, B -> 1, AA -> 26."""
    n = 0
    for c in letras.upper():
        n = n * 26 + (ord(c) - 64)
    return n - 1


def _sem_vazios_no_fim(linha):
    linha = list(linha)
    while linha and linha[-1] == "":
        linha.pop()
    return linha


class Armazem:
    def __init__(self, caminho=":memory:"):
        self._tranca = threading.RLock()
        self._con = sqlite3.connect(caminho, check_same_thread=False, isolation_level=None)   # transações à mão (BEGIN)
        self._con.execute("PRAGMA journal_mode=WAL")
        self._con.execute("PRAGMA synchronous=NORMAL")
        self._con.executescript("""
            CREATE TABLE IF NOT EXISTS abas (p TEXT NOT NULL, aba TEXT NOT NULL, PRIMARY KEY (p, aba));
            CREATE TABLE IF NOT EXISTS linhas (p TEXT NOT NULL, aba TEXT NOT NULL, n INTEGER NOT NULL, v TEXT NOT NULL,
                                               PRIMARY KEY (p, aba, n));
            CREATE TABLE IF NOT EXISTS bases (p TEXT NOT NULL, aba TEXT NOT NULL, b INTEGER NOT NULL, PRIMARY KEY (p, aba));
            CREATE TABLE IF NOT EXISTS versoes (p TEXT NOT NULL, aba TEXT NOT NULL, v INTEGER NOT NULL, PRIMARY KEY (p, aba));
            CREATE TABLE IF NOT EXISTS meta (chave TEXT PRIMARY KEY, valor TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS pedidos (id TEXT PRIMARY KEY, quando REAL NOT NULL, resultado TEXT NOT NULL);
            CREATE INDEX IF NOT EXISTS pedidos_quando ON pedidos (quando);
        """)
        self._fundo = 0   # quantas transações desta thread estão abertas uma dentro da outra (só mexe com a trava na mão)
        # A versão também fica na memória, com a sua própria trava: quem espera mudança nunca disputa a trava do banco com quem grava.
        self._versoes_na_memoria = {(p, a): v for p, a, v in self._con.execute("SELECT p, aba, v FROM versoes")}
        self._mudou = threading.Condition()
        self._tocadas = set()
        self._id = ""
        # Quem lê não passa pela trava de quem grava. Banco na memória (testes) só tem uma conexão: aí a leitura usa a principal.
        self._leitores, self._leve, self._tranca_leve = None, None, threading.Lock()
        if str(caminho) != ":memory:":
            self._leve = self._abrir_leitor(caminho)   # perguntas pequenas ("está vivo?", nomes das abas): nunca esperam uma leitura grande
            self._leitores = queue.LifoQueue()
            for _ in range(LEITORES):
                self._leitores.put(self._abrir_leitor(caminho))
        self.esperando = 0   # quantos PCs estão pendurados em esperar_mudanca agora (aparece em /v1/saude)

    # ---------------------------------------------------------------- conexões de leitura
    @staticmethod
    def _abrir_leitor(caminho):
        con = sqlite3.connect(caminho, check_same_thread=False, isolation_level=None)
        con.execute("PRAGMA query_only=ON")
        return con

    @contextlib.contextmanager
    def _leitura(self, desistiu=None):
        """Uma conexão de leitura com um retrato só do banco (todas as abas do pedido são do mesmo instante, como era com a trava)."""
        if self._leitores is None:
            with self._tranca:
                yield self._con
            return
        while True:
            try:
                con = self._leitores.get(timeout=CONFERE_DESISTENCIA_A_CADA if desistiu else None)
                break
            except queue.Empty:
                if desistiu():
                    raise PedidoAbandonado() from None
        try:
            if desistiu and desistiu():
                raise PedidoAbandonado()
            con.execute("BEGIN")
            try:
                yield con
            finally:
                if con.in_transaction:
                    con.execute("ROLLBACK")   # só leu: nada a confirmar; solta o retrato (senão o WAL nunca encolhe)
        finally:
            self._leitores.put(con)

    @contextlib.contextmanager
    def _leitura_leve(self):
        if self._leitores is None:
            with self._tranca:
                yield self._con
        else:
            with self._tranca_leve:
                yield self._leve

    def conferir_trava(self):
        """O vigia pede isto de tempos em tempos: só volta se a trava de quem grava sair, o banco responder e a fila de leitura andar."""
        with self._tranca:
            self._con.execute("SELECT 1 FROM abas LIMIT 1").fetchone()
        with self._leitura():
            pass

    # ---------------------------------------------------------------- base
    def _transacao(self):
        armazem = self

        class _T:
            def __enter__(self):
                armazem._tranca.acquire()
                if armazem._fundo:   # já há uma transação aberta nesta thread (executar_uma_vez): junta-se a ela, quem confirma é a de fora
                    armazem._fundo += 1
                    return
                try:
                    armazem._con.execute("BEGIN IMMEDIATE")
                except Exception:
                    armazem._tranca.release()
                    raise
                armazem._fundo = 1
                armazem._tocadas = set()

            def __exit__(self, tipo, valor, rastro):
                armazem._fundo -= 1
                if armazem._fundo:   # a de fora confirma (ou desfaz tudo, se o erro subir até ela)
                    armazem._tranca.release()
                    return
                tocadas = set()
                try:
                    armazem._con.execute("ROLLBACK" if tipo else "COMMIT")
                    if not tipo:
                        tocadas = armazem._tocadas
                finally:
                    armazem._tocadas = set()
                    armazem._tranca.release()
                if tocadas:   # fora da trava do banco: quem espera acorda e já enxerga o que foi gravado
                    with armazem._mudou:
                        for chave in tocadas:
                            armazem._versoes_na_memoria[chave] = armazem._versoes_na_memoria.get(chave, 0) + 1
                        armazem._mudou.notify_all()
        return _T()

    def _tocar(self, p, aba):
        """Marca que a aba mudou (dentro da transação): a versão sobe quando a gravação for confirmada."""
        if (p, aba) in self._tocadas:   # uma gravação = um passo de versão, mesmo que mexa em muitas linhas
            return
        self._con.execute("INSERT INTO versoes (p, aba, v) VALUES (?,?,1) ON CONFLICT(p, aba) DO UPDATE SET v = v + 1", (p, aba))
        self._tocadas.add((p, aba))

    def _existe(self, p, aba):
        return self._con.execute("SELECT 1 FROM abas WHERE p=? AND aba=?", (p, aba)).fetchone() is not None

    def _exigir(self, p, aba):
        if not self._existe(p, aba):
            raise ErroArmazem(f"A aba '{aba}' não existe")

    @staticmethod
    def _base(con, p, aba):
        """Quanto somar ao número da linha para achar onde ela está guardada (0 = no próprio número)."""
        r = con.execute("SELECT b FROM bases WHERE p=? AND aba=?", (p, aba)).fetchone()
        return r[0] if r else 0

    def _fim(self, p, aba):
        """Número da última linha que tem algo (0 se a aba está vazia)."""
        maior = self._con.execute("SELECT MAX(n) FROM linhas WHERE p=? AND aba=?", (p, aba)).fetchone()[0]
        return 0 if maior is None else maior - self._base(self._con, p, aba)

    def _deslocar(self, p, aba, a_partir_de, quantas):
        """Empurra (quantas > 0) ou puxa (quantas < 0) as linhas de `a_partir_de` em diante. Mexe no lado menor da aba: ou nelas mesmas,
        ou nas de cima no sentido contrário, mudando a base (no topo, isso é só o cabeçalho). Passa por números muito altos para a chave
        (aba, n) nunca bater com a de uma linha que ainda não andou."""
        base, fim = self._base(self._con, p, aba), self._fim(p, aba)
        if quantas == 0 or a_partir_de > fim:
            return
        corte = a_partir_de + base
        if a_partir_de - 1 < fim - a_partir_de + 1:   # há menos linhas acima do que daqui para baixo
            self._con.execute("INSERT INTO bases (p, aba, b) VALUES (?,?,?) ON CONFLICT(p, aba) DO UPDATE SET b = excluded.b",
                              (p, aba, base - quantas))
            self._con.execute("UPDATE linhas SET n = n + ? WHERE p=? AND aba=? AND n < ?", (_FORA - quantas, p, aba, corte))
        else:
            self._con.execute("UPDATE linhas SET n = n + ? WHERE p=? AND aba=? AND n >= ?", (_FORA + quantas, p, aba, corte))
        self._con.execute("UPDATE linhas SET n = n - ? WHERE p=? AND aba=? AND n >= ?", (_FORA, p, aba, _FORA // 2))

    def normalizar(self):
        """Volta toda aba a guardar a linha `n` com o número `n`. Só serve para voltar a um programa de antes de 22/12/2026."""
        with self._transacao():
            for p, aba, base in self._con.execute("SELECT p, aba, b FROM bases").fetchall():
                self._con.execute("UPDATE linhas SET n = n + ? WHERE p=? AND aba=?", (_FORA - base, p, aba))
                self._con.execute("UPDATE linhas SET n = n - ? WHERE p=? AND aba=?", (_FORA, p, aba))
            self._con.execute("DELETE FROM bases")

    def _gravar_linha(self, p, aba, n, linha, base=None):
        """base: para quem grava muitas linhas seguidas não perguntar de novo a cada uma."""
        guardada = n + (self._base(self._con, p, aba) if base is None else base)
        linha = _sem_vazios_no_fim(texto(c) for c in linha)
        if linha:
            self._con.execute("INSERT OR REPLACE INTO linhas (p, aba, n, v) VALUES (?,?,?,?)",
                              (p, aba, guardada, json.dumps(linha, ensure_ascii=False)))
        else:
            self._con.execute("DELETE FROM linhas WHERE p=? AND aba=? AND n=?", (p, aba, guardada))

    def _ler_linha(self, p, aba, n):
        r = self._con.execute("SELECT v FROM linhas WHERE p=? AND aba=? AND n=?", (p, aba, n + self._base(self._con, p, aba))).fetchone()
        return json.loads(r[0]) if r else []

    # ---------------------------------------------------------------- leitura
    def planilhas(self):
        with self._leitura_leve() as con:
            return [r[0] for r in con.execute("SELECT DISTINCT p FROM abas ORDER BY p")]

    def listar_abas(self, planilha_id):
        with self._leitura_leve() as con:
            return [r[0] for r in con.execute("SELECT aba FROM abas WHERE p=? ORDER BY rowid", (planilha_id,))]

    def ler_abas(self, planilha_id, nomes, faixas=None):
        """-> ({aba: linhas}, {aba: erro}). faixas: {aba: "A100:H"} lê só desta linha em diante (e só até esta coluna)."""
        with self._leitura() as con:
            lidas, erros = self._ler_cruas(con, planilha_id, nomes, faixas or {})
        return {nome: [json.loads(v) for v in linhas] for nome, linhas in lidas.items()}, erros

    def ler_abas_json(self, planilha_id, nomes, faixas=None, desistiu=None):
        """O mesmo que `ler_abas`, já em texto JSON (o que vai pela rede). Cada linha está guardada como JSON: juntar os textos dá
        exatamente a mesma resposta e gasta uma fração do processador. desistiu() -> True se o PC que pediu já foi embora."""
        with self._leitura(desistiu) as con:
            lidas, erros = self._ler_cruas(con, planilha_id, nomes, faixas or {})
        abas = ", ".join(f"{json.dumps(nome, ensure_ascii=False)}: [{', '.join(linhas)}]" for nome, linhas in lidas.items())
        return "[{" + abas + "}, " + json.dumps(erros, ensure_ascii=False) + "]"

    def _ler_cruas(self, con, planilha_id, nomes, faixas):
        """-> ({aba: [texto JSON de cada linha]}, {aba: erro})"""
        lidas, erros = {}, {}
        for nome in dict.fromkeys(nomes):
            if con.execute("SELECT 1 FROM abas WHERE p=? AND aba=?", (planilha_id, nome)).fetchone() is None:
                erros[nome] = f"A aba '{nome}' não existe"
                continue
            inicio, ultima_coluna = 1, None
            if nome in faixas:
                m = _FAIXA.match(faixas[nome].strip())
                if not m:
                    erros[nome] = f"faixa inválida: {faixas[nome]}"
                    continue
                inicio = int(m.group(2) or 1)
                ultima_coluna = coluna_para_indice(m.group(3)) if m.group(3) else None
            linhas, proxima, base = [], inicio, self._base(con, planilha_id, nome)
            for n, v in con.execute("SELECT n, v FROM linhas WHERE p=? AND aba=? AND n >= ? ORDER BY n", (planilha_id, nome, inicio + base)).fetchall():
                n -= base
                if n > proxima:   # linha sem nada no meio da aba não fica guardada: aparece vazia, como no Google
                    linhas.extend(["[]"] * (n - proxima))
                if ultima_coluna is not None:
                    v = json.dumps(_sem_vazios_no_fim(json.loads(v)[:ultima_coluna + 1]), ensure_ascii=False)
                linhas.append(v)
                proxima = n + 1
            lidas[nome] = linhas
        return lidas, erros

    def versoes_das_abas(self, planilha_id, nomes):
        """-> {aba: versão}. Aba que nunca foi gravada tem versão 0. Barato: não lê linha nenhuma."""
        with self._mudou:
            return {n: self._versoes_na_memoria.get((planilha_id, n), 0) for n in nomes}

    def esperar_mudanca(self, planilha_id, aba, versao_vista, segundos=20):
        """Segura a chamada até a aba mudar em relação a `versao_vista` (ou até dar o tempo) e devolve a versão de agora.
        Quem chega com uma versão velha recebe a atual na hora. O tempo máximo é de 25 s (a rede não gosta de pedido pendurado)."""
        limite = time.monotonic() + max(0.0, min(float(segundos), TEMPO_MAXIMO_DE_ESPERA))
        chave = (planilha_id, aba)
        with self._mudou:
            self.esperando += 1
            try:
                while self._versoes_na_memoria.get(chave, 0) == versao_vista:
                    restante = limite - time.monotonic()
                    if restante <= 0:
                        break
                    self._mudou.wait(restante)
                return self._versoes_na_memoria.get(chave, 0)
            finally:
                self.esperando -= 1

    # ---------------------------------------------------------------- escrita
    def escrever(self, planilha_id, atualizacoes):
        """atualizacoes = [("'Aba'!K5", valor), ...]"""
        if not atualizacoes:
            return
        with self._transacao():
            for endereco, valor in atualizacoes:
                m = _CELULA.match(str(endereco).strip())
                if not m:
                    raise ErroArmazem(f"endereço de célula inválido: {endereco}")
                aba, coluna, n = m.group(1).replace("''", "'"), coluna_para_indice(m.group(2)), int(m.group(3))
                self._exigir(planilha_id, aba)
                self._tocar(planilha_id, aba)
                linha = self._ler_linha(planilha_id, aba, n)
                linha += [""] * (coluna + 1 - len(linha))
                linha[coluna] = como_digitado(valor)
                self._gravar_linha(planilha_id, aba, n, linha)

    def criar_aba_status(self, planilha_id, nome, linhas):
        with self._transacao():
            self._criar(planilha_id, nome)
            for i, linha in enumerate(linhas, start=1):
                self._gravar_linha(planilha_id, nome, i, [como_digitado(c) for c in linha])

    def criar_aba_log(self, planilha_id, nome, cabecalho):
        with self._transacao():
            self._criar(planilha_id, nome)
            self._gravar_linha(planilha_id, nome, 1, cabecalho)

    def _criar(self, p, aba):
        if self._existe(p, aba):
            raise ErroArmazem(f"A aba '{aba}' já existe")
        self._con.execute("INSERT INTO abas (p, aba) VALUES (?,?)", (p, aba))
        self._tocar(p, aba)

    def inserir_no_topo(self, planilha_id, aba, linhas):
        """Põe as linhas logo abaixo do cabeçalho (a linha 2), empurrando o resto para baixo."""
        with self._transacao():
            self._exigir(planilha_id, aba)
            self._tocar(planilha_id, aba)
            self._deslocar(planilha_id, aba, 2, len(linhas))
            base = self._base(self._con, planilha_id, aba)
            for i, linha in enumerate(linhas):
                self._gravar_linha(planilha_id, aba, 2 + i, linha, base)

    def substituir_aba(self, planilha_id, aba, linhas):
        """Reescreve a aba inteira (cria se faltar)."""
        with self._transacao():
            if not self._existe(planilha_id, aba):
                self._con.execute("INSERT INTO abas (p, aba) VALUES (?,?)", (planilha_id, aba))
            self._tocar(planilha_id, aba)
            self._con.execute("DELETE FROM linhas WHERE p=? AND aba=?", (planilha_id, aba))
            self._con.execute("DELETE FROM bases WHERE p=? AND aba=?", (planilha_id, aba))
            for i, linha in enumerate(linhas, start=1):
                self._gravar_linha(planilha_id, aba, i, linha, 0)

    def garantir_colunas(self, planilha_id, aba, cabecalho):
        """Deixa o cabeçalho (linha 1) com as colunas pedidas; o que já havia além delas fica."""
        with self._transacao():
            self._exigir(planilha_id, aba)
            atual = self._ler_linha(planilha_id, aba, 1)
            if atual[:len(cabecalho)] != [texto(c) for c in cabecalho]:
                self._tocar(planilha_id, aba)
                self._gravar_linha(planilha_id, aba, 1, [texto(c) for c in cabecalho] + atual[len(cabecalho):])

    def anexar_linhas(self, planilha_id, aba, linhas):
        """Acrescenta no fim. Duas chamadas ao mesmo tempo nunca caem na mesma linha."""
        with self._transacao():
            self._exigir(planilha_id, aba)
            self._tocar(planilha_id, aba)
            n, base = self._fim(planilha_id, aba), self._base(self._con, planilha_id, aba)
            for linha in linhas:
                n += 1
                self._gravar_linha(planilha_id, aba, n, linha, base)

    def apagar_linhas(self, planilha_id, aba, inicio, fim, novas=None):
        """Apaga as linhas [inicio, fim) (1 = cabeçalho, 2 = 1ª de dados) e, no mesmo pedido, põe `novas` no lugar."""
        with self._transacao():
            self._exigir(planilha_id, aba)
            self._tocar(planilha_id, aba)
            base = self._base(self._con, planilha_id, aba)
            self._con.execute("DELETE FROM linhas WHERE p=? AND aba=? AND n >= ? AND n < ?", (planilha_id, aba, inicio + base, fim + base))
            self._deslocar(planilha_id, aba, fim, -(fim - inicio))
            if novas:
                self._deslocar(planilha_id, aba, inicio, len(novas))
                base = self._base(self._con, planilha_id, aba)
                for i, linha in enumerate(novas):
                    self._gravar_linha(planilha_id, aba, inicio + i, linha, base)

    def apagar_aba(self, planilha_id, aba):
        with self._transacao():
            self._exigir(planilha_id, aba)
            self._tocar(planilha_id, aba)
            self._con.execute("DELETE FROM linhas WHERE p=? AND aba=?", (planilha_id, aba))
            self._con.execute("DELETE FROM abas WHERE p=? AND aba=?", (planilha_id, aba))
            self._con.execute("DELETE FROM bases WHERE p=? AND aba=?", (planilha_id, aba))

    # ---------------------------------------------------------------- identidade e pedido repetido (troca de IP, 25/11/2026)
    def servidor_id(self):
        """Quem é este banco. Nasce na primeira vez e viaja junto com as cópias de segurança. Os PCs guardam o número para só
        aceitar de volta o MESMO servidor depois de uma troca de endereço (outro PC com a mesma chave não vale)."""
        if self._id:   # não muda com o servidor no ar: o teste de "está vivo?" não espera quem grava
            return self._id
        with self._tranca:
            linha = self._con.execute("SELECT valor FROM meta WHERE chave='servidor_id'").fetchone()
            if not linha:
                self._con.execute("INSERT OR IGNORE INTO meta (chave, valor) VALUES ('servidor_id', ?)", (uuid.uuid4().hex,))
                linha = self._con.execute("SELECT valor FROM meta WHERE chave='servidor_id'").fetchone()
            self._id = linha[0]
            return self._id

    def executar_uma_vez(self, id_pedido, funcao, guardar_horas=24):
        """Roda `funcao()` uma só vez por `id_pedido`. Se o MESMO pedido chegar de novo (o PC repetiu porque a resposta se perdeu na
        troca de endereço), devolve o resultado guardado em vez de gravar em dobro. A gravação e o registro do pedido são uma
        transação só: ou os dois valem ou nenhum. Erro não fica guardado: repetir um pedido que deu erro tenta de novo."""
        with self._transacao():
            guardado = self._con.execute("SELECT resultado FROM pedidos WHERE id=?", (id_pedido,)).fetchone()
            if guardado is not None:
                return json.loads(guardado[0])
            resultado = funcao()
            agora = time.time()
            self._con.execute("INSERT INTO pedidos (id, quando, resultado) VALUES (?,?,?)", (id_pedido, agora, json.dumps(resultado)))
            self._con.execute("DELETE FROM pedidos WHERE quando < ?", (agora - guardar_horas * 3600,))
            return resultado

    def copiar_para(self, caminho):
        """Cópia de segurança consistente, com o servidor no ar (API de backup do SQLite): nunca pega arquivo pela metade."""
        destino = sqlite3.connect(caminho)
        try:
            with self._tranca:
                self._con.backup(destino)
        finally:
            destino.close()

    def checkpoint(self):
        """Devolve as páginas do WAL para o banco principal e encolhe o arquivo do WAL (09/12/2026, achado: o WAL só
        cresce, e toda leitura fica um pouco mais pesada a cada dia; achado com 20 MB depois de só 9 dias no ar).
        10/12/2026: PASSIVE nunca encolheu de verdade este servidor — com 5 PCs + Painel sempre lendo, quase nunca dá
        a janela sem leitor que o PASSIVE exige, e o WAL ficou nos mesmos 20 MB dias depois do conserto. TRUNCATE
        espera os escritores (aqui dentro da própria trava do banco, então nunca há outro escritor Python) e, se
        conseguir, zera o arquivo do WAL; só não termina se outro processo tiver uma leitura aberta bem naquele
        instante (a próxima chamada, 10 min depois, tenta de novo). -> (travado?, páginas no WAL, páginas levadas).
        22/12/2026: as leituras deste servidor têm conexão própria, então espera antes as que estão em andamento."""
        parados = []
        try:
            limite = time.monotonic() + ESPERA_DO_CHECKPOINT
            while self._leitores is not None and len(parados) < LEITORES:
                try:
                    parados.append(self._leitores.get(timeout=max(0.0, limite - time.monotonic())))
                except queue.Empty:
                    break
            with self._tranca, self._tranca_leve:
                return tuple(self._con.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone())
        finally:
            for con in parados:
                self._leitores.put(con)

    def fechar(self):
        for _ in range(LEITORES if self._leitores is not None else 0):
            try:
                self._leitores.get(timeout=5).close()
            except queue.Empty:
                break
        if self._leve is not None:
            with self._tranca_leve:
                self._leve.close()
        with self._tranca:
            self._con.close()
