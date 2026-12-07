"""O registro (log) de tudo deste PC, para a faxina na aba Agentes do Smith (07/12/2026, pedido do João: "quero ver o log de
tudo... algo para mim fazer uma faxina... ver onde está o erro").

Lê os arquivos de logs/ (cada programa tem o seu: Painel, conferente, robô, atualização, janela), junta numa lista só,
do mais novo para o mais antigo, e agrupa o que se repete ("este erro aconteceu 412 vezes, a primeira e a última").
Só leitura: nada é apagado nem mudado. Só o administrador vê (a rota fica junto de /api/agentes, depois da checagem).
Os registros já saem sem e-mail de hóspede (log_util mascara); mesmo assim a tela é só do administrador.
"""
import datetime
import os
import re
import threading

from sistema.log_util import PASTA_LOGS

# arquivo -> como a tela chama
ARQUIVOS = [("painel.log", "Painel (servidor e telas)"), ("conferente.log", "Conferente (Outlook e NF)"),
            ("solicitacoes_nf.log", "Robô (cópia e envio)"), ("atualizacao.log", "Atualização do PC"),
            ("janela.log", "Janela do app"), ("identidade.log", "Identidade do PC")]
ROTULO = dict(ARQUIVOS)
MODULO_PADRAO = {"atualizacao.log": "atualizador", "janela.log": "app_janela", "identidade.log": "identidade"}
LER_NO_MAXIMO = 3_000_000          # bytes do fim de cada arquivo (e do .1, se o atual for curto)
TEXTO_MAX, DETALHE_MAX = 600, 40

_CABECA = re.compile(r"^(?:\[TESTE\] )?(\d\d)/(\d\d)/(\d{4}) (\d\d):(\d\d):(\d\d) (?:(DEBUG|INFO|WARNING|ERROR|CRITICAL) )?(?:\[([^\]]+)\] )?(.*)$")
NIVEL = {"DEBUG": "info", "INFO": "info", "WARNING": "aviso", "ERROR": "erro", "CRITICAL": "erro"}
_SEM_NIVEL_ERRO = re.compile(r"\b(erro|falh|exception|traceback)", re.I)

_cache = {}   # caminho -> (mtime, tamanho, entradas)
_trava = threading.Lock()


def _ler_fim(caminho):
    try:
        tam = os.path.getsize(caminho)
        with open(caminho, "rb") as f:
            if tam > LER_NO_MAXIMO:
                f.seek(tam - LER_NO_MAXIMO)
                f.readline()   # a primeira linha pode ter vindo cortada
            return f.read().decode("utf-8", errors="replace")
    except OSError:
        return ""


def _parse(texto, arquivo):
    entradas, atual = [], None
    for linha in texto.splitlines():
        m = _CABECA.match(linha)
        if not m:
            if atual is not None and linha.strip() and len(atual["detalhe"]) < DETALHE_MAX:
                atual["detalhe"].append(linha.rstrip()[:300])   # continuação: traceback, linhas longas
            continue
        dd, mm, aaaa, h, mi, s, nivel, nome, msg = m.groups()
        if nivel:
            n = NIVEL[nivel]
        else:
            n = "aviso" if _SEM_NIVEL_ERRO.search(msg) else "info"
        atual = {"quando": f"{aaaa}-{mm}-{dd} {h}:{mi}:{s}", "nivel": n, "modulo": (nome or MODULO_PADRAO.get(arquivo, arquivo[:-4])).strip(),
                 "arquivo": arquivo, "texto": msg.strip()[:TEXTO_MAX], "detalhe": []}
        entradas.append(atual)
    return entradas


def _entradas_do(arquivo):
    base = PASTA_LOGS / arquivo
    todas = []
    for caminho in (base.with_name(arquivo + ".1"), base):   # o .1 (mais velho) antes: a lista fica em ordem
        try:
            st = os.stat(caminho)
        except OSError:
            continue
        chave = str(caminho)
        with _trava:
            c = _cache.get(chave)
        if c and c[0] == st.st_mtime and c[1] == st.st_size:
            todas += c[2]
            continue
        ent = _parse(_ler_fim(caminho), arquivo)
        with _trava:
            _cache[chave] = (st.st_mtime, st.st_size, ent)
        todas += ent
    return todas


