"""Notas fiscais emitidas por agente e por dia, contadas nas pastas do Dropbox (pedido do usuário, 02/12/2026).

Cada agente salva as notas que emite numa pasta do Dropbox ("PC 1 - JOÃO\\2026 - JOÃO" etc., as mesmas de `dropbox_notas.pastas`
do config). A Gerência conta aqui os arquivos "NF 495 - NOME - 95459.pdf" pelo DIA em que o arquivo foi salvo.

- SÓ LEITURA e sem abrir nenhum PDF: usa só o nome e a data do arquivo que a própria listagem da pasta já traz.
- Uma pasta tem uns 8 mil arquivos: a contagem fica guardada 10 minutos; passado isso, a tela recebe a guardada e uma
  linha de fundo conta de novo (a tela nunca espera a pasta).
- Pasta que este PC não tem (Dropbox fora do ar, outro lugar) simplesmente não conta: o relatório mostra que não há leitura.
"""
import datetime
import os
import re
import threading
import time
import unicodedata

CACHE_SEGUNDOS = 600
JANELA_DIAS = 75          # o mês atual, o anterior (para comparar) e uma folga
AGENTES = {"JOAO": "João", "CLARA": "Clara", "CRISTIAN": "Cristian", "BERNARDO": "Bernardo", "CAMILA": "Camila"}
_PASTA = re.compile(r"PC\s*\d+\s*-\s*([^\\/]+)", re.I)


def agente_da_pasta(pasta):
    """'...\\PC 1 - JOÃO\\2026 - JOÃO' -> 'João' (None se a pasta não é de um agente conhecido)."""
    m = _PASTA.search(str(pasta))
    if not m:
        return None
    nome = unicodedata.normalize("NFKD", m.group(1)).encode("ascii", "ignore").decode().upper().split()
    return AGENTES.get(nome[0]) if nome else None


def _listar(pasta):
    """[(nome, mtime)] dos arquivos da pasta, ou None se a pasta não existe neste PC. Só a listagem: nada é aberto."""
    try:
        return [(e.name, e.stat().st_mtime) for e in os.scandir(pasta) if e.is_file()]
    except OSError:
        return None


def contar(pastas, desde, listar=_listar):
    """-> {agente: {"AAAA-MM-DD": quantas}} das notas (arquivos "NF …pdf") salvas de `desde` em diante; None se nenhuma pasta abriu."""
    saida, achou = {}, False
    for pasta in pastas:
        agente = agente_da_pasta(pasta)
        arquivos = listar(pasta) if agente else None
        if arquivos is None:
            continue
        achou = True
        por_dia = saida.setdefault(agente, {})
        for nome, mtime in arquivos:
            baixo = nome.lower()
            if not (baixo.endswith(".pdf") and baixo.startswith("nf")):
                continue
            dia = datetime.date.fromtimestamp(mtime)
            if dia >= desde:
                por_dia[dia.isoformat()] = por_dia.get(dia.isoformat(), 0) + 1
    return saida if achou else None


class Contagem:
    """A contagem guardada. `fixo` serve à demonstração e aos testes (dados prontos, sem pasta)."""

    def __init__(self, pastas, listar=_listar, relogio=time.monotonic):
        self.pastas, self.listar, self.relogio = list(pastas or []), listar, relogio
        self.fixo, self.guardada, self.lendo = None, None, False   # guardada = (quando, dados)
        self.lock = threading.Lock()

    def _ler(self):
        desde = datetime.date.today() - datetime.timedelta(days=JANELA_DIAS)
        dados = contar(self.pastas, desde, self.listar)
        with self.lock:
            self.guardada, self.lendo = (self.relogio(), dados), False

    def dados(self):
        if self.fixo is not None:
            return self.fixo
        if not self.pastas:
            return None
        with self.lock:
            g = self.guardada
            velha = g is None or self.relogio() - g[0] > CACHE_SEGUNDOS
            if velha and g is not None and not self.lendo:
                self.lendo = True
                threading.Thread(target=self._ler, daemon=True).start()
        if g is None:                      # a primeira vez não tem guardada: conta agora (uns segundos, uma vez só)
            self._ler()
            return self.guardada[1]
        return g[1]


def resumo(dados, rel):
    """As notas por agente no período do relatório e no anterior. -> {"disponivel", "por_agente", "total", "total_anterior"}."""
    if not dados:
        return {"disponivel": False}

    def soma(por_dia, a, b):
        return sum(n for dia, n in por_dia.items() if a <= dia <= b)
    por = {ag: {"total": soma(pd, rel["ini"], rel["ate"]), "anterior": soma(pd, rel["ini_anterior"], rel["fim_anterior"])} for ag, pd in dados.items()}
    return {"disponivel": True, "por_agente": por, "total": sum(v["total"] for v in por.values()),
            "total_anterior": sum(v["anterior"] for v in por.values())}
