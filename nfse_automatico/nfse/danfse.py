"""DANFSe em PDF, gerado a partir do XML da NFS-e (NT 008 v1.02: a API de DANFSe do governo foi suspensa em 03/08/2026).

Segue o leiaute do DANFSe oficial emitido pelo portal (nota de produção conferida em 11/11/2026) e o texto da NT 008:
cabeçalho com a logomarca oficial, QR Code ao lado da identificação, blocos com o título na primeira célula, campos em quatro
colunas, "-" no que não consta no XML e o canhoto no rodapé. Não usa internet nem certificado e só imprime o que está no XML.
Se o XML for de teste (`tpAmb` = 2), escreve "NFS-e SEM VALIDADE JURÍDICA" em vermelho no cabeçalho.

Ainda a conferir com contador/legislação: ver `docs/cofre/diario/2026-11-11.md` (Total do IBS/CBS e valor líquido + IBS/CBS).
"""
import json
import os
import re
import xml.etree.ElementTree as ET
from decimal import Decimal

import qrcode
from reportlab.lib.colors import Color, black
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGO = os.path.join(RAIZ, "referencias", "oficiais", "logo_nfse_horizontal.png")
TABELA_MUNICIPIOS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "municipios_ibge.json")   # Anexo A (IBGE)
URL_CONSULTA = "https://www.nfse.gov.br/ConsultaPublica/?tpc=1&chave="      # NT 008 2.4.3: sempre este endereço
CINZA = Color(0.95, 0.95, 0.95)       # 5% de densidade
VERMELHO = Color(1, 0, 0)
CM = 28.3465

EMITENTE = {"1": "Prestador", "2": "Tomador", "3": "Intermediário"}
SITUACAO = {"100": "NFS-e Gerada"}
FINALIDADE = {"0": "NFS-e regular"}
SIMPLES = {"1": "Não optante", "2": "Optante - Microempreendedor Individual (MEI)", "3": "Optante - Microempresa ou Empresa de Pequeno Porte (ME/EPP)"}
REG_APURACAO = {"1": "Regime de apuração dos tributos federais e municipal pelo SN",
                "2": "Tributos federais pelo SN e ISSQN por fora do SN",
                "3": "Tributos federais e municipal por fora do SN"}
TRIB_ISSQN = {"1": "Operação Tributável", "2": "Imunidade", "3": "Exportação de Serviço", "4": "Não Incidência"}
RET_ISSQN = {"1": "Não Retido", "2": "Retido pelo Tomador", "3": "Retido pelo Intermediário"}
RET_PISCOFINS = {"0": "0 - PIS/COFINS/CSLL Não Retidos", "3": "3 - PIS/COFINS/CSLL Retidos", "4": "4 - PIS/COFINS Retidos, CSLL Não Retido",
                 "5": "5 - PIS Retido, COFINS/CSLL Não Retido", "6": "6 - COFINS Retido, PIS/CSLL Não Retido"}


def _fontes():
    """(conteúdo, negrito). NT 008 2.4: Arial nos títulos e Microsoft Sans Serif nos conteúdos."""
    pasta = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
    normal, negrito, sans = (os.path.join(pasta, n) for n in ("arial.ttf", "arialbd.ttf", "micross.ttf"))
    conteudo = "Helvetica"
    if os.path.isfile(sans):
        pdfmetrics.registerFont(TTFont("MSSansSerif", sans))
        conteudo = "MSSansSerif"
    if os.path.isfile(normal) and os.path.isfile(negrito):
        pdfmetrics.registerFont(TTFont("Arial", normal))
        pdfmetrics.registerFont(TTFont("Arial-Bold", negrito))
        return (conteudo if conteudo != "Helvetica" else "Arial"), "Arial-Bold"
    return conteudo, "Helvetica-Bold"


def _ler(caminho):
    arvore = ET.parse(caminho)
    for e in arvore.iter():                       # tira os namespaces para achar as tags pelo nome
        e.tag = re.sub(r"^\{.*?\}", "", e.tag)
    return arvore.getroot()


