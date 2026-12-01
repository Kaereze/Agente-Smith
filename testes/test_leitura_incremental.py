"""A volta do Painel só com o que mudou (01/12/2026): só pergunta a versão e lê as abas que mudaram. Só dados inventados."""

import app_servidor
from app_servidor import Estado
from central import backend_roteado as rot
from painel import app_dados as d
from painel.leitura_incremental import LeituraIncremental
from rede import rede_pcs
from servidor_central.armazem import Armazem
from conftest import CENTRAL, ESTRELA

CMD = "Comandos_PC"


class Relogio:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


class ServidorFalso:
    """Faz o que o servidor central faz: guarda abas, dá versão a cada gravação e conta o que foi lido."""

    def __init__(self, abas):
        self.abas = {n: [list(l) for l in v] for n, v in abas.items()}
        self.versoes = {n: 1 for n in abas}
        self.leituras = []         # [(nomes lidos, faixas)]
        self.perguntas_de_versao = 0
        self.falha_na_versao = False

    def gravar(self, aba, linhas):
        self.abas[aba] = [list(l) for l in linhas]
        self.versoes[aba] = self.versoes.get(aba, 0) + 1

    def ler_abas(self, planilha_id, nomes, faixas=None):
        self.leituras.append((list(nomes), dict(faixas or {})))
        return {n: [list(l) for l in self.abas[n]] for n in nomes if n in self.abas}, {n: "não existe" for n in nomes if n not in self.abas}

    def versoes_das_abas(self, planilha_id, nomes):
        self.perguntas_de_versao += 1
        if self.falha_na_versao:
            raise RuntimeError("servidor fora do ar")
        return {n: self.versoes.get(n, 0) for n in nomes if n != CMD}   # a aba de comandos mora no Google: sem versão

    def lidas(self):
        return [n for nomes, _ in self.leituras for n in nomes]


def _montar(**kw):
    s = ServidorFalso({"Status": [["a", "1"]], "Envios_NF": [["id"], ["E1"], ["E2"]], "PCs_Painel": [["pc"], ["X"]], CMD: [["id"]]})
    rel = Relogio()
    return s, rel, LeituraIncremental(rel, aba_comandos=CMD, **kw)


NOMES = ["Status", "Envios_NF", "PCs_Painel", CMD]


def test_sem_novidade_na_segunda_volta_nao_le_nenhuma_aba_do_servidor():
    s, rel, li = _montar()
    primeira, _ = li.ler(s, CENTRAL, NOMES)
    assert sorted(s.lidas()) == sorted(NOMES)                                    # 1ª volta: tudo
    rel.t += 15
    s.leituras.clear()
    segunda, erros = li.ler(s, CENTRAL, NOMES)
    assert s.leituras == [] and not erros                                       # nada lido
    assert {n: segunda[n] for n in ("Status", "Envios_NF", "PCs_Painel")} == {n: primeira[n] for n in ("Status", "Envios_NF", "PCs_Painel")}
    assert CMD not in segunda                                                   # comandos: só de 30 em 30 s
    assert li.ultima == {"lidas": 0, "guardadas": 3, "tudo": False}


def test_so_a_aba_que_mudou_e_lida_de_novo():
    s, rel, li = _montar()
    li.ler(s, CENTRAL, NOMES)
    s.gravar("PCs_Painel", [["pc"], ["X"], ["Y"]])
    rel.t += 15
    s.leituras.clear()
    lidas, _ = li.ler(s, CENTRAL, NOMES)
    assert s.lidas() == ["PCs_Painel"]
    assert lidas["PCs_Painel"] == [["pc"], ["X"], ["Y"]] and lidas["Envios_NF"] == [["id"], ["E1"], ["E2"]]


def test_a_cada_60_segundos_le_tudo_de_novo_mesmo_sem_mudar_a_versao():
    s, rel, li = _montar(tudo_a_cada=60)
    li.ler(s, CENTRAL, NOMES)
    rel.t += 59
    s.leituras.clear()
    li.ler(s, CENTRAL, NOMES)
    assert "Envios_NF" not in s.lidas()
    rel.t += 2
    li.ler(s, CENTRAL, NOMES)
    assert {"Status", "Envios_NF", "PCs_Painel", CMD} <= set(s.lidas())          # rede de segurança
    assert li.ultima["tudo"] is True


