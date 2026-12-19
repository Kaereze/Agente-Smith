"""Leitura do print da reserva (texto do OCR). Tudo inventado: hóspede, CPF, CNPJ e números (ADR-05)."""
import apoio_nfse  # noqa: F401
import pytest

from nfse import reserva

TEXTO = """ESTADA N° 123456/999 Hóspede
Apto: 0717 FULANO DE TAL SILVA - 111.444.777-35 - 12345678 - RUA EXEMPLO - SC
Recebido por: recepcao Check-in: 06/12/2026 18:35 Check-out: 09/12/2026 09:40 Prev. Saída: 09/12/2026
em 09/12/2026 09:40 Fatura Controle Fech.: 111111
Impresso por: fulano Nome: Reserva TELEFONE
em 10/12/2026 10:45 CNPJ/CPF-I.E.: 11.222.333/0001-81 Endereço: - RUA EXEMPLO - -
NOTA DE HOSPEDAGEM PÁGINA 1
DIÁRIAS
DATA APTO. COMPOSIÇÃO N° PES. VALOR DA DIÁRIA
06/12/2026 0717 SINGLE 1 285,00
07/12/2026 0717 SINGLE 1 285,00
08/12/2026 0717 SINGLE 1 285,00
CRÉDITOS/ ADIANTAMENTOS
DESCRIÇÃO APTO. DOC. DATA HORA PAGAMENTO VALOR TOTAL
DIÁRIAS - PIX [111111] 0717 30/10/2026 14:49:25 Cartão de Crédito -400,00
DIARIA [222222] 0717 06/12/2026 18:36:06 Cartão de Crédito -455,00
DIÁRIAS CONSUMOS TELEFONEMAS OUTRAS DESP.
855,00 0,00 0,00 0,00 SUBTOTAL: 855,00
Produto: 0,00 Serviço: 855,00 DESCONTO: 0,00
CRÉDITOS: -855,00
SALDO A PAGAR: R$ 0,00
"""


def test_le_reserva_como_combinado():
    r = reserva.ler_reserva(TEXTO)
    assert r["referencia"] == "FULANO DE TAL SILVA - 123456"
    assert r["cpf"] == "11144477735"
    assert (r["checkin"], r["checkout"], r["diarias"]) == ("2026-12-06", "2026-12-09", 3)
    assert r["valor_diaria"] == "285.00" and r["valor_consumo"] == "0.00" and r["valor_total"] == "855.00"
    assert r["descricao"] == ("DATA DE CHECK-IN : 06/12/2026 DATA DE CHECK-OUT : 09/12/2026 "
                              "QUANTIDADE DE DIÁRIAS : 3 VALOR DA DIARIA: R$ 285,00")
    assert r["avisos"] == []


def test_checkout_e_ultima_diaria_mais_um_dia_mesmo_se_cabecalho_diferente():
    r = reserva.ler_reserva(TEXTO.replace("Check-out: 09/12/2026", "Check-out: 10/12/2026"))
    assert r["checkout"] == "2026-12-09" and any("Check-out da reserva" in a for a in r["avisos"])


def test_consumo_entra_na_descricao_e_no_total():
    texto = (TEXTO.replace("855,00 0,00 0,00 0,00 SUBTOTAL: 855,00", "855,00 13,80 0,00 0,00 SUBTOTAL: 868,80")
             .replace("-455,00", "-468,80"))
    r = reserva.ler_reserva(texto)
    assert r["valor_consumo"] == "13.80" and r["valor_total"] == "868.80" and r["descricao"].endswith("VALOR DO CONSUMO: R$ 13,80")
    assert r["avisos"] == []


def test_diarias_diferentes_e_cpf_errado_viram_aviso():
    texto = TEXTO.replace("08/12/2026 0717 SINGLE 1 285,00", "08/12/2026 0717 SINGLE 1 300,00").replace("111.444.777-35", "111.444.777-36")
    r = reserva.ler_reserva(texto)
    assert r["cpf"] == "" and any("CPF" in a for a in r["avisos"])
    assert any("valores diferentes" in a for a in r["avisos"]) and any("rodapé" in a for a in r["avisos"])


def test_texto_vazio_nao_quebra():
    r = reserva.ler_reserva("")
    assert r["referencia"] == "" and len(r["avisos"]) >= 3


# Imita o que o OCR devolveu do print real em 10/12/2026 (dados trocados por inventados): sem o título DIÁRIAS, "D6" no lugar
# de "06", "B55,00" no lugar de "855,00", o canto da estada ilegível na leitura da página e lido à parte (recorte) no fim.
TEXTO_OCR_REAL = """Hospede
Aotoaas 99º | FULANO DE TAL SILVA - 111.444.777-35 - 12345678 - RUA EXEMPLO - SC
Recebido por: recepcao      Check-in: 06/12/2026 18:35 Check-out: 09/12/2026 09:40 Prev. Saída: 09/12/2026 ntrole Fech.: 111111
NOTA DE HOSPEDAGEM                                                PÁGINA
IDATA                    APTO.                                      COMPOSIÇÃO                    Nº PES.           VALOR DA DIARIA
D6/12/2026          0717                            SINGLE                                                 1                          285,00
07/12/2026                0717                                               SINGLE                        1                          285,00
08/12/2026          0717                              SINGLE                                                    1                    285,00
CREDITOS/ ADIANTAMENTOS
DIARIAS - EXEMPLO - 28/10 - PIX [111111]                   0717                     30/10/2026 14:49:25 Cartão de Crédito     -400,00
DIARIA EXEMPLO [2222 22                                0717                   06/12/2026 18:36:06 — Cartão de Crédito          -455,00
DIÁRIAS                         CONSUMOS                        TELEFONEMAS                    OUTRAS DESP.
B55,00                   0,00                       0,00                        0,00                        SUBTOTAL:                855,00
Produto: 0,00           Serviço: 855,00                                    DESCONTO:                  0,00
--- canto da estada ---
ESTADA Nº 123456 /999
Apto: 0717
"""


