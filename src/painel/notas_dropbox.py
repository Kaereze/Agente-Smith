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


def contar(pastas, desde, listar=_listar, horas=None):
    """-> {agente: {"AAAA-MM-DD": quantas}} das notas (arquivos "NF …pdf") salvas de `desde` em diante; None se nenhuma pasta abriu.
    horas: se vier um dict, é preenchido com {agente: {"AAAA-MM-DD": [24 contagens, uma por hora]}} (o hora a hora do e-mail, 07/12/2026)."""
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
            salvo = datetime.datetime.fromtimestamp(mtime)
            dia = salvo.date()
            if dia >= desde:
                por_dia[dia.isoformat()] = por_dia.get(dia.isoformat(), 0) + 1
                if horas is not None:
                    horas.setdefault(agente, {}).setdefault(dia.isoformat(), [0] * 24)[salvo.hour] += 1
    return saida if achou else None


class Contagem:
    """A contagem guardada. `fixo` serve à demonstração e aos testes (dados prontos, sem pasta)."""

    def __init__(self, pastas, listar=_listar, relogio=time.monotonic):
        self.pastas, self.listar, self.relogio = list(pastas or []), listar, relogio
        self.fixo, self.guardada, self.lendo = None, None, False   # guardada = (quando, dados)
        self.horas = {}                    # a mesma leitura, por hora: {agente: {dia: [24]}}
        self.lock = threading.Lock()

    def _ler(self):
        desde = datetime.date.today() - datetime.timedelta(days=JANELA_DIAS)
        horas = {}
        dados = contar(self.pastas, desde, self.listar, horas)
        with self.lock:
            self.guardada, self.horas, self.lendo = (self.relogio(), dados), horas, False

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


def por_hora(horas, ini, ate):
    """[24] notas salvas em cada hora, somando os agentes, de `ini` a `ate` (AAAA-MM-DD). None sem leitura por hora."""
    if not horas:
        return None
    total = [0] * 24
    for por_dia in horas.values():
        for dia, contagens in por_dia.items():
            if ini <= dia <= ate:
                total = [a + b for a, b in zip(total, contagens)]
    return total


def resumo(dados, rel):
    """As notas por agente no período do relatório e no anterior. -> {"disponivel", "por_agente", "total", "total_anterior"}."""
    if not dados:
        return {"disponivel": False}

    def soma(por_dia, a, b):
        return sum(n for dia, n in por_dia.items() if a <= dia <= b)
    def ini_de(ag):   # relatório do fim de semana: Bernardo e Clara começam na sexta
        return (rel.get("ini_agente") or {}).get(ag, rel["ini"])

    def antes(ag):
        if not rel.get("bloco"):
            return rel["ini_anterior"]
        return (datetime.date.fromisoformat(ini_de(ag)) - datetime.timedelta(days=7)).isoformat()
    por = {ag: {"total": soma(pd, ini_de(ag), rel["ate"]), "anterior": soma(pd, antes(ag), rel["fim_anterior"])} for ag, pd in dados.items()}
    return {"disponivel": True, "por_agente": por, "total": sum(v["total"] for v in por.values()),
            "total_anterior": sum(v["anterior"] for v in por.values())}


def aplicar(rel, dados):
    """"NF emitidas" passa a ser SÓ a das pastas de cada agente (João, 03/12/2026): troca os números de NF do relatório (por
    agente, totais, período anterior e dia a dia) pelos das pastas. Por hotel não há como saber pela pasta: a NF por hotel sai.
    Sem leitura das pastas neste PC, fica a conta do Mail Analytics. -> True se trocou."""
    nd = rel.get("nf_dropbox") or {}
    if not dados or not nd.get("disponivel"):
        return False
    for lado, chave in (("por_agente", "total"), ("anterior", "anterior")):
        for agente, v in (rel.get(lado) or {}).items():
            v["nfs"] = (nd["por_agente"].get(agente) or {}).get(chave, 0)
    for alvo, chave in (("total", "total"), ("total_anterior", "total_anterior")):
        if rel.get(alvo) is not None:
            rel[alvo]["nfs"] = nd[chave]
    for linha in (rel.get("serie") or []) + (rel.get("por_dia") or []):
        linha["nfs"] = sum(por_dia.get(linha["dia"], 0) for por_dia in dados.values())
    for hotel in (rel.get("hoteis") or []) + (rel.get("hoteis_todos") or []):
        hotel.pop("nfs", None)
        hotel.pop("nfs_ant", None)
    rel["nf_origem"] = "pastas"
    return True
