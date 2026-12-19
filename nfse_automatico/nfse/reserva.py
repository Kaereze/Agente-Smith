"""Leitura do texto (OCR) do print da "Nota de Hospedagem" da reserva, para o conferente da tela.

Regras combinadas com o João (10/12/2026, revistas em 12/12/2026):
- Referência = "NOME DO HÓSPEDE - Nº DA ESTADA" (o número antes da barra: "123456/999" vira "123456").
- Check-in = a PRIMEIRA data da tabela de DIÁRIAS. As datas do cabeçalho só valem se a tabela não for lida (12/12/2026).
- O valor das diárias é o TOTAL da reserva, mesmo que as noites tenham valores bem diferentes: aí a descrição leva a média.
- ISSQN de 2,5% NUNCA conta, nem na nota nem na conferência do pagamento (quem pagou sem a taxa pagou tudo).
- Check-out = a ÚLTIMA data da tabela de DIÁRIAS + 1 dia (cada linha é uma noite).
- Quantidade de diárias = NOITES (datas diferentes da tabela); apartamentos = quantas linhas tem a mesma data
  (dois quartos na mesma reserva: "QUANTIDADE DE DIÁRIAS : 1 (2 APT)"); valor da diária = o valor dessas linhas.
- Consumo = o valor da coluna CONSUMOS do rodapé (0,00 = sem consumo, e a descrição não traz o trecho).
- Estacionamento = itens/grupos da tabela CONSUMOS com "ESTACION" ou "GARAGEM" (saem do consumo).
- Despesas = TELEFONEMAS do rodapé. OUTRAS DESP. é a taxa de ISS: fica FORA da nota (João, 10/12/2026).
- Pagamento: reserva faturada ("258-..." nas Observações) pede VOUCHER; sem pagamento lançado pede COMPROVANTE. Não barra.
- Datas das diárias NÃO precisam ser seguidas: a mesma data pode aparecer mais de uma vez (dois quartos na reserva).
- Diárias divididas com diferença de centavos (172,13 + 172,12): vale o TOTAL de diárias do rodapé (344,25), não 2 × 172,13.
- Pagamento: confere em CRÉDITOS/ADIANTAMENTOS se o que foi pago cobre o SUBTOTAL sem o ISSQN (sem pagamento = aviso).
- O hóspede pode pedir a nota só de uma parte (ex.: só o consumo): quem escolhe é a pessoa, na tela.

Nunca adivinha em silêncio: o que não achou ou não bateu vai em `avisos`, e a pessoa confere antes de usar.
"""
import re
from collections import Counter
from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal

from . import conciliacao, dps, validacao

_DATA = r"(\d{2}/\d{2}/\d{4})"
_DINHEIRO = r"(\d{1,3}(?:\.\d{3})*,\d{2})"


def _data(texto):
    return datetime.strptime(texto, "%d/%m/%Y").date()


def _valor(texto):
    return Decimal(texto.replace(".", "").replace(",", "."))


def _br(valor):
    return f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


# O OCR troca letras por números parecidos (visto no print real de 10/12/2026: "D6/12/2026", "B55,00").
# Só corrige DENTRO de algo com cara de data ou de dinheiro; palavras ficam como estão.
_TROCAS = str.maketrans("DOoIl|BSpP", "0001118500")
_PARECE_DATA = re.compile(r"(?<![\w/])[0-9DOoIl|BSpP]{2}/[0-9DOoIl|BSpP]{2}/[0-9DOoIl|BSpP]{4}(?![\w/])")
_PARECE_DINHEIRO = re.compile(r"(?<![\w,.])[0-9DOoIl|BSpP]{1,3}(?:\.[0-9DOoIl|BSpP]{3})*,[0-9DOoIl|BSpP]{2}(?![\w,])")


_ESPACO_NA_VIRGULA = re.compile(r"(?<![\w,.])([0-9DOoIl|BSpP]{1,3}),\s+([0-9DOoIl|BSpP]{2})(?![\w,])")   # "6, 90", "O, DO"


