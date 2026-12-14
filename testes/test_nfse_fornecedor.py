"""Nota do intermediador (dados inventados): o valor é o que está escrito em "taxas e custos no valor", nunca o total dela."""
from painel import nfse_fornecedor as f

NOTA = """1 Agenciamento e intermediação 0,10 0,10
e Servicos de Intermediacao Turisticos ... Reducao na base de calculo
 do PIS E COFINSValor referente a taxas e custos no
 valor 215.40
VALOR TOTAL DA NOTA 0,10"""


def test_copia_o_valor_escrito_e_nao_o_total():
    r = f.ler_texto(NOTA)
    assert r["ok"] and r["valor"] == "215,40" and "taxas e custos" in r["trecho"]


def test_milhar_nos_dois_formatos():
    for escrito in ("1.215,40", "1215.40", "1,215.40"):
        assert f.ler_texto(f"taxas e custos no valor R$ {escrito}.")["valor"] == "1.215,40"


def test_sem_frase_ou_com_dois_valores_fica_em_branco():
    assert f.ler_texto("VALOR TOTAL DA NOTA 0,10")["valor"] == ""
    assert f.ler_texto("taxas e custos no valor 10.00\ntaxas e custos no valor 20.00")["valor"] == ""
    assert f.ler_texto("taxas e custos no valor 336")["valor"] == ""
    assert f.ler_pdf("bm9wZQ==")["ok"] is False