def test_le_o_texto_com_os_erros_do_ocr_real():
    r = reserva.ler_reserva(TEXTO_OCR_REAL)
    assert r["referencia"] == "FULANO DE TAL SILVA - 123456"
    assert (r["checkin"], r["checkout"], r["diarias"], r["valor_diaria"]) == ("2026-12-06", "2026-12-09", 3, "285.00")
    assert r["valor_total"] == "855.00" and r["avisos"] == []


def test_correcao_do_ocr_nao_mexe_em_palavras():
    assert reserva._corrigir_ocr("DIARIA BRUNOK D6/12/2026 B55,00 SINGLE") == "DIARIA BRUNOK 06/12/2026 855,00 SINGLE"


# Imita o OCR de uma reserva real de 10/12/2026 (dados trocados por inventados): nome em minúscula, "Eheckin",
# dois quartos na mesma data, "6, 90" e "O, DO" no rodapé, grupo FRIGOBAR nos consumos e acompanhantes no fim.
TEXTO_DOIS_QUARTOS = """nospede
Apto: 0620 123456/999 | fulana Exemplo - 111.444.777-35 - - EX
Recebido por: RECEPCAO   Eheckin: 09/12/2026 19:48 — Check-out: 10/12/2026 07:59 Prev. Saida: 10/12/2026contrde Fech.: 111111
Impresso por: fulano             Nome: BOOKING
NOTA DE HOSPEDAGEM                                                  PA GINA
DATA                 APTO.                                 COM POSIÇÃO                    Nº PES.         VALOR DA DIÁRIA
09/12/2026               0605                                            DUPLO TWIN                    2                217,35
09/12/2026               0620                                            DUPLO TWIN                    2                217,35
CONSUMOS
DESCRIÇÃO                                            CONTA APTO. COMANDA DATAEHORA           VALOR UN      QTD.       VALOR TOTAL
FRIGOBAR                                                                            6,90
AGUA MINERAL                                    0605 O000N000O 10/12/2026 07:58:28             6,90 S/T 1                        6,90
CREDITOS/ADIANTAMENTOS
PAGAMENTO ONUNE [111111]                                    0605          09/12/2026 12:19:32 — Cartão de Crédito        441,60
DIÁRIAS                       CONSUMOS                       TELEFONEMAS                   OUTRAS DESP.
434,70                                       6, 90                                                0,00                O, DO        SUBTOTAL:          441,60
Produto: 6,90            Serviço: 434,70                                      DESCONTO:                  0,00
Hóspedes acompanhantes
BELTRANA EXEMPLO - CPF: 11144477735
--- canto da estada ---
ESTADA Nº 123456/999     À
"""


def test_dois_quartos_na_mesma_data_e_ocr_baguncado():
    r = reserva.ler_reserva(TEXTO_DOIS_QUARTOS)
    assert r["referencia"] == "FULANA EXEMPLO - 123456" and r["cpf"] == "11144477735"
    assert (r["checkin"], r["checkout"], r["diarias"], r["apartamentos"]) == ("2026-12-09", "2026-12-10", 1, 2)
    assert r["valor_diaria"] == "217.35" and r["valor_consumo"] == "6.90" and r["valor_total"] == "441.60"
    assert r["rascunho"] == ["DATA DE CHECK-IN : 09/12/2026", "DATA DE CHECK-OUT : 10/12/2026",
                             "QUANTIDADE DE DIÁRIAS : 1 (2 APT) VALOR DA DIARIA: R$ 217,35", "VALOR DO CONSUMO: R$ 6,90"]
    assert r["avisos"] == []


def test_sem_cabecalho_o_checkin_e_a_primeira_diaria():
    r = reserva.ler_reserva(TEXTO_DOIS_QUARTOS.replace("Eheckin: 09/12/2026 19:48", ""))
    assert r["checkin"] == "2026-12-09" and r["avisos"] == []


def test_pagamento_conferido_em_verde():
    r = reserva.ler_reserva(TEXTO)
    assert r["pagamento"] == "855.00"
    assert any("pagamento conferido: R$ 855,00 (Cartão de Crédito" in c for c in r["conferido"])


