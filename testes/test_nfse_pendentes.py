"""Lista de pendentes do Cecomtur (ADR-22). Dados inventados (ADR-05): CPF 111.444.777-35."""
import datetime
from pathlib import Path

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


def _email(hora="10:07:00", previa="Enviado por: maria@exemplo.com.br <mailto:maria@exemplo.com.br>", **extra):
    return {"id": f"em-{hora}", "caixa": "cecomtur@exemplo.com.br", "de": "formulario@exemplo.com.br", "nome": "Formulário", "assunto": "Solicitação NF - Cecomtur",
            "pasta": "entrada", "hotel": "CECOMTUR", "classes": ["formulario"], "pc": "DESKTOP-DO-JOAO", "lido": False,
            "quando": f"2026-12-12T{hora}", "previa": previa, **extra}


def test_caixa_de_entrada_liga_o_email_ao_pedido_pelo_hospede_e_pela_hora():
    fila = [_pedido()]   # formulário às 10:00 de 12/12
    r = nfse_pendentes.montar_da_caixa([_email()], fila, CFG)
    assert [p["nome"] for p in r["pendentes"]] == ["Maria Exemplo da Silva"] and r["pendentes"][0]["na_caixa"]["pc"] == "DESKTOP-DO-JOAO"
    assert (r["sem_pedido"], r["ja_tem_nf"], r["emails"]) == (0, 0, 1)


def test_caixa_ignora_outros_hoteis_outras_pastas_e_conversas_de_hospede_e_conta_o_que_nao_achou():
    fila = [_pedido()]
    emails = [_email(hotel="OUTRO HOTEL"), _email(pasta="enviados"), _email(classes=["pedido_nf"]),
              _email(previa="Enviado por: ninguem@exemplo.com.br"), _email(hora="18:30:00")]   # sem pedido; e 8 h depois do formulário
    r = nfse_pendentes.montar_da_caixa(emails, fila, CFG)
    assert r["pendentes"] == [] and r["emails"] == 2 and r["sem_pedido"] == 2


def test_caixa_dois_emails_do_mesmo_pedido_viram_uma_linha_e_pedido_com_nf_nao_aparece():
    fila = [_pedido(), _pedido(nfs=["3310"], situacao=dados.CONCLUIDA, x=1,
                               campos=[("Nome Tomador", "Joao Exemplo")]) | {"email": "joao@exemplo.com.br"}]
    emails = [_email(), _email(hora="10:12:00"), _email(previa="Enviado por: joao@exemplo.com.br", hora="10:05:00")]
    r = nfse_pendentes.montar_da_caixa(emails, fila, CFG)
    assert len(r["pendentes"]) == 1 and r["emails"] == 3 and r["ja_tem_nf"] == 1
    assert len(r["pendentes"][0]["na_caixa"]["emails"]) == 2   # os dois e-mails do mesmo pedido: o Delete exclui os dois


def test_itens_pedidos_e_valor_escrito_so_leem_o_formulario():
    assert nfse_pendentes.itens_pedidos("Valor Diárias Hospedagem, Valor Estacionamento") == {"diarias": True, "consumo": False, "estacionamento": True}
    assert nfse_pendentes.itens_pedidos("Valor Consumo") == {"diarias": False, "consumo": True, "estacionamento": False}
    assert nfse_pendentes.itens_pedidos("") is None
    lido = nfse_pendentes.valor_escrito
    assert (lido("700"), lido("123.45"), lido("1.234"), lido("1234,50"), lido("R$ 99."), lido("0"), lido("abc"), lido("")) == (700.0, 123.45, 1234.0, 1234.5, 99.0, None, None, None)


def test_descricao_que_pede_estacionamento_separado():
    itens = {"diarias": True, "consumo": False, "estacionamento": True}
    pede = nfse_pendentes.pede_estacionamento_separado
    assert pede("Preciso de duas notas: diárias e estacionamento separadas", itens)
    assert pede("Estacionamento em nota separada, por favor", itens)
    assert not pede("Estacionamento: placa ABC1D23", itens)                      # fala do estacionamento, mas não pede separar
    assert not pede("Duas notas separadas, uma para cada hóspede", itens)       # separar, mas não é do estacionamento
    assert not pede("Estacionamento em nota separada", {"diarias": True, "consumo": False, "estacionamento": False})   # não marcou estacionamento


