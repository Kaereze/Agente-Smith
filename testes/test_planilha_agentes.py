"""A planilha de divisão de hotéis manda no agente: lida em blocos, reconhecida pelo e-mail, com travas contra estrago."""
from central import planilha_agentes as pa

PLANILHA = [["x", "AGENTE", "CIDADE", "E-MAIL", ".", "x", "AGENTE", "CIDADE"],
            ["", "JOÃO", "RAMAL 1", "", "", "", "CLARA", "RAMAL 2"],
            ["1", "BITON", "A", "biton@x.com", "", "1", "BRAZ", "B", "braz@x.com"],
            ["2", "BAHIA", "A", "bahia@x.com", "", "", "", "", ""],
            [],
            ["", "CAMILA", "RAMAL 3", ""],
            ["1", "DOCAS", "A", "Docas@x.com "]]
CENTRAL = [["BITON", "biton@x.com", "João"], ["BRAZ", "braz@x.com", "Clara"], ["BAHIA", "bahia@x.com", "João"], ["DOCAS", "docas@x.com", "Clara"]]
CFG = {"planilha_agentes": {"ativo": True, "id": "PL", "aba": "DIV", "minimo_hoteis": 3, "maximo_mudancas": 2}}


class Backend:
    def __init__(self, linhas):
        self.linhas, self.escritas = linhas, []

    def ler_abas(self, planilha, nomes):
        assert planilha == "PL"
        return {nomes[0]: self.linhas}, {}

    def escrever(self, planilha, celulas):
        assert planilha == "CENTRAL"   # a planilha do analista nunca é escrita
        self.escritas += celulas


def rodar(linhas, central=CENTRAL, cfg=CFG):
    b, guardado = Backend(linhas), []
    ok = pa.sincronizar(b, "CENTRAL", cfg, central, "Cadastro_Hoteis", guardado.append)
    return ok, b.escritas, (guardado or [{}])[-1]


def test_le_os_blocos_lado_a_lado_e_um_embaixo_do_outro():
    achados, problemas = pa.ler_blocos(PLANILHA)
    assert not problemas and {e: a for e, (_h, a) in achados.items()} == {
        "biton@x.com": "João", "braz@x.com": "Clara", "bahia@x.com": "João", "docas@x.com": "Camila"}


def test_muda_so_o_agente_do_hotel_que_mudou():
    ok, escritas, rel = rodar(PLANILHA)
    assert ok and len(escritas) == 1 and escritas[0][0].endswith("!C4") and escritas[0][1] == "Camila"
    assert rel["mudou"] == ["DOCAS: Clara → Camila"] and rel["hoteis"] == 4
    ok, escritas, rel = rodar(PLANILHA, [*CENTRAL[:3], ["DOCAS", "docas@x.com", "Camila"]])
    assert not ok and not escritas and rel["mudou"] == []


def test_as_travas_nao_deixam_aplicar():
    for linhas, trecho in (([["", "JOÃO"], ["1", "BITON", "A", "biton@x.com"]], "só reconheci 1"),
                           (PLANILHA + [["", "BERNARDO"], ["1", "BITON", "A", "biton@x.com"]], "aparece com João e com Bernardo")):
        ok, escritas, rel = rodar(linhas)
        assert not ok and not escritas and trecho in rel["erro"]
    todos_errados = [[h, e, "Ninguém"] for h, e, _a in CENTRAL]
    ok, escritas, rel = rodar(PLANILHA, todos_errados)
    assert not ok and not escritas and "de uma vez" in rel["erro"]
    assert rodar(PLANILHA, cfg={})[:2] == (False, [])                      # desligada: nem lê


def test_a_troca_vai_tambem_para_o_operador_do_mail_analytics():
    ma = [["Nome", "Email", "Operador"], ["BITON", "biton@x.com", "João"], ["DOCAS", "docas@x.com", "Clara"], ["OUTRO", "o@x.com", "Clara"]]

    class ComMA(Backend):
        def ler_abas(self, planilha, nomes):
            return ({nomes[0]: self.linhas if planilha == "PL" else ma}, {})

        def escrever(self, planilha, celulas):
            self.escritas += [(planilha, *c) for c in celulas]
    cfg = {"planilha_agentes": {**CFG["planilha_agentes"], "mail_analytics": True}, "mail_analytics_planilha": "MA"}
    b, guardado = ComMA(PLANILHA), []
    assert pa.sincronizar(b, "CENTRAL", cfg, CENTRAL, "Cadastro_Hoteis", guardado.append)
    assert [(p, c.split("!")[1], v) for p, c, v in b.escritas] == [("CENTRAL", "C4", "Camila"), ("MA", "C3", "Camila")]
    assert guardado[-1]["mudou_mail_analytics"] == ["DOCAS: Clara → Camila"]
    ma[0] = ["Hotel", "Dono"]                                    # formato do Mail Analytics mudou: nada é gravado em lugar nenhum
    b = ComMA(PLANILHA)
    assert not pa.sincronizar(b, "CENTRAL", cfg, CENTRAL, "Cadastro_Hoteis", guardado.append) and not b.escritas
    assert "formato" in guardado[-1]["erro"]
