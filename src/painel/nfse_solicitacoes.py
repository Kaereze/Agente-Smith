"""Solicitações de nota por e-mail do Cecomtur (que não são o formulário): o Painel lê o texto e separa o que está ESCRITO (ADR-25).

Regras fixas, sem inteligência artificial e sem conta: só acha no texto o que a pessoa escreveu (CPF/CNPJ, nome, estada, período,
valor). O que não achar vira "falta". Quem confere e emite é o João. Texto livre, conversa e encaminhamento ficam como "sem dados":
o e-mail precisa ser aberto à mão.

O texto de cada e-mail vem do PC dono (leitura sob pedido, `estado.texto_email`); fica guardado só na memória, por 1 hora.
"""
import datetime
import re
import time

from painel.nfse_pendentes import _do_email, _quando, configuracao

LIMITE_EMAILS = 60
LIMITE_TEXTO = 6000
VALIDADE_SEGUNDOS = 3600
CLASSES_DE_PEDIDO = {"pedido_nf", "dados_tomador"}

_CPF = re.compile(r"(?<!\d)\d{3}\.?\d{3}\.?\d{3}-?\d{2}(?!\d)")
_CNPJ = re.compile(r"(?<!\d)\d{2}\.?\d{3}\.?\d{3}/?\d{4}-?\d{2}(?!\d)")
_CNPJ_COM_LETRAS = re.compile(r"(?i)cnpj[ \t]*[:\-]?[ \t]*((?:[0-9A-Z]{2}\.?[0-9A-Z]{3}\.?[0-9A-Z]{3}/?[0-9A-Z]{4}-?\d{2}))")
_BLOCO_NF = re.compile(r"(?is)(?<![\w/])NF\s*(\d{1,2})\b(?!\s*[-–]\s*[A-ZÀ-Ú])(.*?)(?=(?<![\w/])NF\s*\d{1,2}\b|\Z)")
_VALOR = re.compile(r"(?i)valor[^\d\n]{0,12}(\d{1,3}(?:\.\d{3})*,\d{2}|\d+(?:[.,]\d{1,2})?)")
_NOME = re.compile(r"(?im)^[ \t>]*nome(?: completo)?[ \t]*[:\-]?[ \t]+(?!do titular)([^\n]{3,80})$")
_TITULAR = re.compile(r"(?i)nome do titular[ \t]*:[ \t]*([^\n]{3,80})")
_ESTADA = re.compile(r"(?i)\bestada[ \t]*(?:n[ºo°.]*)?[ \t]*[:\-]?[ \t]*(\d{4,8})\b")
_RAZAO = re.compile(r"(?i)raz[aã]o social[ \t]*:[ \t]*([^\n]{3,100})")
_TOTAL = re.compile(r"(?i)valor total[^\d\n]{0,10}(\d{1,3}(?:\.\d{3})*,\d{2})")
_HOSPEDE = re.compile(r"(?im)^[ \t>]*(?:h[óo]spede|titular|cliente)[ \t]*[:\-][ \t]*(?!do titular)([^\n]{3,80})$")
_DOC_ROTULADO = re.compile(r"(?i)\b(?:cpf|cnpj)\b[^\d\n]{0,12}\d")
_CHECK = re.compile(r"(?i)(?:check[- ]?in|entrada|chegada)[^\d\n]{0,12}(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?[\s\S]{0,60}?(?:check[- ]?out|sa[ií]da|partida)[^\d\n]{0,12}(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?")
_PERIODO_DIAS = re.compile(r"(?i)per[ií]odo[ \t]*:[ \t]*(\d{1,2})[ \t]*(?:a|à|-|até)[ \t]*(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?")
_PERIODO_DATAS = re.compile(r"(?i)(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?[ \t]*(?:a|à|até|-)[ \t]*(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?")


def _cpf_confere(d):
    if len(d) != 11 or not d.isdigit() or d == d[0] * 11:
        return False
    for n in (9, 10):
        soma = sum(int(d[i]) * (n + 1 - i) for i in range(n))
        if int(d[n]) != (soma * 10 % 11) % 10:
            return False
    return True


def _cnpj_confere(d):
    """Vale também para o CNPJ novo, com letras (cada caractere vale o código ASCII menos 48)."""
    d = d.upper()
    if len(d) != 14 or not re.fullmatch(r"[0-9A-Z]{12}\d{2}", d) or d == d[0] * 14:
        return False
    v = [ord(c) - 48 for c in d]
    for n, pesos in ((12, [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]), (13, [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2])):
        r = sum(a * b for a, b in zip(v[:n], pesos)) % 11
        if v[n] != (0 if r < 2 else 11 - r):
            return False
    return True


def documento_confere(d):
    return _cpf_confere(d) if len(d) == 11 else _cnpj_confere(d) if len(d) == 14 else False