def test_emails_informados_acha_pelo_documento_e_pelo_nome():
    fila = [{"hotel": "Cecomtur", "aba": "Cecomtur", "email": "h@exemplo.com", "data": "2026-12-01",
             "campos": [["Nome Tomador", "Fulano de Tal"], ["Documento Tomador", "111.444.777-35"]]}]
    r = nfse_pendentes.emails_informados(fila, {}, [{"chave": "a", "doc": "11144477735", "nome": ""},
                                                    {"chave": "b", "doc": "", "nome": "FULANO DE TAL"}, {"chave": "c", "doc": "1", "nome": "Outro"}])
    assert r == {"a": "h@exemplo.com", "b": "h@exemplo.com"}


def test_pendentes_dos_outros_hoteis_vem_pela_caixa_de_cada_um_e_marcados():
    cecomtur = _email()
    caixa = "notafiscal@outrohotel.example"
    outro = {**_email(), "id": "outro", "caixa": caixa, "hotel": "OUTRO"}
    fila = [_pedido(), _pedido(chave="x", hotel="Outro", aba="Outro")]
    caixas = {caixa: "Outro"}
    outros = nfse_pendentes.outros_hoteis([{"id": "outro", "caixa": caixa, "nome": "Hotel Outro"}, {"id": "sumido", "caixa": "nao@existe"}], caixas)
    assert [o[0] for o in outros] == ["outro"]
    emails = [cecomtur, outro]
    r = nfse_pendentes.juntar_hoteis(nfse_pendentes.montar_da_caixa(emails, fila, CFG), emails, fila, CFG, outros)
    assert sorted((p["chave"], p.get("hotel_id", "")) for p in r["pendentes"]) == sorted([(_pedido()["chave"], ""), ("x", "outro")])
    assert r["emails"] == 2


# Rondonópolis e Bahia (15/12/2026): o e-mail do formulário traz "Operador: <e-mail do hotel>", não o do hóspede.
CAIXA_OUTRO = "notafiscal@outrohotel.example"
CFG_OUTRO = {"nfse": {"pendentes_hotel": "Outro", "pendentes_dias": 30}}
PREVIA_OPERADOR = "Solicitações de Nota Fiscal Operador: recepcao@outrohotel.example · Fulano 12/12/2026 10:07 · 1 hóspede Hotel Solicitações OUTRO"


def _email_operador(hora="10:07:00", **extra):
    return _email(hora=hora, previa=PREVIA_OPERADOR, caixa=CAIXA_OUTRO, hotel="OUTRO", **extra)


def test_email_do_operador_liga_so_pela_hora_quando_ha_um_pedido_na_janela():
    fila = [_pedido(hotel="Outro", x=1), _pedido(hotel="Outro", data="2026-12-11", x=2)]   # formulário às 10:00 de 12/12; outro no dia anterior
    r = nfse_pendentes.montar_da_caixa([_email_operador()], fila, CFG_OUTRO, caixa=CAIXA_OUTRO)
    assert [p["nome"] for p in r["pendentes"]] == ["Maria Exemplo da Silva"] and (r["sem_pedido"], r["emails"]) == (0, 1)


def test_email_do_operador_com_dois_pedidos_na_janela_ou_nenhum_nao_e_ligado():
    dois = [_pedido(hotel="Outro", x=1), _pedido(hotel="Outro", x=2) | {"carimbo": "12/12/2026 10:10:00"}]
    r = nfse_pendentes.montar_da_caixa([_email_operador()], dois, CFG_OUTRO, caixa=CAIXA_OUTRO)
    assert r["pendentes"] == [] and r["sem_pedido"] == 1                      # na dúvida, não adivinha
    r = nfse_pendentes.montar_da_caixa([_email_operador(hora="18:30:00")], [_pedido(hotel="Outro", x=1)], CFG_OUTRO, caixa=CAIXA_OUTRO)
    assert r["pendentes"] == [] and r["sem_pedido"] == 1                      # 8 horas depois do formulário