def test_pagamento_menor_que_o_total_avisa():
    r = reserva.ler_reserva(TEXTO_DOIS_QUARTOS.replace("Cartão de Crédito        441,60", "Cartão de Crédito        434,70"))
    assert r["alerta_pagamento"].startswith("PAGAMENTO INCOMPLETO") and "falta R$ 6,90" in r["alerta_pagamento"]
    assert r["avisos"][0] == r["alerta_pagamento"]


def test_sem_pagamento_avisa():
    sem = "\n".join(li for li in TEXTO.splitlines() if "Cartão de Crédito" not in li)
    r = reserva.ler_reserva(sem)
    assert r["pagamento"] == "" and r["alerta_pagamento"].startswith("SEM PAGAMENTO LANÇADO") and "COMPROVANTE" in r["alerta_pagamento"]


# Imita reserva real de 10/12/2026 (dados inventados): o total de diárias (344,25) foi dividido em 172,13 + 172,12.
TEXTO_CENTAVOS = """ESTADA N° 654321/999 Hóspede
Apto: 1021 FULANO DE TAL SILVA - 111.444.777-35 - - SC
Recebido por: recepcao Check-in: 08/12/2026 18:00 Check-out: 10/12/2026 10:00
DIÁRIAS
DATA APTO. COMPOSIÇÃO N° PES. VALOR DA DIÁRIA
08/12/2026 1021 CASAL 2 172,13
09/12/2026 1021 CASAL 2 172,12
CRÉDITOS/ADIANTAMENTOS
DESCRIÇÃO APTO. DOC. DATA HORA PAGAMENTO VALOR TOTAL
PAGAMENTO ONLINE [111111] 1021 08/12/2026 18:08:13 Cartão de Crédito -344,25
DIÁRIAS CONSUMOS TELEFONEMAS OUTRAS DESP.
344,25 0,00 0,00 0,00 SUBTOTAL: 344,25
"""


def test_diarias_divididas_com_centavo_usam_o_total_da_reserva():
    r = reserva.ler_reserva(TEXTO_CENTAVOS)
    assert (r["diarias"], r["valor_diaria"], r["valor_total_diarias"], r["valor_total"]) == (2, "172.13", "344.25", "344.25")
    assert r["avisos"] == []
    assert any("diferença de centavos" in c for c in r["conferido"])
    assert any("pagamento conferido: R$ 344,25" in c for c in r["conferido"])


def test_diarias_bem_diferentes_usam_o_total_da_reserva_e_avisam():
    """João (12/12/2026): o que conta é o valor total, mesmo com noites de preços diferentes."""
    r = reserva.ler_reserva(TEXTO_CENTAVOS.replace("172,12", "150,00").replace("344,25", "322,13"))
    assert (r["valor_total_diarias"], r["valor_total"], r["valor_diaria"]) == ("322.13", "322.13", "161.07")
    assert any("valores diferentes" in a for a in r["avisos"])


def test_outras_desp_e_a_taxa_de_iss_e_fica_fora_da_nota():
    """Regra do João (10/12/2026): OUTRAS DESP. do rodapé é a taxa de ISS (ex.: 2,5% de 120,49 = 3,01); não soma."""
    texto = TEXTO.replace("855,00 0,00 0,00 0,00 SUBTOTAL: 855,00", "855,00 0,00 0,00 21,38 SUBTOTAL: 876,38").replace("-455,00", "-476,38")
    r = reserva.ler_reserva(texto)
    assert r["valor_despesas"] == "0.00" and r["valor_total"] == "855.00" and "DESPESAS" not in r["descricao"]
    assert r["avisos"] == [] and any("taxa de ISS" in c for c in r["conferido"])
    assert any("pagamento conferido: R$ 876,38" in c for c in r["conferido"])


def test_reserva_faturada_pede_voucher():
    sem = "\n".join(li for li in TEXTO.splitlines() if "Cartão de Crédito" not in li)
    r = reserva.ler_reserva(sem + "* Observações\nRESERVA AGENCIA EXEMPLO 258-123456 FATURAR\n")
    assert r["faturada"] == "258-123456"
    assert r["alerta_pagamento"].startswith("RESERVA FATURADA (258-123456)") and "VOUCHER" in r["alerta_pagamento"]
    assert r["avisos"][0] == r["alerta_pagamento"]


def test_estacionamento_sai_do_consumo_e_telefonemas_viram_despesas():
    texto = (TEXTO_DOIS_QUARTOS
             .replace("FRIGOBAR                                                                            6,90",
                      "FRIGOBAR 6,90\nESTACIONAMENTO 30,00\nDIARIA GARAGEM 0605 0001 09/12/2026 20:00:00 30,00 S/T 1 30,00")
             .replace("6, 90                                                0,00                O, DO        SUBTOTAL:          441,60",
                      "36,90 12,00 0,00 SUBTOTAL: 483,60"))
    r = reserva.ler_reserva(texto)
    assert (r["valor_consumo"], r["valor_estacionamento"], r["valor_despesas"]) == ("6.90", "30.00", "12.00")
    assert r["valor_total"] == "483.60"
    assert r["descricao"].endswith("VALOR DO CONSUMO: R$ 6,90 VALOR DO ESTACIONAMENTO: R$ 30,00 VALOR DAS DESPESAS DE HOSPEDAGEM: R$ 12,00")
    assert any("Despesas" in a for a in r["avisos"]) and any("estacionamento" in a for a in r["avisos"])