def assinatura(texto):
    """O mesmo erro com números, horas, nomes entre aspas ou ids diferentes vira uma coisa só."""
    t = re.sub(r"'[^']{0,80}'|\"[^\"]{0,80}\"", "'…'", texto)
    t = re.sub(r"\b[0-9a-f]{8,}\b", "#", t, flags=re.I)
    t = re.sub(r"\d+([.,:/-]\d+)*", "#", t)
    return t[:180]


def ler(desde_horas=24, nivel="", modulo="", arquivo="", busca="", limite=300, agora=None):
    agora = agora or datetime.datetime.now()
    corte = (agora - datetime.timedelta(hours=float(desde_horas or 24))).strftime("%Y-%m-%d %H:%M:%S")
    arquivos, todas = [], []
    for nome, rotulo in ARQUIVOS:
        ent = [e for e in _entradas_do(nome) if e["quando"] >= corte]
        existe = (PASTA_LOGS / nome).exists()
        arquivos.append({"nome": nome, "rotulo": rotulo, "existe": existe, "linhas": len(ent),
                         "erros": sum(e["nivel"] == "erro" for e in ent), "avisos": sum(e["nivel"] == "aviso" for e in ent),
                         "ultima": ent[-1]["quando"] if ent else ""})
        todas += ent
    todas.sort(key=lambda e: e["quando"])

    por_modulo, grupos = {}, {}
    for e in todas:
        pm = por_modulo.setdefault(e["modulo"], {"erros": 0, "avisos": 0, "infos": 0, "ultimo": "", "ultimo_erro": None})
        pm[{"erro": "erros", "aviso": "avisos", "info": "infos"}[e["nivel"]]] += 1
        pm["ultimo"] = e["quando"]
        if e["nivel"] == "erro":
            pm["ultimo_erro"] = {"quando": e["quando"], "texto": e["texto"]}
        if e["nivel"] in ("erro", "aviso"):
            k = (e["modulo"], e["nivel"], assinatura(e["texto"]))
            g = grupos.get(k)
            if g is None:
                grupos[k] = {"modulo": e["modulo"], "nivel": e["nivel"], "arquivo": e["arquivo"], "vezes": 1, "primeiro": e["quando"],
                             "ultimo": e["quando"], "texto": e["texto"], "detalhe": e["detalhe"]}
            else:
                g.update(vezes=g["vezes"] + 1, ultimo=e["quando"], texto=e["texto"], detalhe=e["detalhe"] or g["detalhe"])
    ordem_grupos = sorted(grupos.values(), key=lambda g: (g["nivel"] != "erro", -g["vezes"], g["ultimo"]))

    b = (busca or "").strip().lower()
    filtradas = [e for e in reversed(todas)
                 if (not nivel or e["nivel"] == nivel) and (not modulo or e["modulo"] == modulo) and (not arquivo or e["arquivo"] == arquivo)
                 and (not b or b in e["texto"].lower() or b in e["modulo"].lower() or any(b in d.lower() for d in e["detalhe"]))]
    return {
        "desde": corte, "agora": agora.strftime("%Y-%m-%d %H:%M:%S"), "arquivos": arquivos,
        "totais": {"erros": sum(e["nivel"] == "erro" for e in todas), "avisos": sum(e["nivel"] == "aviso" for e in todas), "linhas": len(todas)},
        "por_modulo": por_modulo,
        "grupos": [g for g in ordem_grupos if (not modulo or g["modulo"] == modulo) and (not arquivo or g["arquivo"] == arquivo)][:80],
        "achadas": len(filtradas),
        "linhas": filtradas[:max(1, min(int(limite or 300), 1000))],
    }