def _t(no, caminho, padrao="-"):
    achado = no.find(caminho) if no is not None else None
    return achado.text.strip() if achado is not None and achado.text and achado.text.strip() else padrao


def _tem(no, caminho):
    return no is not None and no.find(caminho) is not None


def _dec(v):
    try:
        return Decimal(v)
    except Exception:
        return None


def _dinheiro(v, padrao="-"):
    d = _dec(v)
    return padrao if d is None else "R$ " + f"{d:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _pct(v, padrao="-"):
    d = _dec(v)
    return padrao if d is None else f"{d:.2f}".replace(".", ",") + " %"


def _doc(no):
    cnpj, cpf, nif = _t(no, "CNPJ", ""), _t(no, "CPF", ""), _t(no, "NIF", "")
    if len(cnpj) == 14:
        return f"{cnpj[:2]}.{cnpj[2:5]}.{cnpj[5:8]}/{cnpj[8:12]}-{cnpj[12:]}"
    if len(cpf) == 11:
        return f"{cpf[:3]}.{cpf[3:6]}.{cpf[6:9]}-{cpf[9:]}"
    return cnpj or cpf or nif or "-"


def _fone(v):
    n = re.sub(r"\D", "", v or "")
    if len(n) == 11:
        return f"({n[:2]}) {n[2:7]}-{n[7:]}"
    if len(n) == 10:
        return f"({n[:2]}) {n[2:6]}-{n[6:]}"
    return v if v and v != "-" else "-"


def _cep(v):
    n = re.sub(r"\D", "", v or "")
    return f"{n[:2]}.{n[2:5]}-{n[5:]}" if len(n) == 8 else (v or "-")


def _ibge(v):
    n = re.sub(r"\D", "", v or "")
    return f"{n[:2]}.{n[2:]}" if len(n) == 7 else (v or "-")


def _nbs(v):
    n = re.sub(r"\D", "", v or "")
    return f"{n[0]}.{n[1:5]}.{n[5:7]}.{n[7:]}" if len(n) == 9 else (v or "-")


def _trib_nac(v):
    n = re.sub(r"\D", "", v or "")
    return f"{n[:2]}.{n[2:4]}.{n[4:]}" if len(n) == 6 else (v or "-")


def _data_hora(v):
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})T(\d{2}:\d{2}:\d{2})", v or "")
    return f"{m.group(3)}/{m.group(2)}/{m.group(1)} {m.group(4)}" if m else (v or "-")


def _data(v):
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", v or "")
    return f"{m.group(3)}/{m.group(2)}/{m.group(1)}" if m else (v or "-")


_MUN = None


def _municipio(cod, uf_xml="", nome_xml=""):
    """(nome, UF) pelo código IBGE (Anexo A do governo); cai no que veio no XML se o código não estiver na tabela."""
    global _MUN
    if _MUN is None:
        try:
            with open(TABELA_MUNICIPIOS, encoding="utf-8") as f:
                _MUN = json.load(f)
        except OSError:
            _MUN = {}
    nome, uf = _MUN.get(cod or "", [nome_xml or "-", uf_xml or ""])
    return nome, uf or uf_xml


def _mun_uf(cod, uf_xml="", nome_xml="", sufixo=""):
    nome, uf = _municipio(cod, uf_xml, nome_xml)
    return f"{nome} / {uf}{sufixo}" if uf else nome


def _endereco(end):
    if end is None:
        return "-"
    partes = [_t(end, "xLgr", ""), _t(end, "nro", ""), _t(end, "xCpl", ""), _t(end, "xBairro", "")]
    return ", ".join(p for p in partes if p) or "-"