TEXTO_ESTACIONAMENTO = """ESTADA N° 654321/999 Hóspede
Apto: 0516 FULANO DE TAL SILVA - 111.444.777-35 - - SC
Recebido por: x Check-in: 08/12/2026 16:43 Check-out: 09/12/2026 08:19
DIÁRIAS
DATA APTO. COMPOSIÇÃO N° PES. VALOR DA DIÁRIA
08/12/2026 0516 SINGLE 1 170,00
{titulo}
DESCRIÇÃO CONTA APTO. COMANDA DATA E HORA VALOR UN. QTD. VALOR TOTAL
ESTACIONAMENTO 40,00
ESTACIONAMENTO 0516 000000000 08/12/2026 16:47:55 40,00 S/T 1 40,00
CRÉDITOS/ADIANTAMENTOS
DIÁRIAS - PIX [11111] 0516 07/12/2026 17:01:02 PIX -170,00
PGTO ESTACIONAMENTO [22222] 0516 08/12/2026 16:50:43 Cartão de Crédito -40,00
DIÁRIAS CONSUMOS TELEFONEMAS OUTRAS DESP.
170,00 40,00 0,00 0,00 SUBTOTAL: 210,00
"""


@pytest.mark.parametrize("titulo", ["CONSUMOS", "| CONSUMOS |", "CONSUMOS ESTACIONAMENTO", ""])
def test_estacionamento_achado_mesmo_com_titulo_consumos_baguncado(titulo):
    """Print real de 10/12/2026: o OCR juntou o título CONSUMOS com a faixa ESTACIONAMENTO (ou perdeu o título)."""
    texto = TEXTO_ESTACIONAMENTO.replace("{titulo}", titulo)
    if titulo == "CONSUMOS ESTACIONAMENTO":
        texto = texto.replace("CONSUMOS ESTACIONAMENTO\nDESCRIÇÃO CONTA APTO. COMANDA DATA E HORA VALOR UN. QTD. VALOR TOTAL\nESTACIONAMENTO 40,00",
                              "CONSUMOS ESTACIONAMENTO 40,00\nDESCRIÇÃO CONTA APTO. COMANDA DATA E HORA VALOR UN. QTD. VALOR TOTAL")
    r = reserva.ler_reserva(texto)
    assert (r["valor_consumo"], r["valor_estacionamento"], r["valor_total"]) == ("0.00", "40.00", "210.00")
    assert any("pagamento conferido: R$ 210,00" in c for c in r["conferido"])


def test_quartos_com_noites_diferentes_avisa():
    linha = "09/12/2026               0620                                            DUPLO TWIN                    2                217,35"
    texto = TEXTO_DOIS_QUARTOS.replace(linha, linha + "\n" + linha.replace("09/12/2026", "10/12/2026"))   # 0620 ficou 2 noites
    r = reserva.ler_reserva(texto)
    assert r["diarias"] == 2 and r["apartamentos"] == 2 and any("algum quarto" in a for a in r["avisos"])


# Reserva do Hotelbeds (11/12/2026), dados inventados: diária lançada como FATURA e estacionamento pago no cartão, direto ao hotel.
TEXTO_HOTELBEDS = """ESTADA N° 123456/999 Hóspede
Apto: 903 MARIA EXEMPLO DA SILVA - 111.444.777-35 - Rua Exemplo, 10 - PI
Check-in: 30/11/2026 21:12 Check-out: 01/12/2026 12:34 Prev. Saída: 01/12/2026
Fatura
Nome: HOTELBEDS DYNAMIC Reserva: 43764
NOTA DE HOSPEDAGEM PÁGINA 1
DIÁRIAS
DATA APTO. COMPOSIÇÃO N° PES. VALOR DA DIÁRIA
30/11/2026 903 CASAL 2 124,69
CONSUMOS
DESCRIÇÃO NOME CONTA APTO. COMANDA DATA E HORA VALOR UN. QTD. VALOR TOTAL
ESTACIONAMENTO 30,00
ESTACIONAMENTO MARIA EXEMPLO DA SILVA 903 000000000 30/11/2026 21:44:18 30,00 S/T 1 30,00
CRÉDITOS/ADIANTAMENTOS
DESCRIÇÃO APTO. DOC. DATA HORA PAGAMENTO VALOR TOTAL
DIÁRIA MARIA - NOVEMBRO [52509] 413 30/11/2026 17:14:05 FATURA -124,69
PAG. REF. A ESTACIONAMENTO [52534] 304 30/11/2026 21:45:15 CARTÃO DE CRÉDITO -30,00
DIÁRIAS CONSUMOS TELEFONEMAS OUTRAS DESP.
124,69 30,00 0,00 0,00 SUBTOTAL: 154,69
Produto: 0,00 Serviço: 154,69 DESCONTO: 0,00
CRÉDITOS: -154,69
SALDO A PAGAR: R$ 0,00
"""