def test_o_cecomtur_continua_so_pelo_endereco_do_hospede():
    r = nfse_pendentes.montar_da_caixa([_email(previa=PREVIA_OPERADOR)], [_pedido()], CFG)
    assert r["pendentes"] == [] and r["sem_pedido"] == 1


def test_pede_divisao_so_quando_o_hospede_escreveu():
    f = nfse_pendentes.pede_divisao
    assert f("Quero dividir a nota em duas") and f("", "nota separada para o acompanhante") and f("", "", "usar outro CPF para o consumo")
    assert not f("Nota das diárias, obrigado") and not f("", "") and not f(None)


def test_hotel_cuja_caixa_ainda_nao_esta_no_cadastro_nao_some_calado_e_a_resposta_conta_por_hotel():
    caixa = "notafiscal@novohotel.example"
    # a caixa não está no cadastro de hotéis: vale o nome da ficha de NFS-e
    outros = nfse_pendentes.outros_hoteis([{"id": "novo", "caixa": caixa, "nome": "Hotel Novo"}], {})
    assert [(o[0], o[2], o[3]) for o in outros] == [("novo", "Hotel Novo", "Hotel Novo")]
    # e sem nome nenhum continua de fora
    assert nfse_pendentes.outros_hoteis([{"id": "novo", "caixa": caixa}], {}) == []
    emails = [_email(), {**_email(), "id": "n1", "caixa": caixa, "hotel": "NOVO"}]
    fila = [_pedido()]
    r = nfse_pendentes.juntar_hoteis(nfse_pendentes.montar_da_caixa(emails, fila, CFG), emails, fila, CFG, outros)
    assert set(r["por_hotel"]) == {"cecomtur", "novo"}
    assert r["por_hotel"]["novo"]["emails"] == 1 and r["por_hotel"]["novo"]["sem_pedido"] == 1


def test_conferir_marca_o_email_do_formulario_como_lido():
    """Abrir o pedido para conferir pede o 'lido' dos e-mails dele na Caixa de Entrada (o PC dono marca no Outlook)."""
    fonte = (Path(__file__).resolve().parents[1] / "app_react" / "src" / "telas" / "notas" / "Pendentes.jsx").read_text(encoding="utf-8")
    assert '"/api/correio/evento", { ids, acao: "LIDO" }' in fonte
    assert "marcarEmailsComoLidos(p);" in fonte.split("export function abrirPedido")[1][:200]


def test_emissao_leva_o_identificador_do_pedido():
    pasta = Path(__file__).resolve().parents[1] / "app_react" / "src" / "telas" / "notas"
    assert "pedido_id: idDoPedido" in (pasta / "Emitir.jsx").read_text(encoding="utf-8")
    assert "pedido_id: n.chave" in (pasta / "EmitirLote.jsx").read_text(encoding="utf-8")


def test_nomes_de_situacao_vem_de_um_lugar_so():
    """Pendentes, Emitir e Histórico usam os mesmos nomes (status.js): nada de 'Sem resposta: consultar' ou 'falta conferir' escritos à mão."""
    pasta = Path(__file__).resolve().parents[1] / "app_react" / "src" / "telas" / "notas"
    status = (pasta / "status.js").read_text(encoding="utf-8")
    for texto in ("A conferir", "Em andamento", "Conferida", "Enviando", "Emitida", "Em dúvida", "Cancelada"):
        assert f'texto: "{texto}"' in status
    for tela in ("Pendentes.jsx", "Emitir.jsx", "Historico.jsx"):
        fonte = (pasta / tela).read_text(encoding="utf-8")
        assert 'from "./status.js"' in fonte, tela
        assert "Sem resposta: consultar" not in fonte and "falta conferir" not in fonte and "Falta conferir" not in fonte, tela