def _pessoa(no, end):
    """Campos comuns de prestador/tomador. `end` é o nó de endereço (enderNac no prestador, end no tomador)."""
    nac = (end.find("endNac") if end is not None and end.find("endNac") is not None else end)
    cmun = _t(nac, "cMun", "")
    return {"doc": _doc(no), "im": _t(no, "IM"), "fone": _fone(_t(no, "fone", "")), "nome": _t(no, "xNome"), "email": _t(no, "email"),
            "mun": _mun_uf(cmun, _t(nac, "UF", "")) if cmun else "-", "ibge_cep": f"{_ibge(cmun)} / {_cep(_t(nac, 'CEP', ''))}" if cmun else "-",
            "end": _endereco(end)}


def dados_da_nfse(caminho_xml):
    """Lê o XML da NFS-e e devolve os campos já formatados para o PDF (também usado nos testes)."""
    raiz = _ler(caminho_xml)
    inf = raiz.find("infNFSe")
    if inf is None:
        raise ValueError("este XML não é uma NFS-e (não achei infNFSe)")
    dps = inf.find("DPS/infDPS")
    emit, val = inf.find("emit"), inf.find("valores")
    toma, serv, ibs, ibs_dps = dps.find("toma"), dps.find("serv"), inf.find("IBSCBS"), dps.find("IBSCBS")
    trib = dps.find("valores/trib")
    chave = inf.get("Id", "")[3:]
    prest = _pessoa(emit, emit.find("enderNac"))
    if prest["fone"] == "-":
        prest["fone"] = _fone(_t(dps, "prest/fone", ""))
    if prest["im"] == "-":
        prest["im"] = _t(dps, "prest/IM")
    tom = _pessoa(toma, toma.find("end")) if toma is not None else None
    cod_local = _t(serv, "locPrest/cLocPrestacao", "")
    tot_trib = ""
    if _tem(trib, "totTrib/pTotTrib"):
        tot_trib = (f"Federais: {_pct(_t(trib, 'totTrib/pTotTrib/pTotTribFed', ''))}; Estaduais: {_pct(_t(trib, 'totTrib/pTotTrib/pTotTribEst', ''))}; "
                    f"Municipais: {_pct(_t(trib, 'totTrib/pTotTrib/pTotTribMun', ''))};")
    elif _tem(trib, "totTrib/vTotTrib"):
        tot_trib = (f"Federais: {_dinheiro(_t(trib, 'totTrib/vTotTrib/vTotTribFed', ''))}; Estaduais: {_dinheiro(_t(trib, 'totTrib/vTotTrib/vTotTribEst', ''))}; "
                    f"Municipais: {_dinheiro(_t(trib, 'totTrib/vTotTrib/vTotTribMun', ''))};")
    elif _tem(trib, "totTrib/pTotTribSN"):
        tot_trib = f"Simples Nacional: {_pct(_t(trib, 'totTrib/pTotTribSN', ''))};"
    infos = [f"Totais aproximados dos Tributos cfe. Lei n° 12.741/2012: {tot_trib}" if tot_trib else "", _t(dps, "infoCompl/xInfComp", "")]
    v_ibs, v_cbs = _dec(_t(ibs, "totCIBS/gIBS/vIBSTot", "")), _dec(_t(ibs, "totCIBS/gCBS/vCBS", ""))
    total_ibscbs = (v_ibs or Decimal(0)) + (v_cbs or Decimal(0))
    v_liq = _dec(_t(val, "vLiq", ""))
    ind_dest = _t(ibs_dps, "indDest", "")
    return {
        "chave": chave, "amb": _t(dps, "tpAmb", "1"), "amb_gerador": _t(inf, "ambGer"), "tp_ambiente": _t(dps, "tpAmb"),
        "municipio_emissor": _mun_uf(_t(dps, "cLocEmi", ""), "", _t(inf, "xLocEmi")).replace(" / ", " - "),
        "n_nfse": _t(inf, "nNFSe"), "competencia": _data(_t(dps, "dCompet", "")), "emissao": _data_hora(_t(inf, "dhProc", "")),
        "n_dps": _t(dps, "nDPS"), "serie": _t(dps, "serie"), "emissao_dps": _data_hora(_t(dps, "dhEmi", "")),
        "emitente": EMITENTE.get(_t(dps, "tpEmit", ""), "-"), "situacao": SITUACAO.get(_t(inf, "cStat", ""), _t(inf, "cStat")),
        "finalidade": FINALIDADE.get(_t(dps, "finNFSe", ""), "-"),
        "prest": prest, "prest_simples": SIMPLES.get(_t(dps, "prest/regTrib/opSimpNac", ""), "-"),
        "prest_regime": REG_APURACAO.get(_t(dps, "prest/regTrib/regApTribSN", ""), "-"),
        "tomador": tom is not None, "toma": tom,
        "destinatario": ("O DESTINATÁRIO É O PRÓPRIO TOMADOR/ADQUIRENTE DA OPERAÇÃO" if ibs_dps is not None and ind_dest == "0"
                         else "DESTINATÁRIO DA OPERAÇÃO NÃO IDENTIFICADO NA NFS-e"),
        "intermediario": "INTERMEDIÁRIO DA OPERAÇÃO NÃO IDENTIFICADO NA NFS-e",
        "c_trib": f"{_trib_nac(_t(serv, 'cServ/cTribNac', ''))} / {_t(serv, 'cServ/cTribMun')}", "nbs": _nbs(_t(serv, "cServ/cNBS", "")),
        "x_trib_nac": _t(inf, "xTribNac"), "local_prest": _mun_uf(cod_local, "", _t(inf, "xLocPrestacao"), " / -") if cod_local else "-",
        "descricao": _t(serv, "cServ/xDescServ"),
        "trib_issqn": TRIB_ISSQN.get(_t(dps, "valores/trib/tribMun/tribISSQN", ""), "-"),
        "local_incid": _mun_uf(_t(inf, "cLocIncid", ""), "", _t(inf, "xLocIncid"), " / -"),
        "bc_issqn": _dinheiro(_t(val, "vBC", "")), "aliq_issqn": _pct(_t(val, "pAliqAplic", "")),
        "ret_issqn": RET_ISSQN.get(_t(dps, "valores/trib/tribMun/tpRetISSQN", ""), "-"), "v_issqn": _dinheiro(_t(val, "vISSQN", "")),
        "irrf": _dinheiro(_t(trib, "tribFed/vRetIRRF", "")), "cp": _dinheiro(_t(trib, "tribFed/vRetCP", "")),
        "csll": _dinheiro(_t(trib, "tribFed/vRetCSLL", "")), "pis": _dinheiro(_t(trib, "tribFed/piscofins/vPis", "")),
        "cofins": _dinheiro(_t(trib, "tribFed/piscofins/vCofins", "")),
        "ret_pis": RET_PISCOFINS.get(_t(trib, "tribFed/piscofins/tpRetPisCofins", ""), _t(trib, "tribFed/piscofins/tpRetPisCofins")),
        "ibs": ibs is not None,
        "cst_class": f"{_t(ibs_dps, 'valores/trib/CST')} / {_t(ibs_dps, 'valores/trib/cClassTrib')}" if ibs is not None else "- / -",
        "ind_op": (f"{_t(ibs_dps, 'cIndOp')} / {_ibge(_t(ibs, 'cLocalidadeIncid', ''))} / {_t(ibs, 'xLocalidadeIncid')} / "
                   f"{_municipio(_t(ibs, 'cLocalidadeIncid', ''))[1] or '-'}") if ibs is not None else "- / - / - / -",
        "ibs_excl": "-", "ibs_bc": _dinheiro(_t(ibs, "valores/vBC", "")),
        "ibs_red": f"{_pct(_t(ibs, 'valores/uf/pRedAliqUF', ''))} / {_pct(_t(ibs, 'valores/fed/pRedAliqCBS', ''))}" if ibs is not None else "- / -",
        "ibs_aliq": f"{_pct(_t(ibs, 'valores/uf/pIBSUF', ''))} / {_pct(_t(ibs, 'valores/mun/pIBSMun', ''))}" if ibs is not None else "- / -",
        "ibs_mun_ef": _pct(_t(ibs, "valores/mun/pAliqEfetMun", "")), "ibs_mun_v": _dinheiro(_t(ibs, "totCIBS/gIBS/gIBSMunTot/vIBSMun", "")),
        "ibs_uf_ef": _pct(_t(ibs, "valores/uf/pAliqEfetUF", "")), "ibs_uf_v": _dinheiro(_t(ibs, "totCIBS/gIBS/gIBSUFTot/vIBSUF", "")),
        "v_ibs": _dinheiro(_t(ibs, "totCIBS/gIBS/vIBSTot", "")), "cbs": _pct(_t(ibs, "valores/fed/pCBS", "")),
        "cbs_ef": _pct(_t(ibs, "valores/fed/pAliqEfetCBS", "")), "v_cbs": _dinheiro(_t(ibs, "totCIBS/gCBS/vCBS", "")),
        "v_serv": _dinheiro(_t(dps, "valores/vServPrest/vServ", "")), "desc_incond": _dinheiro(_t(dps, "valores/vDescCondIncond/vDescIncond", "")),
        "desc_cond": _dinheiro(_t(dps, "valores/vDescCondIncond/vDescCond", "")), "retencoes": "-",
        "v_liq": _dinheiro(_t(val, "vLiq", "")), "total_ibscbs": _dinheiro(total_ibscbs),
        "v_liq_ibscbs": _dinheiro(_t(ibs, "totCIBS/vTotNF", "")) if ibs is not None else _dinheiro((v_liq or Decimal(0)) + total_ibscbs),
        "info": "  ".join(i for i in infos if i),
    }