def test_estacionamento_separado_do_consumo_na_reserva_hotelbeds():
    r = reserva.ler_reserva(TEXTO_HOTELBEDS)
    assert r["valor_estacionamento"] == "30.00" and r["valor_consumo"] == "0.00" and r["valor_diaria"] == "124.69"
    assert r["hotelbeds"] is True and "HOTELBEDS" in r["alerta_pagamento"] and "VOUCHER" in r["alerta_pagamento"]
    assert "R$ 30,00" in r["alerta_pagamento"]          # a parte paga direto ao hotel aparece no alerta
    assert [c["tipo"] for c in r["creditos"]] == ["diarias", "estacionamento"]


def test_ocr_que_erra_letras_do_estacionamento_ainda_separa():
    # "ESTAGIONAMENT0" e "E5TACIONAMENTO": o OCR trocou C→G, O→0, S→5 (visto no fundo amarelo do print)
    texto = TEXTO_HOTELBEDS.replace("ESTACIONAMENTO MARIA", "ESTAGIONAMENT0 MARIA").replace("\nESTACIONAMENTO 30,00", "\nE5TACIONAMENTO 30,00")
    r = reserva.ler_reserva(texto)
    assert r["valor_estacionamento"] == "30.00" and r["valor_consumo"] == "0.00"


def test_nome_ilegivel_nos_consumos_usa_o_pagamento_de_estacionamento():
    texto = TEXTO_HOTELBEDS.replace("ESTACIONAMENTO MARIA", "FSIXXXXXXXXX MARIA").replace("\nESTACIONAMENTO 30,00", "\nXXXXXXXX 30,00")
    r = reserva.ler_reserva(texto)
    assert r["valor_estacionamento"] == "30.00" and r["valor_consumo"] == "0.00"
    assert any("não li o nome do estacionamento" in a for a in r["avisos"])


def test_consumo_comum_nao_vira_estacionamento():
    texto = (TEXTO_HOTELBEDS.replace("ESTACIONAMENTO MARIA", "RESTAURANTE MARIA").replace("\nESTACIONAMENTO 30,00", "\nRESTAURANTE 30,00")
             .replace("PAG. REF. A ESTACIONAMENTO", "PAG. REF. A CONSUMO"))
    r = reserva.ler_reserva(texto)
    assert r["valor_consumo"] == "30.00" and r["valor_estacionamento"] == "0.00"


def test_forma_fatura_sem_hotelbeds_tambem_pede_voucher():
    r = reserva.ler_reserva(TEXTO_HOTELBEDS.replace("HOTELBEDS DYNAMIC", "EMPRESA EXEMPLO LTDA"))
    assert r["hotelbeds"] is False and "FATURA" in r["alerta_pagamento"] and "VOUCHER" in r["alerta_pagamento"]


# Reserva só com estacionamento, sem linhas na tabela de DIÁRIAS lidas (11/12/2026), dados inventados.
TEXTO_SO_ESTACIONAMENTO = """ESTADA N° 654321/999 Hóspede
Apto: 0511 JOAO EXEMPLO DE SOUZA - 111.444.777-35 - Rua Exemplo, 20 - PE
Recebido por: recepcao Check-in: 07/12/2026 15:10 Check-out: 08/12/2026 11:20 Prev. Saída: 08/12/2026
NOTA DE HOSPEDAGEM PÁGINA 1
DIÁRIAS
DATA APTO. COMPOSIÇÃO N° PES. VALOR DA DIÁRIA
CONSUMOS
DESCRIÇÃO NOME CONTA APTO. COMANDA DATA E HORA VALOR UN. QTD. VALOR TOTAL
ESTACIONAMENTO 25,00
ESTACIONAMENTO JOAO EXEMPLO DE SOUZA 0511 000000000 07/12/2026 15:30:00 25,00 S/T 1 25,00
CRÉDITOS/ADIANTAMENTOS
DESCRIÇÃO APTO. DOC. DATA HORA PAGAMENTO VALOR TOTAL
PAG. REF. A ESTACIONAMENTO [60001] 0511 07/12/2026 15:31:00 PIX -25,00
DIÁRIAS CONSUMOS TELEFONEMAS OUTRAS DESP.
0,00 25,00 0,00 0,00 SUBTOTAL: 25,00
"""


def test_sem_tabela_de_diarias_o_checkout_e_as_noites_vem_do_cabecalho():
    r = reserva.ler_reserva(TEXTO_SO_ESTACIONAMENTO)
    assert (r["checkin"], r["checkout"], r["diarias"]) == ("2026-12-07", "2026-12-08", 1)
    assert r["valor_estacionamento"] == "25.00" and r["valor_diaria"] == "" and r["valor_total"] == "25.00"
    assert r["descricao"] == ("DATA DE CHECK-IN : 07/12/2026 DATA DE CHECK-OUT : 08/12/2026 "
                              "QUANTIDADE DE DIÁRIAS : 1 VALOR DO ESTACIONAMENTO: R$ 25,00")
    assert any("usei o Check-out do cabeçalho" in a for a in r["avisos"])


def test_checkout_do_cabecalho_perdido_usa_a_previsao_de_saida():
    r = reserva.ler_reserva(TEXTO_SO_ESTACIONAMENTO.replace("Check-out: 08/12/2026 11:20 ", ""))
    assert r["checkout"] == "2026-12-08" and any("Prev. Saída" in a for a in r["avisos"])