def _doc(texto):
    """O primeiro CPF/CNPJ cujos dígitos conferem; se nenhum confere, o primeiro que apareceu (e a lista avisa)."""
    achados = [re.sub(r"\D", "", m.group(0)) for m in list(_CNPJ.finditer(texto)) + list(_CPF.finditer(texto))]
    rotulado = _CNPJ_COM_LETRAS.search(texto)
    if rotulado:
        achados.insert(0, re.sub(r"[^0-9A-Za-z]", "", rotulado.group(1)).upper())
    return next((d for d in achados if documento_confere(d)), achados[0] if achados else "")


def _docs_distintos(texto):
    """Todos os CPF/CNPJ que conferem e aparecem no texto, sem repetir (para avisar quando há mais de um)."""
    vistos = []
    for m in list(_CNPJ.finditer(texto)) + list(_CPF.finditer(texto)):
        d = re.sub(r"\D", "", m.group(0))
        if documento_confere(d) and d not in vistos:
            vistos.append(d)
    return vistos


def _confianca_doc(doc, texto):
    if not doc:
        return ""
    if not documento_confere(doc):
        return "baixa"
    return "alta" if _DOC_ROTULADO.search(texto) else "media"


def _limpa(nome):
    return re.sub(r"\s+", " ", str(nome or "")).strip(" .,;-\t")


def _data(dia, mes, ano, ano_padrao):
    ano = str(ano or ano_padrao or "")
    if len(ano) == 2:
        ano = "20" + ano
    if not ano:
        return ""
    return f"{int(dia):02d}/{int(mes):02d}/{ano}"


def _periodo(texto, ano_padrao):
    m = _CHECK.search(texto)
    if m:
        d1, m1, a1, d2, m2, a2 = m.groups()
        return _data(d1, m1, a1 or a2, ano_padrao), _data(d2, m2, a2 or a1, ano_padrao)
    m = _PERIODO_DIAS.search(texto)
    if m:
        d1, d2, mes, ano = m.groups()
        return _data(d1, mes, ano, ano_padrao), _data(d2, mes, ano, ano_padrao)
    m = _PERIODO_DATAS.search(texto)
    if m:
        d1, m1, a1, d2, m2, a2 = m.groups()
        return _data(d1, m1, a1 or a2, ano_padrao), _data(d2, m2, a2 or a1, ano_padrao)
    return "", ""


_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_EMAIL_PEDIDO = re.compile(r"e-?mail[^\n:@]{0,60}:\s*<?(" + _EMAIL.pattern + ")", re.I)


def email_informado(texto, remetente=""):
    """O e-mail para onde pediram a nota, ESCRITO no pedido. Nunca o de quem mandou a mensagem por conta própria, nem o nosso.
    Com o rótulo "e-mail:" vale o que está escrito; sem rótulo, só se houver um único endereço de fora. "" se não der para saber."""
    nosso = lambda e: "redeandrade" in e.lower() or e.lower().startswith("notafiscal@")
    rotulados = [e.rstrip(".") for e in _EMAIL_PEDIDO.findall(texto) if not nosso(e)]
    if rotulados:
        return rotulados[0].lower()
    soltos = {e.rstrip(".").lower() for e in _EMAIL.findall(texto) if not nosso(e)} - {str(remetente).lower()}
    return soltos.pop() if len(soltos) == 1 else ""


def extrair(assunto, texto, ano="", remetente=""):
    """-> {pessoas: [{nome, doc, valor}], titular, estada, checkin, checkout, valor_total, razao_social, tem: bool, completo: bool, falta: [..]}.
    Nada é calculado nem adivinhado: o que não está escrito fica vazio."""
    texto = str(texto or "")[:LIMITE_TEXTO]
    pessoas = []
    for numero, bloco in ((m.group(1), m.group(2)) for m in _BLOCO_NF.finditer(texto)):
        doc, nome, valor = _doc(bloco), _NOME.search(bloco), _VALOR.search(bloco)
        if doc or nome:
            pessoas.append({"parte": int(numero), "nome": _limpa(nome.group(1)) if nome else "", "doc": doc, "valor": valor.group(1) if valor else ""})
    titular = _TITULAR.search(texto)
    razao = _RAZAO.search(texto)
    estada = _ESTADA.search(texto)
    total = _TOTAL.search(texto)
    checkin, checkout = _periodo(texto, ano)
    if len(pessoas) < 2:
        # um tomador só: a razão social (empresa) ou "Nome:"; o titular da reserva pode ser outra pessoa e não é trocado
        nome = _NOME.search(texto)
        pessoas = [{"parte": 1, "nome": _limpa(razao.group(1)) if razao else _limpa(nome.group(1)) if nome else (pessoas[0]["nome"] if pessoas else ""),
                    "doc": _doc(texto) or (pessoas[0]["doc"] if pessoas else ""), "valor": pessoas[0]["valor"] if pessoas else ""}]
        if not pessoas[0]["nome"] and not pessoas[0]["doc"]:
            pessoas = []
    falta = []
    if not pessoas:
        falta = ["nome", "documento"]
    else:
        if any(not p["nome"] for p in pessoas):
            falta.append("nome")
        if any(not p["doc"] for p in pessoas):
            falta.append("documento")
    if any(p["doc"] and not documento_confere(p["doc"]) for p in pessoas):
        falta.append("documento válido")   # os dígitos não conferem: pode ter erro de digitação
    if not estada:
        falta.append("estada")
    if not checkin:
        falta.append("datas")
    for p in pessoas:   # quão firme é cada campo: "alta" = estava com o rótulo e confere; "media" = solto no texto; "baixa" = não confere
        p["confianca"] = {"nome": "alta" if p["nome"] else "", "doc": _confianca_doc(p["doc"], texto)}
    avisos = []
    if len(pessoas) == 1 and len(_docs_distintos(texto)) > 1:
        avisos.append("Há mais de um CPF/CNPJ no e-mail: o Painel usou o primeiro que confere. Veja qual é o do tomador.")
    if titular is None and (hosp := _HOSPEDE.search(texto)):
        titular = hosp
    datas_firmes = bool(_CHECK.search(texto) or _PERIODO_DIAS.search(texto))
    return {"pessoas": pessoas, "titular": _limpa(titular.group(1)) if titular else "", "estada": estada.group(1) if estada else "",
            "checkin": checkin, "checkout": checkout, "valor_total": total.group(1) if total else "",
            "razao_social": _limpa(razao.group(1)) if razao else "", "tem": bool(pessoas), "email": email_informado(texto, remetente),
            "confianca_datas": ("alta" if datas_firmes else "media") if checkin else "", "avisos": avisos,
            "completo": bool(pessoas) and not {"nome", "documento", "documento válido"} & set(falta), "falta": falta}