def _corrigir_ocr(linha):
    linha = _ESPACO_NA_VIRGULA.sub(lambda m: f"{m.group(1)},{m.group(2)}" if any(c.isdigit() for c in m.group(0)) else m.group(0), linha)

    def troca(m):
        bloco = m.group(0)
        return bloco.translate(_TROCAS) if any(ch.isdigit() for ch in bloco) else bloco
    return _PARECE_DINHEIRO.sub(troca, _PARECE_DATA.sub(troca, linha))


def _secao_diarias(linhas):
    """Linhas da tabela de DIÁRIAS: depois do título "DIÁRIAS" ou do cabeçalho "DATA APTO. COMPOSIÇÃO ... VALOR DA DIÁRIA"
    (o OCR às vezes perde o título), até CRÉDITOS/ADIANTAMENTOS ou o rodapé."""
    inicio = next((i for i, li in enumerate(linhas)
                   if re.fullmatch(r"\W*DI[ÁA]RIAS\W*", li.strip(), re.I) or re.search(r"COMPOSI|VALOR DA DI", li, re.I)), -1)
    fim = next((j for j in range(inicio + 1, len(linhas)) if re.search(r"CR[ÉE]DITOS|ADIANTAMENTOS|CONSUMOS", linhas[j], re.I)), len(linhas))
    return linhas[inicio + 1:fim]


# "ESTACIONAMENTO" ou garagem, com tolerância aos erros típicos do OCR (C↔G, S↔5, A↔4, 1ª letra perdida:
# "ESTAGIONAMENT0", "E5TACIONAMENTO", "STACIONAMENTO").
# Visto em 11/12/2026: o grupo fica sobre fundo amarelo no print e o OCR troca letras, então a palavra exata não serve.
_ESTAC = re.compile(r"(?<![A-Za-zÀ-ÿ])E?[S5]T[A4][CG]|GARAGEM", re.I)


_ISS = re.compile(r"(?<![A-Za-z])ISS(?:\s?QN)?(?![A-Za-z])", re.I)


def _nos_consumos(linhas, padrao):
    """Soma o que casa com `padrao` na tabela CONSUMOS: o grupo (ex.: "ESTACIONAMENTO 30,00") ou, sem grupo, os itens."""
    # Começo: o título CONSUMOS (o OCR às vezes junta com a linha de baixo: "CONSUMOS ESTACIONAMENTO 40,00", visto em
    # 10/12/2026) e, se o OCR perdeu o título, logo depois da tabela de DIÁRIAS. O rodapé (com TELEFONEMAS) não conta.
    ini = next((i for i, li in enumerate(linhas)
                if re.match(r"\W*CONSUMOS\b", li.strip(), re.I) and not re.search(r"TELEFONEMAS|OUTRAS", li, re.I)), None)
    if ini is None:
        cab = next((i for i, li in enumerate(linhas) if re.search(r"COMPOSI|VALOR DA DI", li, re.I)), None)
        if cab is None:
            return Decimal("0.00")
        ini = cab + 1
    fim = next((j for j in range(ini + 1, len(linhas)) if re.search(r"CR[ÉE]DITOS|ADIANTAMENTOS|TELEFONEMAS", linhas[j], re.I)), len(linhas))
    grupos, itens = Decimal("0.00"), Decimal("0.00")
    for li in linhas[ini:fim]:
        if not padrao.search(li):
            continue
        valores = re.findall(_DINHEIRO, li)
        if not valores:
            continue
        if re.search(_DATA, li):                 # item lançado: tem data e hora
            itens += _valor(valores[-1])
        else:                                    # linha de grupo: só o nome e o total
            grupos += _valor(valores[-1])
    return grupos or itens


_FORMAS = r"(Cart[ãa]o de Cr[ée]dito|Cart[ãa]o de D[ée]bito|PIX|Dinheiro|Transfer[êe]ncia|Dep[óo]sito|Fatura(?:d[oa])?|Boleto)"