def test_banco_restaurado_com_versao_igual_e_dado_diferente_se_corrige_em_ate_60_segundos():
    s, rel, li = _montar(tudo_a_cada=60)
    li.ler(s, CENTRAL, NOMES)
    s.abas["Envios_NF"] = [["id"], ["OUTRO"]]                                    # mudou sem a versão subir
    rel.t += 15
    assert li.ler(s, CENTRAL, NOMES)[0]["Envios_NF"] == [["id"], ["E1"], ["E2"]]   # ainda a cópia (esperado, até a rede de segurança)
    rel.t += 60
    assert li.ler(s, CENTRAL, NOMES)[0]["Envios_NF"] == [["id"], ["OUTRO"]]


def test_forcar_le_tudo_inclusive_os_comandos():
    s, rel, li = _montar()
    li.ler(s, CENTRAL, NOMES)
    rel.t += 1
    s.leituras.clear()
    lidas, _ = li.ler(s, CENTRAL, NOMES, forcar=True)
    assert sorted(s.lidas()) == sorted(NOMES) and CMD in lidas


def test_sempre_ler_traz_a_aba_fresca_mesmo_sem_mudanca():
    s, rel, li = _montar()
    li.ler(s, CENTRAL, NOMES)
    rel.t += 15
    s.leituras.clear()
    li.ler(s, CENTRAL, NOMES, sempre_ler=("Envios_NF",))
    assert s.lidas() == ["Envios_NF"]


def test_aba_de_comandos_so_e_olhada_de_30_em_30_segundos():
    s, rel, li = _montar(comandos_a_cada=30)
    li.ler(s, CENTRAL, NOMES)
    for _ in range(2):
        rel.t += 14
        s.leituras.clear()
        assert CMD not in li.ler(s, CENTRAL, NOMES)[0]
    rel.t += 14                                                                   # 42 s depois da última leitura dela
    s.leituras.clear()
    assert CMD in li.ler(s, CENTRAL, NOMES)[0] and CMD in s.lidas()


def test_faixa_diferente_da_guardada_le_de_novo():
    s, rel, li = _montar()
    s.gravar("Tratamento", [["h"], ["1"], ["2"]])
    li.ler(s, CENTRAL, ["Tratamento"], {"Tratamento": "A2:H"})
    rel.t += 15
    s.leituras.clear()
    li.ler(s, CENTRAL, ["Tratamento"], {"Tratamento": "A2:H"})
    assert s.leituras == []                                                       # mesma faixa, mesma versão: guardada
    li.ler(s, CENTRAL, ["Tratamento"], {"Tratamento": "A3:H"})
    assert s.leituras == [(["Tratamento"], {"Tratamento": "A3:H"})]


def test_servidor_que_nao_responde_a_versao_cai_na_leitura_normal_sem_levantar_erro():
    s, rel, li = _montar()
    li.ler(s, CENTRAL, NOMES)
    s.falha_na_versao = True
    rel.t += 31                                                                   # (os comandos já estão na hora de novo)
    s.leituras.clear()
    lidas, erros = li.ler(s, CENTRAL, NOMES)
    assert sorted(s.lidas()) == sorted(NOMES) and not erros and "Status" in lidas


def test_aba_com_erro_nao_fica_guardada_e_volta_a_ser_pedida():
    s, rel, li = _montar()
    s.versoes["Sumida"] = 1
    _, erros = li.ler(s, CENTRAL, ["Sumida", "Status"])
    assert "Sumida" in erros
    s.gravar("Sumida", [["x"]])
    rel.t += 15
    s.leituras.clear()
    lidas, erros = li.ler(s, CENTRAL, ["Sumida", "Status"])
    assert s.lidas() == ["Sumida"] and lidas["Sumida"] == [["x"]] and not erros


