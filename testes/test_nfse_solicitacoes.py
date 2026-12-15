"""Leitor das solicitações de nota por e-mail (ADR-25): só o que está escrito; nada é calculado. Dados inventados."""
from painel import nfse_solicitacoes as s

AVISO = """Prezados, bom dia.
Solicito NF referente hospedagem abaixo.

Nome do Titular: MARIA DE EXEMPLO
Estada: 432156
Período: 09 a 11/12
Valor total: R$202,00

Dados para NF
Razão Social: Sindicato Exemplo Ltda
CNPJ:11.222.333/0001-81
"""
BLOCOS = """Seguem os dados.
NF 1
VALOR  128,00
CPF 111.444.777-35
NOME Ana Exemplo

NF 2
VALOR 130,00
CPF 111.444.777-35
NOME Bruno Modelo

As reservas estavam em nome de Ana Exemplo
"""


def test_aviso_do_hotel_acha_estada_periodo_valor_e_empresa():
    d = s.extrair("RES: Reserva", AVISO, "2026")
    assert d["estada"] == "432156" and d["titular"] == "MARIA DE EXEMPLO" and d["valor_total"] == "202,00"
    assert (d["checkin"], d["checkout"]) == ("09/12/2026", "11/12/2026")
    assert d["pessoas"] == [{"parte": 1, "nome": "Sindicato Exemplo Ltda", "doc": "11222333000181", "valor": "",
                             "confianca": {"nome": "alta", "doc": "alta"}}]
    assert d["confianca_datas"] == "alta" and d["avisos"] == []
    assert d["completo"] and d["falta"] == []


def test_blocos_nf_viram_uma_pessoa_por_nota_com_o_valor_escrito():
    d = s.extrair("Re: Solicitação", BLOCOS, "2026")
    assert [(p["parte"], p["nome"], p["valor"]) for p in d["pessoas"]] == [(1, "Ana Exemplo", "128,00"), (2, "Bruno Modelo", "130,00")]
    assert d["completo"] and "estada" in d["falta"]


def test_frase_solta_pega_cpf_e_datas_mas_diz_o_que_falta():
    d = s.extrair("Nota fiscal", "Solicito a nota fiscal de hospedagem dos dias 30/11 a 03/12, CPF 111.444.777-35.\nAtt.\nFulana", "2026")
    assert d["pessoas"][0]["doc"] == "11144477735" and d["checkin"] == "30/11/2026" and d["checkout"] == "03/12/2026"
    assert not d["completo"] and "nome" in d["falta"]


def test_documento_com_digito_errado_nao_fica_completo_e_cnpj_com_letras_vale():
    d = s.extrair("x", "Nome: Fulano Teste\nCPF 111.444.777-36", "2026")
    assert not d["completo"] and "documento válido" in d["falta"]
    assert s.documento_confere("11144477735") and s.documento_confere("11222333000181")
    assert not s.documento_confere("11111111111") and not s.documento_confere("11222333000182")


def test_conversa_sem_dados_nao_inventa_nada():
    d = s.extrair("RES: Reserva", "Prezados,\n\nSegue para verificação.\n\nAtenciosamente,", "2026")
    assert not d["tem"] and d["pessoas"] == [] and not d["completo"]


def test_numero_de_nf_ja_emitida_no_assunto_nao_vira_pessoa():
    d = s.extrair("Re: NF 3268 - ADOLFO", "Boa tarde, solicito as notas.\nNF 3268 - ADOLFO RAMOS\nObrigada", "2026")
    assert not d["tem"]


def test_ler_usa_so_e_mails_nao_formulario_do_cecomtur_e_guarda_na_memoria():
    s._cache.clear()
    emails = [
        {"id": "a", "pasta": "entrada", "hotel": "CECOMTUR", "classes": ["pedido_nf"], "quando": "2099-12-10 09:00", "assunto": "x", "pc": "P1"},
        {"id": "b", "pasta": "entrada", "hotel": "CECOMTUR", "classes": ["formulario"], "quando": "2026-12-10 09:00", "assunto": "y", "pc": "P1"},
        {"id": "c", "pasta": "entrada", "hotel": "OUTRO", "classes": ["pedido_nf"], "quando": "2026-12-10 09:00", "assunto": "z", "pc": "P1"},
    ]
    chamadas = []

    def texto(i, pc):
        chamadas.append(i)
        return {"texto": BLOCOS}
    r = s.ler(emails, {}, texto, agora=1000)
    assert chamadas == ["a"] and r["candidatos"] == 1 and r["solicitacoes"][0]["completo"]
    antigo = [{**emails[0], "id": "d", "quando": "2020-01-01 09:00"}]
    assert s.candidatos(antigo, {}) == []   # fora dos últimos dias não abre
    s.ler(emails, {}, texto, agora=1100)
    assert chamadas == ["a"]   # segunda vez vem da memória
    assert r["solicitacoes"][0]["na_caixa"]["emails"][0]["id"] == "a"


def test_email_informado_no_pedido_nunca_o_de_quem_mandou():
    f = s.email_informado
    assert f("E-mail para envio: hospede@exemplo.com.\nAtt, recepção recepcao@agencia.com", "recepcao@agencia.com") == "hospede@exemplo.com"
    assert f("mande para hospede@exemplo.com por favor", "recepcao@agencia.com") == "hospede@exemplo.com"
    assert f("Att, Maria maria@agencia.com", "maria@agencia.com") == ""
    assert f("a@exemplo.com ou b@exemplo.com") == ""
    assert f("Email: notafiscal@redeandradex.com.br") == ""


def test_confianca_do_documento_rotulado_solto_e_errado():
    assert s.extrair("x", "Nome: Ana Teste\nCPF 111.444.777-35", "2026")["pessoas"][0]["confianca"]["doc"] == "alta"
    assert s.extrair("x", "Nome: Ana Teste\nmeu numero 111.444.777-35", "2026")["pessoas"][0]["confianca"]["doc"] == "media"
    assert s.extrair("x", "Nome: Ana Teste\nCPF 111.444.777-36", "2026")["pessoas"][0]["confianca"]["doc"] == "baixa"


def test_dois_documentos_no_mesmo_pedido_viram_aviso_e_nao_escolha_calada():
    d = s.extrair("x", "Nome: Ana Teste\nCPF 111.444.777-35\nCNPJ 11.222.333/0001-81", "2026")
    assert len(d["avisos"]) == 1 and "mais de um" in d["avisos"][0]
    assert s.extrair("x", "Nome: Ana Teste\nCPF 111.444.777-35", "2026")["avisos"] == []


def test_checkin_e_checkout_escritos_e_hospede_como_titular():
    d = s.extrair("x", "Hóspede: Carlos Exemplo\nCheck-in: 10/12/2026\nCheck-out: 12/12/2026\nNome: Ana Teste\nCPF 111.444.777-35", "2026")
    assert (d["checkin"], d["checkout"], d["confianca_datas"]) == ("10/12/2026", "12/12/2026", "alta")
    assert d["titular"] == "Carlos Exemplo" and d["pessoas"][0]["nome"] == "Ana Teste"   # o hóspede não vira o tomador


def test_datas_soltas_ficam_com_confianca_media():
    assert s.extrair("x", "nota dos dias 30/11 a 03/12, CPF 111.444.777-35", "2026")["confianca_datas"] == "media"