_cache = {}   # id do e-mail -> (quando, dados): só na memória


def candidatos(emails, cfg, caixa=""):
    hotel, dias = configuracao(cfg)
    corte = datetime.datetime.now() - datetime.timedelta(days=dias)   # só os dos últimos dias (os mesmos 30 dos pendentes): menos e-mails para abrir
    achados = []
    for e in emails:
        if e.get("pasta") != "entrada" or not _do_email(e, hotel, caixa):
            continue
        quando = _quando(e)
        if quando and quando < corte:
            continue
        classes = set(e.get("classes") or [])
        if "formulario" in classes or not (classes & CLASSES_DE_PEDIDO):
            continue
        achados.append(e)
    achados.sort(key=lambda e: str(e.get("quando", "")), reverse=True)
    return achados[:LIMITE_EMAILS]


def ler(emails, cfg, texto_do_email, agora=None, caixa=""):
    """texto_do_email(id, pc) -> {"texto": ...}. -> {"solicitacoes": [...], "falhas": n, "candidatos": n}."""
    agora = agora if agora is not None else time.time()
    lista, falhas = [], 0
    achados = candidatos(emails, cfg, caixa)
    for e in achados:
        guardado = _cache.get(e.get("id"))
        if guardado and agora - guardado[0] < VALIDADE_SEGUNDOS:
            dados = guardado[1]
        else:
            try:
                resposta = texto_do_email(e.get("id", ""), e.get("pc", "")) or {}
            except Exception:   # PC dono desligado ou sem rede: some desta leitura e tenta de novo na próxima
                falhas += 1
                continue
            quando = _quando(e)
            dados = extrair(e.get("assunto", ""), resposta.get("texto", ""), str(quando.year) if quando else "", e.get("de", ""))
            _cache[e.get("id")] = (agora, dados)
        lista.append({"chave": f"email:{e.get('id', '')}", "recebido": e.get("quando", ""), "assunto": e.get("assunto", ""),
                      "de": e.get("de", ""), "remetente": e.get("nome", ""), "lido": bool(e.get("lido")), "pc": e.get("pc", ""), **dados,
                      "na_caixa": {"pc": e.get("pc", ""), "recebido": e.get("quando", ""), "lido": bool(e.get("lido")),
                                   "emails": [{"id": e.get("id", ""), "caixa": e.get("caixa", ""), "de": e.get("de", ""), "nome": e.get("nome", ""),
                                               "hotel": e.get("hotel", ""), "assunto": e.get("assunto", "")}]}})
    lista.sort(key=lambda s: (not s["completo"], not s["tem"]))   # completos primeiro, depois os parciais, depois os sem dados
    return {"solicitacoes": lista, "falhas": falhas, "candidatos": len(achados)}


def juntar_hoteis(resposta, emails, cfg, texto_do_email, outros):
    """Soma as solicitações dos outros hotéis, cada uma marcada com o hotel dela. outros = nfse_pendentes.outros_hoteis(...)."""
    for id_, caixa, nome, _busca in outros:
        r = ler(emails, cfg, texto_do_email, caixa=caixa)
        resposta["solicitacoes"] += [{**s, "hotel_id": id_, "hotel_nome": nome} for s in r["solicitacoes"]]
        resposta["falhas"] += r["falhas"]
        resposta["candidatos"] += r["candidatos"]
    resposta["solicitacoes"].sort(key=lambda s: (not s["completo"], not s["tem"]))
    return resposta