def test_quem_recebe_pode_mexer_na_lista_sem_estragar_a_copia_guardada():
    s, rel, li = _montar()
    primeira, _ = li.ler(s, CENTRAL, NOMES)
    primeira["Envios_NF"].append(["lixo"])                                        # alguém acrescentou na lista recebida
    rel.t += 15
    segunda, _ = li.ler(s, CENTRAL, NOMES)
    assert segunda["Envios_NF"] == [["id"], ["E1"], ["E2"]]
    segunda["Envios_NF"].append(["lixo"])
    rel.t += 15
    assert li.ler(s, CENTRAL, NOMES)[0]["Envios_NF"] == [["id"], ["E1"], ["E2"]]


def test_gravacao_no_meio_da_leitura_nunca_deixa_a_copia_velha():
    """A versão é pedida antes da leitura: se alguém grava no meio, a cópia fica com a versão antiga e a próxima volta relê."""
    s, rel, li = _montar()
    li.ler(s, CENTRAL, NOMES)
    s.gravar("Status", [["a", "2"]])
    original = s.ler_abas

    def ler_com_gravacao_no_meio(pid, nomes, faixas=None):
        s.gravar("Status", [["a", "3"]])                                           # depois de a versão ser perguntada
        return original(pid, nomes, faixas)
    s.ler_abas = ler_com_gravacao_no_meio
    rel.t += 15
    li.ler(s, CENTRAL, NOMES)
    s.ler_abas = original
    rel.t += 15
    s.leituras.clear()
    lidas, _ = li.ler(s, CENTRAL, NOMES)
    assert lidas["Status"] == [["a", "3"]] and "Status" in s.lidas()


def test_backend_sem_versoes_le_tudo_a_cada_volta_como_sempre(planilha):
    li = LeituraIncremental(Relogio(), aba_comandos=CMD)
    for _ in range(3):
        lidas, erros = li.ler(planilha, CENTRAL, ["Status", ESTRELA])
        assert set(lidas) == {"Status", ESTRELA} and not erros
    assert planilha.leituras == 3


# ---- a garantia de que o servidor dá a esta leitura: toda gravação sobe a versão da aba
def test_toda_gravacao_do_servidor_sobe_a_versao_da_aba():
    """Se uma forma de gravar esquecesse de subir a versão, o Painel ficaria com a cópia velha até a rede de segurança."""
    a = Armazem()
    a.criar_aba_log(CENTRAL, "A", ["id"])
    versao = a.versoes_das_abas(CENTRAL, ["A"])["A"]
    gravacoes = {
        "anexar_linhas": lambda: a.anexar_linhas(CENTRAL, "A", [["1"]]),
        "escrever": lambda: a.escrever(CENTRAL, [("'A'!B1", "x")]),
        "inserir_no_topo": lambda: a.inserir_no_topo(CENTRAL, "A", [["2"]]),
        "substituir_aba": lambda: a.substituir_aba(CENTRAL, "A", [["id"], ["3"], ["4"]]),
        "apagar_linhas": lambda: a.apagar_linhas(CENTRAL, "A", 2, 3),
        "garantir_colunas": lambda: a.garantir_colunas(CENTRAL, "A", ["id", "novo"]),
        "apagar_aba": lambda: a.apagar_aba(CENTRAL, "A"),
    }
    for nome, gravar in gravacoes.items():
        gravar()
        nova = a.versoes_das_abas(CENTRAL, ["A"])["A"]
        assert nova > versao, nome
        versao = nova


# ---- o roteador devolve a versão só das abas do servidor
def test_roteado_responde_versao_so_das_abas_do_servidor_e_deixa_o_google_de_fora():
    google, api = Armazem(), Armazem()
    api.substituir_aba(CENTRAL, "Envios_NF", [["id"]])
    api.substituir_aba(CENTRAL, "Status", [["a"]])
    api.substituir_aba(CENTRAL, "Status", [["b"]])                                 # versão 2
    b = rot.BackendRoteado(google, api, CENTRAL)
    v = b.versoes_das_abas(CENTRAL, ["Status", "Envios_NF", CMD, "Hotel X (respostas)", "Status"])
    assert v == {"Status": 2, "Envios_NF": 1}
    assert b.versoes_das_abas(CENTRAL, [CMD]) == {}                                # só Google: nada a perguntar ao servidor
    assert b.versoes_das_abas("outra-planilha", ["Status"]) == {}