def dados_do_hotel(caminho_xml):
    """Só o que é do HOTEL numa NFS-e já emitida, para a pré-visualização da próxima: o governo preenche o nome, o endereço e a
    alíquota do ISSQN, que não vão na DPS. Nada do tomador, da descrição nem dos valores sai daqui."""
    inf = _ler(caminho_xml).find("infNFSe")
    emit = inf.find("emit") if inf is not None else None
    if emit is None:
        raise ValueError("este XML não é uma NFS-e (não achei o emitente)")
    p = _pessoa(emit, emit.find("enderNac"))
    return {"cnpj": re.sub(r"\W", "", _t(emit, "CNPJ", "")), "nome": p["nome"], "im": p["im"], "fone": p["fone"], "email": p["email"],
            "mun": p["mun"], "ibge_cep": p["ibge_cep"], "end": p["end"],
            "cod_trib_nac": _t(inf, "DPS/infDPS/serv/cServ/cTribNac", ""), "x_trib_nac": _t(inf, "xTribNac", ""),
            "aliq_issqn": _t(inf, "valores/pAliqAplic", "")}


class _Folha:
    """Desenha em colunas iguais. Cada item de uma linha é (coluna, largura_em_colunas, rótulo, valor, sombra)."""

    def __init__(self, c, fonte, negrito, x0, largura):
        self.c, self.f, self.n, self.x0, self.w, self.y = c, fonte, negrito, x0, largura, 0

    def _linhas(self, valor, w):
        return simpleSplit(str(valor), self.f, 7, w - 6) if valor not in (None, "") else []

    def linha(self, itens, colunas=4, largura=None, h_min=21, h_fixa=None):
        c, total = self.c, largura or self.w
        cw = total / colunas
        h = h_fixa or max([h_min] + [11 + 8.5 * len(self._linhas(v, cw * span)) for _, span, _, v, _ in itens])
        for col, span, rotulo, valor, sombra in itens:
            x, w = self.x0 + col * cw, cw * span
            if sombra:
                c.setFillColor(CINZA); c.rect(x, self.y - h, w, h, fill=1, stroke=0)
            c.setFillColor(black)
            tamanho = 7 if (sombra and not valor) else 6
            c.setFont(self.n, tamanho); c.drawString(x + 3, self.y - 8, rotulo)
            c.setFont(self.f, 7)
            for k, texto in enumerate(self._linhas(valor, w)):
                c.drawString(x + 3, self.y - 17 - 8.5 * k, texto)
        self.y -= h
        return h

    def traco(self):
        self.c.setLineWidth(0.5); self.c.line(self.x0, self.y, self.x0 + self.w, self.y)

    def aviso(self, texto):
        """Linha de texto centralizado entre dois traços (blocos suprimidos, NT 008 2.3)."""
        self.traco()
        self.c.setFillColor(black); self.c.setFont(self.f, 7)
        self.c.drawCentredString(self.x0 + self.w / 2, self.y - 8.2, texto)
        self.y -= 11
        self.traco()


