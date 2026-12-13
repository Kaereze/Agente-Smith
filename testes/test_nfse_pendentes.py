"""Lista de pendentes do Cecomtur (ADR-22). Dados inventados (ADR-05): CPF 111.444.777-35."""
import datetime

from painel import app_dados as dados, nfse_pendentes

HOJE = datetime.date(2026, 12, 13)


def _pedido(hotel="Cecomtur", data="2026-12-12", nfs=(), situacao=dados.AGUARDANDO_ENVIO, campos=None, **extra):
    base = [("Nome Tomador", "Maria Exemplo da Silva"), ("Documento Tomador", "111.444.777-35"), ("CEP", "88010-000"),
            ("Telefone para contato", "(48) 99999-0000"), ("Check-in da Hospedagem", "10/12/2026"),
            ("Check-out da Hospedagem", "12/12/2026"), ("Valor da Nota Fiscal", "R$ 700,00")]
    return {"chave": f"{hotel}|{data}|{len(extra)}", "hotel": hotel, "aba": f"Solicitação Nota Fiscal ({hotel}) (respostas)",
            "data": data, "carimbo": f"{data[8:]}/12/2026 10:00:00", "email": "maria@exemplo.com.br", "nfs": list(nfs),
            "situacao": situacao, "partes": 1, "dono": "", "campos": campos if campos is not None else base, **extra}


CFG = {"nfse": {"pendentes_hotel": "Cecomtur", "pendentes_dias": 30}}


def test_so_o_cecomtur_sem_nf_e_recente():
    fila = [_pedido(), _pedido(hotel="Outro Hotel"), _pedido(nfs=["3310"], situacao=dados.CONCLUIDA, data="2026-12-11"),
            _pedido(data="2026-10-01", x=1)]
    saida = nfse_pendentes.montar(fila, CFG, HOJE)
    assert len(saida) == 1 and saida[0]["nome"] == "Maria Exemplo da Silva"


def test_campos_vem_da_planilha_e_o_valor_e_so_dica():
    p = nfse_pendentes.montar([_pedido()], CFG, HOJE)[0]
    assert (p["doc"], p["cep"], p["telefone"]) == ("11144477735", "88010000", "48999990000")
    assert (p["checkin"], p["checkout"]) == ("10/12/2026", "12/12/2026")
    assert p["valor_informado"] == "R$ 700,00" and "valor" not in p   # a tela nunca recebe um "valor" pronto


def test_sem_nome_tomador_usa_o_titular_da_reserva():
    campos = [("Nome do Titular da Reserva", "Joao Exemplo"), ("CPF do Titular da Reserva", "111.444.777-35")]
    p = nfse_pendentes.montar([_pedido(campos=campos)], CFG, HOJE)[0]
    assert p["nome"] == "Joao Exemplo" and p["doc"] == "11144477735"


def test_mais_novo_primeiro_e_config_estranha_nao_quebra():
    fila = [_pedido(data="2026-12-10", a=1), _pedido(data="2026-12-12", b=1)]
    assert [p["data"] for p in nfse_pendentes.montar(fila, {"nfse": {"pendentes_dias": "abc"}}, HOJE)] == ["2026-12-12", "2026-12-10"]
    assert nfse_pendentes.configuracao({"nfse": {"pendentes_dias": 9999}})[1] == 180