def test_linha_de_diaria_com_sujeira_do_ocr_nas_pontas_e_lida():
    texto = TEXTO.replace("06/12/2026 0717 SINGLE 1 285,00", "| 06/12/2026 0717 SINGLE 1 285,00 |")
    r = reserva.ler_reserva(texto)
    assert r["diarias"] == 3 and r["checkout"] == "2026-12-09" and r["valor_diaria"] == "285.00"


# Texto como a leitura POR SEÇÕES devolveu do print real de 11/12/2026 (nomes, CPF e CNPJ trocados por inventados): o rótulo do
# check-in estragado ("Eneckin"), "ESTADA Nº" perdido ("Apto: 504 20457/999"), 1ª letra do estacionamento comida ("STACIONAMENTO"),
# títulos de seção inseridos pelo programa (DIÁRIAS / CONSUMOS / CRÉDITOS) e a diária paga junto com o estacionamento no cartão.
TEXTO_POR_SECOES = """Endereço : AV. EXEMPLO - CENTRO Cep : 90.000-000
Cidade : CIDADE EXEMPLO - RS Fone : (51)30000000 Fax:
CNPJ : 11.222.333/0001-81 Inscr. Estadual! : O Inscr. Munic.: ISENTO
s Hóspede
Apto: 504 20457/999 | CARLOS EXEMPLO PEREIRA - 111.444.777-35 - Rua Exemplo - RS
Recebido por: Bruna Eneckin: 07/12/2026 17:09 Check-out: 08/12/2026 09:50 Prev. Saída: 08/12/2026 Controle Fech.: 5875
Eres are dali O Nome: CARLOS EXEMPLO PEREIRA
em 10/12/2026 12:39 CNPJ)/CPF-LE.: 111.444.777-35 Endereço:
NOTA DE HOSPEDAGEM PÁGINA
DIÁRIAS
DATA APTO. COMPOSIÇÃO Nº PES. VALOR DA DIARIA
p7/12/2026 504 CASAL 2 119,00
CONSUMOS
DESCRIÇAO NO ME CONTA APTO. COMANDA DATAEHORA VALOR UN. OTD. VALOR TOTAL
ESTACIONAMENTO 25,00
STACIONAMENTO CARLOS EXEMPLO PEREIRA 504 000000000 07/12/2026 17:11:15 25,00 S 1 25,00
CRÉDITOS/ ADIANTAMENTOS
DESCRIÇÃO APTO. DOC. DATA HORA PAGAMENTO = VALOR TOTAL
estacionamento [7464] 504 07/12/2026 17:13:24 CARTÃO DE CRÉDITO -25,00
diaria [7465 504 07/12/2026 17:16:41 CARTÃO DE CRÉDITO -119,00
DIÁRIAS CONSUMOS TELEFONEMAS OUTRAS DESP.
119,00 25,00 0,00 0,00 SUBTOTAL: 144,00
Produto: 0,00 Serviço: 144,00 DESCONTO: 0,00
CRÉDITOS: -144,00
SALDO A PAGAR: R$ 0,00
OBRIGADO POR SUA VISITA!
"""


def test_leitura_por_secoes_do_print_real_sai_completa_e_sem_aviso():
    r = reserva.ler_reserva(TEXTO_POR_SECOES)
    assert r["referencia"] == "CARLOS EXEMPLO PEREIRA - 20457" and r["cpf"] == "11144477735"
    assert (r["checkin"], r["checkout"], r["diarias"], r["apartamentos"]) == ("2026-12-07", "2026-12-08", 1, 1)
    assert r["valor_diaria"] == "119.00" and r["valor_estacionamento"] == "25.00" and r["valor_consumo"] == "0.00"
    assert r["valor_total"] == "144.00" and r["alerta_pagamento"] == ""
    assert r["avisos"] == [], r["avisos"]
    assert any("estacionamento R$ 25,00" in c for c in r["conferido"]) and any("pagamento conferido" in c for c in r["conferido"])
    assert r["descricao"] == ("DATA DE CHECK-IN : 07/12/2026 DATA DE CHECK-OUT : 08/12/2026 QUANTIDADE DE DIÁRIAS : 1 "
                              "VALOR DA DIARIA: R$ 119,00 VALOR DO ESTACIONAMENTO: R$ 25,00")


def test_cpf_com_espaco_junto_do_ponto():
    """O OCR abre um espaço no meio do CPF; o nome e o CPF têm de ser achados mesmo assim (dados inventados)."""
    r = reserva.ler_reserva("FULANO DE TESTE - 111.444 .777-35 - 90000-0000")
    assert r["nome"] == "FULANO DE TESTE" and r["cpf"] == "11144477735"