def _creditos(linhas):
    """Linhas da tabela CRÉDITOS/ADIANTAMENTOS, uma por pagamento: valor (o último dinheiro da linha; na reserva vem negativo,
    ex.: "-344,25", o sinal não importa), forma, descrição e o tipo pelo que a descrição diz:
    "estacionamento" (ex.: "PAG. REF. A ESTACIONAMENTO"), "diarias" (ex.: "DIÁRIA FULANO - NOVEMBRO") ou "" (sem nome claro)."""
    ini = next((i for i, li in enumerate(linhas) if re.search(r"CR[ÉE]DITOS|ADIANTAMENTOS", li, re.I)), None)
    if ini is None:
        return []
    pagos = []
    for li in linhas[ini + 1:]:
        if re.search(r"CONSUMOS|TELEFONEMAS|SUBTOTAL|SALDO", li, re.I):
            break
        valores = re.findall(_DINHEIRO, li)
        if valores:
            forma = re.search(_FORMAS, li, re.I)
            descricao = re.split(r"\s\d{2,}\s", li, maxsplit=1)[0]          # até o apartamento/documento
            tipo = "estacionamento" if _ESTAC.search(descricao) else ("diarias" if re.search(r"DI[ÁA]RIA", descricao, re.I) else "")
            pagos.append({"valor": _valor(valores[-1]), "forma": forma.group(1) if forma else "", "descricao": descricao.strip(), "tipo": tipo})
    return pagos


def _pagamentos(linhas):
    """Compatibilidade: (valor pago, forma) de cada linha de _creditos."""
    return [(c["valor"], c["forma"]) for c in _creditos(linhas)]


def _e_iss(valor, *bases):
    """`valor` é os 2,5% de alguma das `bases`? (tolerância de 2 centavos pelo arredondamento)"""
    return valor > 0 and any(abs(valor - (b * Decimal("0.025")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)) <= Decimal("0.02")
                             for b in bases if b)


