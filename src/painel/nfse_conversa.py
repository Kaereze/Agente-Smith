"""Aba Enviar das Notas fiscais: em qual conversa do hóspede a nota vai como RESPOSTA (pedido do João, 14/12/2026).

A nota não pode sair como e-mail novo: depois a equipe pesquisa o hóspede para ver as tratativas e ela precisa estar junto.
Pistas, da mais forte para a mais fraca: e-mail informado no pedido · CPF/CNPJ escrito na mensagem · nº da reserva com o
primeiro nome · nome parecido (só sugere na lista, nunca escolhe sozinho). A mensagem da própria pessoa vem antes do
formulário. Aqui só se escolhe e ordena o que a pesquisa achou; o Para continua sendo o e-mail informado no pedido e quem
confere e envia é o João."""
import re
import unicodedata

_PREFIXOS = re.compile(r"^\s*((re|res|enc|fw|fwd)\s*:\s*)+", re.I)
_PARTICULAS = {"da", "de", "di", "do", "das", "dos", "e", "junior", "filho", "neto"}
CAMPOS = ("id", "entry", "pasta", "caixa", "hotel", "de", "nome", "para", "assunto", "quando", "previa", "pc")


def assunto_base(assunto):
    """O assunto sem RE:/RES:/ENC:, o mesmo para todos os e-mails de uma conversa."""
    return " ".join(_PREFIXOS.sub("", str(assunto or "")).split()).casefold()


def _palavras(texto):
    sem_acento = "".join(c for c in unicodedata.normalize("NFKD", str(texto or "").lower()) if not unicodedata.combining(c))
    return re.findall(r"[a-z]+", sem_acento)


def partes_do_nome(titular):
    """'Maria da Silva Souza' -> ('maria', ['silva', 'souza'])."""
    palavras = [p for p in _palavras(titular) if p not in _PARTICULAS and len(p) > 1]
    return (palavras[0], palavras[1:]) if palavras else ("", [])


def nome_bate(e, titular):
    """Primeiro nome E um sobrenome em quem mandou (nome ou endereço: 'mariasouza@…' também vale)."""
    primeiro, sobrenomes = partes_do_nome(titular)
    quem = "".join(_palavras(f"{e.get('nome', '')} {str(e.get('de', '')).split('@')[0]}"))
    return bool(primeiro) and primeiro in quem and any(s in quem.replace(primeiro, "", 1) for s in sobrenomes)


def documento_escrito(documento):
    """As duas formas em que o CPF/CNPJ costuma ser escrito: com pontuação e só os números."""
    d = re.sub(r"\D", "", str(documento or ""))
    if len(d) == 11:
        return [f"{d[:3]}.{d[3:6]}.{d[6:9]}-{d[9:]}", d]
    if len(d) == 14:
        return [f"{d[:2]}.{d[2:5]}.{d[5:8]}/{d[8:12]}-{d[12:]}", d]
    return []


def termos(para="", documento="", estada="", titular=""):
    """O que pesquisar no Outlook para uma nota: [(pista, termo)]."""
    primeiro, sobrenomes = partes_do_nome(titular)
    saida = [("email", str(para or "").strip().lower())] + [("documento", t) for t in documento_escrito(documento)]
    saida.append(("reserva", re.sub(r"[^\w-]", "", str(estada or ""))))
    saida.append(("nome", primeiro))
    if sobrenomes:
        saida.append(("nome", f"{primeiro} {sobrenomes[-1]}"))
    return [(pista, t) for pista, t in saida if len(t) >= 3]


def _da_cecomtur(e):
    return "cecomtur" in f"{e.get('caixa', '')} {e.get('hotel', '')}".lower()


def _enderecos_de(e):
    return re.split(r"[;,\s]+", str(e.get("para", "")).lower()) if e.get("pasta") == "enviado" else [str(e.get("de", "")).strip().lower()]


def escolher(achados, guardado=None, para="", titular="", caixa=""):
    """achados: [(pista, e-mail)] da pesquisa; guardado: o e-mail do pedido, se ainda está na lista. Só a caixa do hotel da nota
    (sem `caixa`, as da Cecomtur).
    -> {"lista": [...], "sugerido": id ou ""}"""
    para, caixa = str(para or "").strip().lower(), str(caixa or "").strip().lower()
    do_hotel = (lambda e: str(e.get("caixa", "")).strip().lower() == caixa) if caixa else _da_cecomtur
    vistos, pistas = {}, {}
    if guardado:
        vistos[guardado["id"]] = guardado
    for pista, e in achados or []:
        if e and e.get("id"):
            vistos.setdefault(e["id"], e)
            pistas.setdefault(e["id"], set()).add(pista)
    primeiro = partes_do_nome(titular)[0]
    lista = sorted((e for e in vistos.values() if e.get("pasta") != "excluido" and do_hotel(e)),
                   key=lambda e: str(e.get("quando", "")), reverse=True)

    def motivo(e):
        achou = pistas.get(e["id"], set())
        if para and para in _enderecos_de(e):
            return "e-mail informado"
        if "documento" in achou:
            return "CPF/CNPJ na mensagem"
        if "reserva" in achou and primeiro and primeiro in "".join(_palavras(f"{e.get('nome', '')} {e.get('de', '')} {e.get('assunto', '')}")):
            return "nº da reserva"
        if e.get("pasta") != "enviado" and nome_bate(e, titular):
            return "nome parecido"
        return ""

    motivos = {e["id"]: motivo(e) for e in lista}
    fortes = [e for e in lista if motivos[e["id"]] not in ("", "nome parecido")]
    # a mensagem da própria pessoa: chegou na caixa, com uma pista forte, e quem mandou tem o nome dela
    dela = [e for e in fortes if e.get("pasta") != "enviado" and nome_bate(e, titular)]
    remetentes = {_enderecos_de(e)[0] for e in dela}
    if len(remetentes) > 1:   # duas pessoas diferentes com o mesmo nome: só a do e-mail informado; senão, quem escolhe é ele
        dela = [e for e in dela if _enderecos_de(e)[0] == para]
    pedido = vistos.get(guardado["id"]) if guardado and guardado["id"] in motivos else None
    diretos = [e for e in fortes if motivos[e["id"]] == "e-mail informado"]
    escolhido = None
    if dela:
        escolhido = dela[0]
    elif len(remetentes) > 1:
        escolhido = None
    elif diretos:
        escolhido = next((e for e in diretos if pedido and assunto_base(e.get("assunto")) == assunto_base(pedido.get("assunto"))), diretos[0])
    elif len({tuple(_enderecos_de(e)) for e in fortes}) == 1:
        escolhido = fortes[0]
    elif pedido:   # só o formulário do pedido: responde dentro dele
        escolhido = pedido
    if escolhido:   # o e-mail mais novo da mesma conversa (mesmo assunto e mesma pessoa) já leva os anteriores embaixo
        quem = set(_enderecos_de(escolhido))
        escolhido = next((e for e in lista if assunto_base(e.get("assunto")) == assunto_base(escolhido.get("assunto"))
                          and quem & set(_enderecos_de(e))), escolhido)
    ordem = sorted(lista, key=lambda e: not motivos[e["id"]])   # estável: com pista primeiro, do mais novo ao mais velho
    saida = [{**{k: e.get(k, "") for k in CAMPOS}, "motivo": motivos[e["id"]]} for e in ordem[:30]]
    return {"lista": saida, "sugerido": escolhido["id"] if escolhido else ""}