# ---- dentro do Estado
class ServidorDaPlanilha:
    """A PlanilhaFalsa dos testes vestida de servidor: versão sobe a cada gravação (menos nas abas do Google)."""

    def __init__(self, planilha):
        self._p, self.versoes, self.lidas = planilha, {}, []
        for nome in ("escrever", "anexar_linhas", "substituir_aba", "inserir_no_topo", "apagar_linhas", "criar_aba_log", "criar_aba_status"):
            setattr(self, nome, self._com_versao(getattr(planilha, nome)))

    def _com_versao(self, f):
        def novo(planilha_id, *a, **k):
            r = f(planilha_id, *a, **k)
            alvo = a[0] if a and isinstance(a[0], str) else None
            if alvo:
                self.versoes[alvo] = self.versoes.get(alvo, 0) + 1
            for endereco, _ in (a[0] if a and isinstance(a[0], list) else []):
                self.versoes[str(endereco).split("!")[0].strip("'")] = self.versoes.get(str(endereco).split("!")[0].strip("'"), 0) + 1
            return r
        return novo

    def __getattr__(self, nome):
        return getattr(self._p, nome)

    def ler_abas(self, planilha_id, nomes, faixas=None):
        self.lidas.append(list(nomes))
        return self._p.ler_abas(planilha_id, nomes, faixas)

    def versoes_das_abas(self, planilha_id, nomes):
        return {n: self.versoes.get(n, 0) for n in nomes if n not in (CMD,) and "(respostas)" not in n and n != ESTRELA
                and n in self._p.planilhas.get(planilha_id, {})}


def test_estado_com_servidor_nao_baixa_de_novo_o_que_nao_mudou(cfg, planilha):
    rel = Relogio()
    srv = ServidorDaPlanilha(planilha)
    e = Estado(srv, cfg, relogio=rel)
    e.atualizar()
    assert any(ESTRELA in nomes for nomes in srv.lidas)                           # 1ª volta: tudo
    sol = e.solicitacoes[0]
    antes = len(e.solicitacoes)
    rel.t += 15
    e.atualizar()                                                                 # a Tratamento passa de "inteira" para "só o fim" (faixa nova)
    srv.lidas.clear()
    rel.t += 3
    e.atualizar()
    lidas_na_volta = [n for nomes in srv.lidas for n in nomes]
    assert d.ABA_TRATAMENTO not in lidas_na_volta and "Status" not in lidas_na_volta  # nada mudou: nada de aba do servidor
    assert rede_pcs.ABA_COMANDOS not in lidas_na_volta                            # comandos: ainda não deu 30 s
    assert len(e.solicitacoes) == antes
    planilha.anexar_linhas(CENTRAL, d.ABA_TRATAMENTO, [d.evento(d.agora(), "Clara", "PC", ESTRELA, sol["carimbo"], sol["email"], d.NF, "700")])
    srv.versoes[d.ABA_TRATAMENTO] = srv.versoes.get(d.ABA_TRATAMENTO, 0) + 1
    srv.lidas.clear()
    rel.t += 15
    e.atualizar()
    assert d.ABA_TRATAMENTO in [n for nomes in srv.lidas for n in nomes]
    assert e.estados[sol["chave"]]["nfs"] == ["700"]                              # a linha nova entrou


def test_estado_le_tudo_quando_e_pedido_recarregar(cfg, planilha):
    rel = Relogio()
    srv = ServidorDaPlanilha(planilha)
    e = Estado(srv, cfg, relogio=rel)
    e.atualizar()
    srv.lidas.clear()
    rel.t += 15
    e.atualizar(completo=True)
    assert d.ABA_TRATAMENTO in [n for nomes in srv.lidas for n in nomes] and ESTRELA in [n for nomes in srv.lidas for n in nomes]


def test_estado_recebe_os_ajustes_novos_com_os_valores_de_fabrica(cfg, planilha):
    e = Estado(planilha, cfg)
    assert e.leitura_incremental.tudo_a_cada == 120 and e.leitura_incremental.comandos_a_cada == 30
    assert e.leitura_incremental.aba_comandos == rede_pcs.ABA_COMANDOS == CMD
    assert app_servidor.Estado.atualizar                                          # (a volta chama o leitor novo)