def gerar_pdf(caminho_xml, caminho_pdf):
    d = dados_da_nfse(caminho_xml)
    fonte, negrito = _fontes()
    c = canvas.Canvas(str(caminho_pdf), pagesize=A4)
    c.setTitle(f"DANFSe {d['chave']}")
    margem = 8.5
    largura = A4[0] - 2 * margem
    f = _Folha(c, fonte, negrito, margem, largura)
    f.y = A4[1] - margem
    c.setLineWidth(1); c.rect(margem, margem, largura, A4[1] - 2 * margem)

    # Cabeçalho (cinza)
    h = 1.16 * CM + 4
    c.setFillColor(CINZA); c.setLineWidth(0.5); c.rect(margem, f.y - h, largura, h, fill=1, stroke=1)
    c.drawImage(LOGO, margem + 0.19 * CM, f.y - h + (h - 0.85 * CM) / 2, width=4.0 * CM, height=0.85 * CM, mask="auto")
    meio = margem + largura / 2
    c.setFillColor(black); c.setFont(negrito, 9); c.drawCentredString(meio, f.y - 13, "DANFSe v2.0")
    c.drawCentredString(meio, f.y - 23, "Documento Auxiliar da NFS-e")
    if d["amb"] == "2":
        c.setFillColor(VERMELHO); c.drawCentredString(meio, f.y - 33, "NFS-e SEM VALIDADE JURÍDICA")
    c.setFillColor(black); xd = margem + largura - 5.09 * CM
    c.setFont(fonte, 8); c.drawString(xd, f.y - 12, f"Município: {d['municipio_emissor']}")
    c.setFont(fonte, 6); c.drawString(xd, f.y - 21, f"Ambiente Gerador: {d['amb_gerador']}")
    c.drawString(xd, f.y - 28, f"Tipo de Ambiente: {d['tp_ambiente']}")
    f.y -= h

    # Identificação (3 colunas à esquerda) + QR Code à direita
    topo = f.y
    larg_id = 15.3 * CM
    f.linha([(0, 3, "CHAVE DE ACESSO DA NFS-e", d["chave"], False)], colunas=3, largura=larg_id, h_fixa=22)
    f.linha([(0, 1, "NÚMERO DA NFS-e", d["n_nfse"], False), (1, 1, "COMPETÊNCIA DA NFS-e", d["competencia"], False),
             (2, 1, "DATA E HORA DA EMISSÃO DA NFS-e", d["emissao"], False)], colunas=3, largura=larg_id, h_fixa=20)
    f.linha([(0, 1, "NÚMERO DA DPS", d["n_dps"], False), (1, 1, "SÉRIE DA DPS", d["serie"], False),
             (2, 1, "DATA E HORA DA EMISSÃO DA DPS", d["emissao_dps"], False)], colunas=3, largura=larg_id, h_fixa=20)
    f.linha([(0, 1, "EMITENTE DA NFS-e", d["emitente"], True), (1, 1, "SITUAÇÃO DA NFS-e", d["situacao"], False),
             (2, 1, "FINALIDADE", d["finalidade"], False)], colunas=3, largura=larg_id, h_fixa=20)
    c.setFillColor(black)
    qr = qrcode.make(URL_CONSULTA + d["chave"])
    c.drawImage(ImageReader(qr.get_image()), margem + largura - 1.52 * CM - 14, topo - 1.52 * CM - 5, 1.52 * CM, 1.52 * CM)
    c.setFont(fonte, 6)
    texto = "A autenticidade desta NFS-e pode ser verificada pela leitura deste código QR ou pela consulta da chave de acesso no portal nacional da NFS-e"
    for k, linha in enumerate(simpleSplit(texto, fonte, 6, largura - larg_id - 8)[:4]):
        c.drawString(margem + larg_id + 4, topo - 1.52 * CM - 15 - 7 * k, linha)
    f.traco()

    p = d["prest"]
    f.linha([(0, 1, "PRESTADOR / FORNECEDOR", "", True), (1, 1, "CNPJ / CPF / NIF", p["doc"], False),
             (2, 1, "Indicador Municipal (Inscrição)", p["im"], False), (3, 1, "Telefone", p["fone"], False)])
    f.linha([(0, 2, "Nome / Nome Empresarial", p["nome"], False), (2, 1, "Município / Sigla UF", p["mun"], False),
             (3, 1, "Código IBGE / CEP", p["ibge_cep"], False)])
    f.linha([(0, 2, "Endereço", p["end"], False), (2, 1, "E-mail", p["email"], False)])
    f.linha([(0, 2, "Simples Nacional na Data de Competência", d["prest_simples"], False),
             (2, 2, "Regime de Apuração Tributária pelo SN", d["prest_regime"], False)])
    f.traco()
    if d["tomador"]:
        t = d["toma"]
        f.linha([(0, 1, "TOMADOR / ADQUIRENTE", "", True), (1, 1, "CNPJ / CPF / NIF", t["doc"], False),
                 (2, 1, "Indicador Municipal (Inscrição)", t["im"], False), (3, 1, "Telefone", t["fone"], False)])
        f.linha([(0, 2, "Nome / Nome Empresarial", t["nome"], False), (2, 1, "Município / Sigla UF", t["mun"], False),
                 (3, 1, "Código IBGE / CEP", t["ibge_cep"], False)])
        f.linha([(0, 2, "Endereço", t["end"], False), (2, 1, "E-mail", t["email"], False)])
        f.traco()
    else:
        f.aviso("TOMADOR/ADQUIRENTE DA OPERAÇÃO NÃO IDENTIFICADO NA NFS-e")
    f.aviso(d["destinatario"])
    f.aviso(d["intermediario"])

    f.linha([(0, 1, "SERVIÇO PRESTADO", "", True), (1, 1, "Código de Tributação Nacional/Municipal", d["c_trib"], False),
             (2, 1, "Código da NBS", d["nbs"], False), (3, 1, "Local da Prestação / Sigla UF / País", d["local_prest"], False)])
    f.linha([(0, 4, "", d["x_trib_nac"], False)], h_min=10)
    f.linha([(0, 4, "Descrição do Serviço", d["descricao"], False)], h_min=30)
    f.traco()
    f.linha([(0, 1, "TRIBUTAÇÃO MUNICIPAL (ISSQN)", "", True), (1, 1, "Tipo de Tributação do ISSQN", d["trib_issqn"], False),
             (2, 2, "Município / Sigla UF / País de Incidência do ISSQN", d["local_incid"], False)])
    f.linha([(0, 1, "BC ISSQN", d["bc_issqn"], False), (1, 1, "Alíquota Aplicada", d["aliq_issqn"], False),
             (2, 1, "Retenção do ISSQN", d["ret_issqn"], False), (3, 1, "ISSQN Apurado", d["v_issqn"], False)])
    f.traco()
    f.linha([(0, 1, "TRIBUTAÇÃO FEDERAL (EXCETO CBS)", "", True), (1, 1, "IRRF", d["irrf"], False),
             (2, 1, "Contribuição Previdenciária - Retida", d["cp"], False), (3, 1, "Contribuições Sociais - Retidas", d["csll"], False)])
    f.linha([(0, 1, "PIS - Débito Apuração Própria", d["pis"], False), (1, 1, "COFINS - Débito Apuração Própria", d["cofins"], False),
             (2, 2, "Descrição Contrib. Sociais - Retidas", d["ret_pis"], False)])
    f.traco()
    f.linha([(0, 1, "TRIBUTAÇÃO IBS/CBS", "", True), (1, 1, "CST / cClassTrib", d["cst_class"], False),
             (2, 2, "Indicador de Operação / Código IBGE Incidência / Município Incidência / Sigla UF", d["ind_op"], False)])
    f.linha([(0, 1, "Exclusões e Reduções da Base de Cálculo", d["ibs_excl"], False), (1, 1, "Base de Cálculo Após Exclusões e Reduções", d["ibs_bc"], False),
             (2, 1, "Red. Alíquota IBS / Red. Alíquota CBS", d["ibs_red"], False), (3, 1, "Alíquota - IBS UF / IBS Mun", d["ibs_aliq"], False)])
    f.linha([(0, 1, "Alíq. Efetiva Municipal - IBS", d["ibs_mun_ef"], False), (1, 1, "Valor Apurado Municipal - IBS", d["ibs_mun_v"], False),
             (2, 1, "Alíq. Efetiva Estadual - IBS", d["ibs_uf_ef"], False), (3, 1, "Valor Apurado Estadual - IBS", d["ibs_uf_v"], False)])
    f.linha([(0, 1, "Valor Total Apurado - IBS", d["v_ibs"], False), (1, 1, "Alíquota - CBS", d["cbs"], False),
             (2, 1, "Alíquota Efetiva - CBS", d["cbs_ef"], False), (3, 1, "Valor Total Apurado - CBS", d["v_cbs"], False)])
    f.traco()
    f.linha([(0, 1, "VALOR TOTAL DA NFS-e", "", True), (1, 1, "VALOR DA OPERAÇÃO / SERVIÇO", d["v_serv"], False),
             (2, 1, "Desconto Incondicionado", d["desc_incond"], False), (3, 1, "Desconto Condicionado", d["desc_cond"], False)])
    f.linha([(0, 1, "Total das Retenções (ISSQN / Federais)", d["retencoes"], False), (1, 1, "VALOR LÍQUIDO DA NFS-e", d["v_liq"], False),
             (2, 1, "Total do IBS/CBS", d["total_ibscbs"], False), (3, 1, "VALOR LÍQUIDO DA NFS-e + IBS/CBS", d["v_liq_ibscbs"], True)])
    f.traco()

    # Canhoto (rodapé) e informações complementares ocupando o espaço que sobra
    h_canhoto = 24
    base_canhoto = margem + 3
    f.linha([(0, 4, "INFORMAÇÕES COMPLEMENTARES", "", True)], h_fixa=12)
    f.linha([(0, 4, "", d["info"], False)], h_fixa=f.y - (base_canhoto + h_canhoto) - 0)
    f.y = base_canhoto + h_canhoto
    f.traco()
    f.linha([(0, 1, "DATA CIENTIFICAÇÃO:", "", False), (1, 1, "IDENTIFICAÇÃO E ASSINATURA", "", False),
             (2, 2, "N° NFS-e / CHAVE NFS-e", f"{d['n_nfse']} / {d['chave']}", False)], h_fixa=h_canhoto)
    for k in (1, 2):
        x = margem + largura * k / 4
        c.line(x, base_canhoto, x, base_canhoto + h_canhoto)
    c.showPage()
    c.save()
    return d