# O desenho do print de 12/12/2026 (dados inventados): sem a tabela CONSUMOS, quatro noites com um centavo de diferença,
# fatura em nome de um portal e observações com "Diária:" e "sem iss", que não podem ser lidas como valor.
TEXTO_PORTAL = """Apto: 405 Hóspede : Beltrano de Exemplo - 111.444.777-35
Impresso por: fulano Check-in: 07/12/2026 23:46 Check-out: 12/12/2026 07:46 Prev. Saída: 12/12/2026 Controle Fech.: 11111
em 12/12/2026 11:12 Nome: Portal de Exemplo Brasil Reserva : 90001
CNPJ/CPF-I.E.: 11.222.333/0001-81 Endereço: - SANTOS - -
EXTRATO DE CONTA PÁGINA 1
DIÁRIAS
DATA APTO. COMPOSIÇÃO N° PES. VALOR DA DIÁRIA
08/12/2026 405 SINGLE 1 196,19
09/12/2026 405 SINGLE 1 196,17
10/12/2026 405 SINGLE 1 196,17
11/12/2026 405 SINGLE 1 196,17
CRÉDITOS/ ADIANTAMENTOS
DESCRIÇÃO APTO. DOC. DATA HORA PAGAMENTO VALOR TOTAL
PAGAMENTO ONLINE 405 30/11/2026 07:34:45 CARTÃO DE CRÉDITO -784,70
DIÁRIAS CONSUMOS TELEFONEMAS OUTRAS DESP.
784,70 0,00 0,00 0,00 SUBTOTAL: 784,70
Produto: 0,00 DESCONTO: 0,00
Serviço: 784,70 CRÉDITOS: -784,70
PAGO: 0,00
SALDO A PAGAR: R$ 0,00
* Observações
PAGO 100% Apartamento: CASAL - Diária: R$ 196,18 sem iss - Canal: PORTAL - Reserva: 1234567890 - Adulto(s) 1
--- canto da estada ---
ESTADA N° 90001
Apto: 405
"""


def test_print_sem_consumos_datas_pela_tabela_e_total_da_reserva():
    r = reserva.ler_reserva(TEXTO_PORTAL)
    assert (r["estada"], r["nome"], r["cpf"]) == ("90001", "BELTRANO DE EXEMPLO", "11144477735")
    assert (r["checkin"], r["checkout"], r["diarias"], r["apartamentos"]) == ("2026-12-08", "2026-12-12", 4, 1)
    assert (r["valor_total_diarias"], r["valor_total"], r["valor_consumo"]) == ("784.70", "784.70", "0.00")
    assert any("usei a diária" in a for a in r["avisos"])           # o cabeçalho dizia outro check-in
    assert any("pagamento conferido: R$ 784,70" in c for c in r["conferido"])


def test_issqn_somado_so_no_subtotal_fica_fora():
    texto = TEXTO_PORTAL.replace("SUBTOTAL: 784,70", "SUBTOTAL: 804,32").replace("-784,70", "-804,32")
    r = reserva.ler_reserva(texto)
    assert r["valor_total"] == "784.70" and any("ISSQN 2,5%" in c for c in r["conferido"])
    assert not any("SUBTOTAL" in a for a in r["avisos"])


def test_issqn_lancado_nos_consumos_fica_fora():
    texto = (TEXTO_PORTAL.replace("CRÉDITOS/ ADIANTAMENTOS\n", "CONSUMOS\nTAXA ISSQN 2,5% 19,62\nCRÉDITOS/ ADIANTAMENTOS\n")
             .replace("784,70 0,00 0,00 0,00 SUBTOTAL: 784,70", "784,70 19,62 0,00 0,00 SUBTOTAL: 804,32").replace("-784,70", "-804,32"))
    r = reserva.ler_reserva(texto)
    assert (r["valor_consumo"], r["valor_total"]) == ("0.00", "784.70") and "CONSUMO" not in r["descricao"]
    assert any("ISSQN de R$ 19,62" in c for c in r["conferido"])


def test_rodape_lido_errado_e_vencido_pelo_subtotal_e_desconto_avisa():
    r = reserva.ler_reserva(TEXTO_PORTAL.replace("784,70 0,00 0,00 0,00", "184,70 0,00 0,00 0,00"))
    assert r["valor_total"] == "784.70" and any("rodapé" in a for a in r["avisos"])
    r = reserva.ler_reserva(TEXTO_PORTAL.replace("DESCONTO: 0,00", "DESCONTO: 10,00"))
    assert any("DESCONTO de R$ 10,00" in a for a in r["avisos"])


def _com_iss(rodape="895,89 0,00 0,00 22,40", subtotal="918,29", pago="895,89", noite="298,63", extra=""):
    """Três noites (R$ 895,89) mais os 2,5% de ISSQN (R$ 22,40). Dados inventados."""
    noites = "".join(f"0{d}/12/2026 405 SINGLE 1 {noite}\n" for d in (6, 7, 8))
    return ("ESTADA N° 90002/999 Hóspede\nApto: 405 Hóspede : Beltrano de Exemplo - 111.444.777-35\n"
            "Check-in: 06/12/2026 18:00 Check-out: 09/12/2026 10:00\nDIÁRIAS\nDATA APTO. COMPOSIÇÃO N° PES. VALOR DA DIÁRIA\n" + noites + extra
            + "CRÉDITOS/ ADIANTAMENTOS\nDESCRIÇÃO APTO. DOC. DATA HORA PAGAMENTO VALOR TOTAL\n"
            f"PAGAMENTO ONLINE 405 01/12/2026 10:00:00 CARTÃO DE CRÉDITO -{pago}\nDIÁRIAS CONSUMOS TELEFONEMAS OUTRAS DESP.\n"
            f"{rodape} SUBTOTAL: {subtotal}\n")