def ler_reserva(texto):
    """Devolve os campos achados no texto da reserva + `avisos` (lista do que a pessoa precisa conferir)."""
    t = (texto or "").replace("º", "°").replace("–", "-")
    linhas = [_corrigir_ocr(li) for li in t.splitlines() if li.strip()]
    t = "\n".join(linhas)
    avisos = []
    r = {"referencia": "", "nome": "", "hospede": "", "cpf": "", "estada": "", "checkin": "", "checkout": "", "diarias": 0, "apartamentos": 1,
         "valor_diaria": "", "valor_consumo": "0.00", "valor_estacionamento": "0.00", "valor_despesas": "0.00",
         "valor_total_diarias": "", "descricao": "", "rascunho": [], "valor_total": "", "noites": [],
         "pagamento": "", "faturada": "", "alerta_pagamento": "", "conferido": []}
    conferido = []      # o que bateu (aparece em verde na tela)

    m = re.search(r"ESTADA\s*N\S*\s*(\d{3,})\s*/?", t, re.I)
    if not m:
        # o OCR perde o "ESTADA Nº" do quadro do canto (visto em 11/12/2026: "Faia 20457/999"); o número vem antes de "/999"
        m = re.search(r"(?<!\d)(\d{3,})\s*/\s*999(?!\d)", t)
    r["estada"] = m.group(1) if m else ""
    if not m:
        avisos.append("não achei o número da ESTADA")

    # Nome em maiúscula ou não (o OCR já leu o nome em minúscula); só letras e espaços antes de " - CPF".
    # o OCR às vezes abre um espaço junto do ponto ("111.444 .777-35"): tolerado; o dígito verificador continua mandando
    m = re.search(r"([A-Za-zÀ-ÿ][A-Za-zÀ-ÿ' ]{2,}?)\s*-\s*(\d{3}[ \t]?\.?[ \t]?\d{3}[ \t]?\.?[ \t]?\d{3}\s*-?\s*\d{2})", t)
    if m:
        r["nome"] = re.sub(r"\s+", " ", m.group(1)).strip().upper()
        cpf = validacao.so_alfanum(m.group(2))
        if validacao.cpf_valido(cpf):
            r["cpf"] = cpf
        else:
            avisos.append(f"CPF lido ({m.group(2).strip()}) não fecha a conta: confira na imagem")
    else:
        avisos.append("não achei o nome e o CPF do hóspede (linha 'NOME - CPF - ...')")
    if r["nome"] and r["estada"]:
        r["referencia"] = f"{r['nome']} - {r['estada']}"
    # Nome do HÓSPEDE da reserva, como está no quadro "Hóspede" do extrato (ex.: "VERA LUCIA ... - - EX", sem CPF). É o nome do arquivo da
    # nota (16/12/2026); o tomador (quem recebe a nota) pode ser outra pessoa. Sem o quadro, vale o nome da linha "NOME - CPF".
    h = re.search(r"H[óo]spede\b[^\w\n]{0,3}\s*([A-Za-zÀ-ÿ][A-Za-zÀ-ÿ' ]{2,}?)\s*(?:-|\n|$)", t)
    r["hospede"] = re.sub(r"\s+", " ", h.group(1)).strip().upper() if h else r["nome"]

    m = re.search(r"\w?heck\W{0,2}[iíl1|]n\W{0,3}" + _DATA, t, re.I)          # aceita "Eheckin:" (OCR, 10/12/2026)
    checkin = _data(m.group(1)) if m else None
    if not checkin:
        # O rótulo "Check-in:" sai estragado ("Eneckin:", "teia") ou some. A linha do cabeçalho tem sempre as três datas na
        # mesma ordem: Check-in, Check-out, Prev. Saída. Com as três, a primeira é o check-in.
        linha_cab = next((li for li in linhas if re.search(r"Check\W{0,2}out", li, re.I) and re.search(r"Prev", li, re.I)), "")
        datas_cab = re.findall(_DATA, linha_cab)
        if len(datas_cab) >= 3:
            checkin = _data(datas_cab[0])

    noites = []
    for li in _secao_diarias(linhas):
        # tolera 1 a 3 símbolos soltos antes da data e lixo depois do valor ("| 06/12/2026 ... 285,00 |"): o OCR põe traços da grade da tabela
        m = re.match(r"\W{0,3}" + _DATA + r"\b.*?" + _DINHEIRO + r"[\W_]*$", li)
        if m:
            noites.append((_data(m.group(1)), _valor(m.group(2))))
    r["noites"] = [[d.isoformat(), str(v)] for d, v in noites]
    if not noites:
        avisos.append("não achei as linhas da tabela de DIÁRIAS")
    else:
        por_data = Counter(d for d, _ in noites)
        r["diarias"] = len(por_data)                            # noites
        r["apartamentos"] = max(por_data.values())              # quartos na mesma noite
        valores = Counter(v for _, v in noites)
        diaria = valores.most_common(1)[0][0]
        r["valor_diaria"] = str(diaria)
        ultima = max(d for d, _ in noites)
        r["checkout"] = (ultima + timedelta(days=1)).isoformat()
        datas = sorted(d for d, _ in noites)
        if not checkin:
            checkin = datas[0]                         # sem o cabeçalho, a primeira diária é o check-in
        elif datas[0] != checkin:
            avisos.append(f"a primeira diária ({datas[0]:%d/%m/%Y}) não é o dia do check-in do cabeçalho ({checkin:%d/%m/%Y}): "
                          "usei a diária, confira")
            checkin = datas[0]

    if checkin:
        r["checkin"] = checkin.isoformat()
    else:
        avisos.append("não achei a data de Check-in")

    m = re.search(r"\w?heck\W{0,2}[o0]ut\W{0,3}" + _DATA, t, re.I)
    if m and r["checkout"] and _data(m.group(1)).isoformat() != r["checkout"]:
        avisos.append(f"o Check-out da reserva ({m.group(1)}) é diferente do calculado pelas diárias: confira")
    elif not r["checkout"]:
        # Plano B (11/12/2026): sem a tabela de diárias lida, o Check-out vem do cabeçalho ("Check-out:" e, se o OCR o perdeu,
        # "Prev. Saída:") e as noites = check-out − check-in. Preenche sozinho; a pessoa só corrige se precisar.
        saida = m or re.search(r"Prev\W{0,3}\s*Sa[ií]da\W{0,3}" + _DATA, t, re.I)
        if saida and checkin and _data(saida.group(1)) >= checkin:
            fim = _data(saida.group(1))
            r["checkout"] = fim.isoformat()
            noites_cab = (fim - checkin).days
            if noites_cab >= 1:
                r["diarias"] = noites_cab
            avisos.append(f"sem a tabela de diárias, usei o {'Check-out' if m else 'Prev. Saída'} do cabeçalho ({fim:%d/%m/%Y}) "
                          f"e {noites_cab} noite(s) (check-out − check-in): confira")
        elif saida and not checkin:
            avisos.append("achei o Check-out no cabeçalho, mas não o Check-in: confira as datas")

    estacionamento = _nos_consumos(linhas, _ESTAC)
    iss_nos_consumos = _nos_consumos(linhas, _ISS)
    creditos = _creditos(linhas)
    rodape = next((i for i, li in enumerate(linhas) if re.search(r"CONSUMOS", li, re.I) and re.search(r"TELEFONEMAS|OUTRAS", li, re.I)), None)
    total_diarias = consumos = None
    despesas = taxa_iss = Decimal("0.00")
    if rodape is not None and rodape + 1 < len(linhas):
        valores = [_valor(v) for v in re.findall(_DINHEIRO, re.split(r"SUBTOTAL", linhas[rodape + 1], flags=re.I)[0])]
        if len(valores) >= 2:
            total_diarias, consumos = valores[0], valores[1]
            despesas = valores[2] if len(valores) > 2 else Decimal("0.00")          # TELEFONEMAS
            taxa_iss = valores[3] if len(valores) > 3 else Decimal("0.00")          # OUTRAS DESP. = taxa de ISS: fora da nota
    if rodape is None or total_diarias is None:
        avisos.append("não achei o rodapé DIÁRIAS / CONSUMOS: consumo ficou 0,00, confira")
    m = re.search(r"SUBTOTAL:?\s*" + _DINHEIRO, t, re.I)
    subtotal = _valor(m.group(1)) if m else None
    m = re.search(r"DESCONTO:?\s*" + _DINHEIRO, t, re.I)
    if m and _valor(m.group(1)) > 0:
        avisos.append(f"a reserva tem DESCONTO de R$ {_br(_valor(m.group(1)))}: a nota está sem o desconto, confira")
    soma = sum((v for _, v in noites), Decimal("0"))          # soma real das noites da tabela
    # ISSQN de 2,5% (João, 12/12/2026): essa taxa nunca conta. Ela aparece em OUTRAS DESP., mas o print também a mostra em
    # outros lugares; pela conta (2,5% do resto) dá para reconhecer e tirar.
    outras_desp = taxa_iss
    if despesas and total_diarias and _e_iss(despesas, total_diarias, total_diarias + consumos):
        taxa_iss, despesas = taxa_iss + despesas, Decimal("0.00")          # o OCR perdeu uma coluna do rodapé
        conferido.append(f"R$ {_br(taxa_iss)} é a taxa de ISS (ISSQN 2,5%): fica fora da nota")
    # com a tabela CONSUMOS no print, o consumo é de verdade, mesmo que dê 2,5% por coincidência
    tem_consumos = any(re.match(r"\W*CONSUMOS\b", li.strip(), re.I) and not re.search(r"TELEFONEMAS|OUTRAS", li, re.I) for li in linhas)
    if consumos and total_diarias and not tem_consumos and _e_iss(consumos - iss_nos_consumos, total_diarias):
        conferido.append(f"os consumos de R$ {_br(consumos - iss_nos_consumos)} são a taxa de ISS (ISSQN 2,5%): ficam fora da nota")
        taxa_iss, consumos = taxa_iss + consumos - iss_nos_consumos, iss_nos_consumos
    if noites and total_diarias is not None and _e_iss(total_diarias - soma, soma):
        conferido.append(f"o total de diárias do rodapé tem R$ {_br(total_diarias - soma)} de ISSQN 2,5%: fica fora da nota")
        taxa_iss, total_diarias = taxa_iss + total_diarias - soma, soma
    # Segunda fonte para o estacionamento: o pagamento em CRÉDITOS ("PAG. REF. A ESTACIONAMENTO"). Vale quando o OCR não
    # leu o nome nos CONSUMOS (fundo amarelo, letra trocada) e os R$ cairiam em "consumo" por engano.
    pago_estac = sum((c["valor"] for c in creditos if c["tipo"] == "estacionamento"), Decimal("0"))
    por_pagamento = False
    if estacionamento == 0 and pago_estac > 0 and consumos is not None and pago_estac <= consumos:
        estacionamento, por_pagamento = pago_estac, True
    elif estacionamento > 0 and pago_estac > 0 and pago_estac != estacionamento:
        avisos.append(f"estacionamento nos consumos (R$ {_br(estacionamento)}) diferente do pagamento de estacionamento "
                      f"lançado (R$ {_br(pago_estac)}): confira")
    if consumos is not None:
        consumo = consumos - estacionamento - iss_nos_consumos
        if consumo < 0:
            avisos.append("o estacionamento achado nos consumos passa do total de consumos do rodapé: confira")
            consumo = Decimal("0")
        r["valor_consumo"] = str(consumo)
    r["valor_estacionamento"] = str(estacionamento)
    r["valor_despesas"] = str(despesas)
    if despesas > 0:
        avisos.append(f"há TELEFONEMAS (R$ {_br(despesas)}): estão em 'Despesas'; confira se entram na nota")
    if iss_nos_consumos > 0:
        conferido.append(f"ISSQN de R$ {_br(iss_nos_consumos)} lançado nos consumos fica fora da nota")
    if por_pagamento:
        avisos.append(f"não li o nome do estacionamento nos CONSUMOS, mas há pagamento de estacionamento nos CRÉDITOS "
                      f"(R$ {_br(estacionamento)}): separei do consumo, confira no print")
    elif estacionamento > 0 and pago_estac == estacionamento:
        conferido.append(f"estacionamento R$ {_br(estacionamento)}: separado do consumo e igual ao pagamento lançado nos CRÉDITOS")
    elif estacionamento > 0:
        avisos.append(f"achei estacionamento nos consumos (R$ {_br(estacionamento)}): está separado do consumo")

    valores_noite = sorted({v for _, v in noites}, reverse=True)
    lista_de_valores = ", ".join("R$ " + _br(v) for v in valores_noite)
    total_reserva = soma
    if total_diarias is not None and (not noites or total_diarias != soma):
        outros = (consumos or Decimal("0")) + despesas + taxa_iss
        if not noites or subtotal is None or subtotal - outros != soma:
            total_reserva = total_diarias          # o rodapé manda, salvo quando o SUBTOTAL confirma a soma das linhas
        if noites:
            avisos.append(f"as {len(noites)} linhas de diárias da tabela somam R$ {_br(soma)}, mas o rodapé da reserva diz "
                          f"R$ {_br(total_diarias)} de diárias: usei R$ {_br(total_reserva)}, confira")
    pago = sum((c["valor"] for c in creditos), Decimal("0"))
    so_diarias = not (Decimal(r["valor_consumo"]) or estacionamento or despesas)
    portal = bool(re.search(r"HOTELBEDS", t, re.I)) or any(re.match(r"fatura", c["forma"], re.I) for c in creditos)
    if so_diarias and pago and not portal and _e_iss(total_reserva - pago, pago):
        conferido.append(f"a reserva mostra R$ {_br(total_reserva)}, 2,5% acima do pago: tirei os R$ {_br(total_reserva - pago)} "
                         "de ISSQN, a nota usa R$ " + _br(pago))
        taxa_iss, total_reserva = taxa_iss + total_reserva - pago, pago
    vezes = r["diarias"] * r["apartamentos"]
    if total_reserva > 0 and vezes:
        diaria = Decimal(r["valor_diaria"]) if r["valor_diaria"] else Decimal("0")
        if diaria * vezes != total_reserva:
            r["valor_total_diarias"] = str(total_reserva)
            if diaria and dps.total_das_diarias(diaria, r["diarias"], r["apartamentos"], total_reserva) == total_reserva:
                conferido.append(f"diárias divididas com diferença de centavos ({lista_de_valores}): "
                                 f"a nota usa o total de diárias da reserva, R$ {_br(total_reserva)}")
            else:
                media = (total_reserva / vezes).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                r["valor_diaria"] = str(media)
                usado = f"a nota usa o total da reserva, R$ {_br(total_reserva)}, e a descrição leva R$ {_br(media)} por diária"
                if noites and len(noites) != vezes:
                    avisos.append(f"algum quarto ficou menos noites ou com outro valor: {usado}, confira")
                elif len(valores_noite) > 1:
                    avisos.append(f"as diárias têm valores diferentes ({lista_de_valores}): {usado}, confira")
        elif len(valores_noite) > 1:
            avisos.append(f"as diárias têm valores diferentes ({lista_de_valores}): a nota usa o total da reserva, "
                          f"R$ {_br(total_reserva)}, confira")
        elif total_diarias == soma:
            conferido.append(f"diárias batem com o rodapé da reserva: R$ {_br(soma)}")
    tudo = total_reserva + Decimal(r["valor_consumo"]) + estacionamento + despesas
    r["valor_total"] = str(tudo) if tudo > 0 else ""
    if r["valor_total"]:
        r["descricao"] = dps.descricao_hospedagem(
            date.fromisoformat(r["checkin"]) if r["checkin"] else None, date.fromisoformat(r["checkout"]) if r["checkout"] else None,
            r["diarias"], Decimal(r["valor_diaria"]) if r["valor_diaria"] else None, Decimal(r["valor_consumo"]),
            estacionamento, despesas, apartamentos=r["apartamentos"])
        r["rascunho"] = dps.linhas_hospedagem(
            date.fromisoformat(r["checkin"]) if r["checkin"] else None, date.fromisoformat(r["checkout"]) if r["checkout"] else None,
            r["diarias"], Decimal(r["valor_diaria"]) if r["valor_diaria"] else None, Decimal(r["valor_consumo"]),
            estacionamento, despesas, apartamentos=r["apartamentos"])
    vai = Decimal(r["valor_total"]) if r["valor_total"] else Decimal("0")
    if outras_desp and _e_iss(outras_desp, vai, total_reserva):
        conferido.append(f"OUTRAS DESP. R$ {_br(outras_desp)} é a taxa de ISS (ISSQN 2,5%): fica fora da nota")
    elif outras_desp:
        avisos.append(f"OUTRAS DESP. R$ {_br(outras_desp)} não fecham os 2,5% de ISSQN: ficaram fora da nota, confira")
    iss = taxa_iss + iss_nos_consumos
    if subtotal is not None and vai and subtotal != vai:
        sobra = subtotal - vai - iss
        if sobra and not iss and _e_iss(sobra, vai, total_reserva):
            iss = sobra
            conferido.append(f"o SUBTOTAL tem R$ {_br(sobra)} de ISSQN 2,5%: fica fora da nota")
        elif sobra:
            avisos.append(f"SUBTOTAL da reserva (R$ {_br(subtotal)}) diferente da soma lida (R$ {_br(subtotal - sobra)}): confira")

    # Pagamento (regras do João, 10/12/2026). Nada disso barra a nota: quem decide é a pessoa, com o documento na mão.
    # - Reserva FATURADA (nº "258-..." nas Observações): o hóspede pagou a uma empresa parceira, que paga o hotel.
    #   Precisa do VOUCHER da reserva com o valor descrito.
    # - Sem pagamento lançado (ou faltando parte): pedir o COMPROVANTE de pagamento ao hóspede; com ele, pode emitir.
    pagos = _pagamentos(linhas)
    if subtotal is None:
        devido = vai or None
    else:
        devido = subtotal if subtotal == vai else subtotal - iss          # o ISSQN não é cobrado na conferência
    m = re.search(r"(?<!\d)258\s*-\s*(\d{3,})", t)
    r["faturada"] = f"258-{m.group(1)}" if m else ""
    pago = sum((v for v, _ in pagos), Decimal("0"))
    r["pagamento"] = str(pago) if pagos else ""
    formas = ", ".join(sorted({f for _, f in pagos if f}))
    falta = (devido - pago) if devido is not None else None
    alerta = ""
    hotelbeds = bool(re.search(r"HOTELBEDS", t, re.I))
    por_fatura = sum((c["valor"] for c in creditos if re.match(r"fatura", c["forma"], re.I)), Decimal("0"))
    direto = pago - por_fatura
    r["hotelbeds"] = hotelbeds
    r["creditos"] = [{"valor": str(c["valor"]), "forma": c["forma"], "descricao": c["descricao"], "tipo": c["tipo"]} for c in creditos]
    if hotelbeds or por_fatura > 0:
        quem = "HOTELBEDS" if hotelbeds else "FATURA"
        alerta = (f"RESERVA {quem}: R$ {_br(por_fatura)} foram lançados como FATURA (pagos a um portal/empresa, não ao hotel). "
                  "Para essa parte, peça o VOUCHER de pagamento e emita com ele: este print não basta."
                  + (f" Pago direto ao hotel (cartão, PIX, dinheiro): R$ {_br(direto)}." if direto > 0 else ""))
    elif r["faturada"]:
        alerta = (f"RESERVA FATURADA ({r['faturada']}): o hóspede pagou a uma empresa parceira. "
                  "Peça o VOUCHER da reserva com o valor descrito antes de emitir.")
    elif not pagos:
        alerta = ("SEM PAGAMENTO LANÇADO na reserva (CRÉDITOS/ADIANTAMENTOS vazio). "
                  "Peça o COMPROVANTE de pagamento ao hóspede; com ele, pode emitir.")
    elif falta is not None and falta > 0:
        alerta = (f"PAGAMENTO INCOMPLETO: lançado R$ {_br(pago)} de R$ {_br(devido)} (falta R$ {_br(falta)}; "
                  "talvez não lançaram a diária). Peça o COMPROVANTE de pagamento ao hóspede; com ele, pode emitir.")
    elif falta is not None and falta < 0 and not _e_iss(-falta, devido):
        avisos.append(f"pagamento lançado R$ {_br(pago)} é maior que o total da reserva R$ {_br(devido)}: confira")
    else:
        conferido.append(f"pagamento conferido: R$ {_br(pago)}" + (f" ({formas})" if formas else "")
                         + (f", já com R$ {_br(-falta)} de ISSQN, que não entra na nota" if falta and falta < 0 else ""))
    r["alerta_pagamento"] = alerta
    # Como os pagamentos se agrupam nos itens (só informa; o valor de cada item continua o do lançamento). Ver conciliacao.py.
    conc = conciliacao.conciliar({"diaria": total_reserva, "consumo": Decimal(r["valor_consumo"]), "estacionamento": estacionamento,
                                  "despesas": despesas}, [c["valor"] for c in creditos])
    r["conciliacao"] = conc
    if conc["estado"] == "ambiguo":
        opcoes = " OU ".join("; ".join(f"R$ {g['valor']} = {' + '.join(g['itens'])}" for g in comb) for comb in conc["combinacoes"])
        avisos.append(f"os pagamentos fecham com mais de um agrupamento dos itens ({opcoes}). O valor de cada item não muda; "
                      "só importa se for dividir a nota por pagamento: escolha com o print na mão")
    if alerta:
        avisos.insert(0, alerta)
    r["avisos"] = avisos
    r["conferido"] = conferido
    return r