@pytest.mark.parametrize("caso", [
    {},                                                                   # em OUTRAS DESP.
    {"rodape": "895,89 0,00 0,00 0,00"},                                  # só somada no SUBTOTAL
    {"rodape": "895,89 0,00 22,40"},                                      # o OCR perdeu uma coluna
    {"rodape": "918,29 0,00 0,00 0,00"},                                  # somada no total de diárias
    {"rodape": "895,89 22,40 0,00 0,00"},                                 # na coluna de consumos, sem nome
    {"rodape": "918,29 0,00 0,00 0,00", "noite": "306,09"},               # dentro de cada noite: o pagamento entrega
    {"pago": "918,29"},                                                   # o hóspede pagou a taxa junto
])
def test_issqn_nunca_conta_na_nota_nem_no_pagamento(caso):
    r = reserva.ler_reserva(_com_iss(**caso))
    assert r["valor_total"] == "895.89" and r["valor_consumo"] == "0.00" and r["valor_despesas"] == "0.00"
    assert r["alerta_pagamento"] == "" and not any("PAGAMENTO" in a or "maior que o total" in a for a in r["avisos"])
    assert any("pagamento conferido" in c for c in r["conferido"]) and "22,40" not in r["descricao"]


def test_pagamento_que_falta_de_verdade_ainda_avisa_e_sem_a_taxa():
    r = reserva.ler_reserva(_com_iss(pago="600,00"))
    assert "lançado R$ 600,00 de R$ 895,89" in r["alerta_pagamento"] and r["valor_total"] == "895.89"


def test_consumo_de_verdade_que_da_2_por_cento_e_meio_continua_na_nota():
    tabela = "CONSUMOS\n06/12/2026 22:10 405 Refrigerante 13,80\n"
    r = reserva.ler_reserva(_com_iss(noite="184,00", rodape="552,00 13,80 0,00 0,00", subtotal="565,80", pago="565,80", extra=tabela))
    assert (r["valor_consumo"], r["valor_total"]) == ("13.80", "565.80") and r["alerta_pagamento"] == ""


# Caso 110/20/20 do prompt (3.8), dados inventados: diária 110, estacionamento 20, consumo 20; pagamentos lançados 130 e 20.
TEXTO_110_20_20 = """ESTADA N° 654321/999 Hóspede
Apto: 0516 FULANO DE TAL SILVA - 111.444.777-35 - - SC
Check-in: 08/12/2026 16:43 Check-out: 09/12/2026 08:19
DIÁRIAS
DATA APTO. COMPOSIÇÃO N° PES. VALOR DA DIÁRIA
08/12/2026 0516 SINGLE 1 110,00
CONSUMOS
DESCRIÇÃO CONTA APTO. COMANDA DATA E HORA VALOR UN. QTD. VALOR TOTAL
ESTACIONAMENTO 20,00
ESTACIONAMENTO 0516 000000000 08/12/2026 16:47:55 20,00 S/T 1 20,00
FRIGOBAR 20,00
AGUA 0516 000000001 08/12/2026 17:10:00 20,00 S/T 1 20,00
CRÉDITOS/ADIANTAMENTOS
PAGAMENTO [11111] 0516 07/12/2026 17:01:02 PIX -130,00
PAGAMENTO [22222] 0516 08/12/2026 16:50:43 PIX -20,00
DIÁRIAS CONSUMOS TELEFONEMAS OUTRAS DESP.
110,00 40,00 0,00 0,00 SUBTOTAL: 150,00
"""


def test_110_20_20_cada_item_mantem_seu_valor_e_os_pagamentos_ambiguos_viram_aviso():
    r = reserva.ler_reserva(TEXTO_110_20_20)
    assert (r["valor_diaria"], r["valor_consumo"], r["valor_estacionamento"], r["valor_total"]) == ("110.00", "20.00", "20.00", "150.00")
    assert r["conciliacao"]["estado"] == "ambiguo" and len(r["conciliacao"]["combinacoes"]) == 2
    assert any("mais de um agrupamento" in a for a in r["avisos"])
    assert not r["alerta_pagamento"]      # pagou tudo: não pede comprovante


def test_nome_do_hospede_vem_do_quadro_hospede_do_extrato_mesmo_sem_cpf():
    texto = "ESTADA N° 26700/0\nApto: 101\nHóspede\nMARIA EXEMPLO DA SILVA -  - EX\nCheck-in:  Check-out:  Prev. Saída: 03/01/2027\nFatura\nNome: BOOKING\n"
    r = reserva.ler_reserva(texto)
    assert r["hospede"] == "MARIA EXEMPLO DA SILVA" and r["estada"] == "26700"
    # com a linha "NOME - CPF" (formato do Cecomtur) e sem o quadro, vale o nome dela
    assert reserva.ler_reserva("ESTADA N° 123456/0\nJOAO TESTE - 111.444.777-35 - EX\n")["hospede"] == "JOAO TESTE"
