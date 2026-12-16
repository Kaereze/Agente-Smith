"""Pedidos de nota do formulário do Cecomtur que ainda não têm NF: a lista "Pendentes" da aba Notas fiscais (ADR-22).

A lista é a Caixa de Entrada do Cecomtur: cada e-mail "Solicitação NF - Cecomtur" que está lá (no PC do João, visto também no
Servidor RA) é um pendente. Quando o João tira o e-mail da caixa, o pedido sai da lista. Os DADOS vêm da planilha do formulário
(colunas já separadas: nome, documento, CEP, datas), ligada ao e-mail pelo endereço do hóspede ("Enviado por", que está no começo
do e-mail) e pela hora. Assim não se lê e-mail nenhum a mais no Outlook: só a lista de e-mails que o Painel já tem.

O que sai daqui é só ajuda para preencher a tela de emissão. Quem confere e quem emite é o João; o valor da nota NUNCA sai
daqui (o formulário só traz um "valor informado" opcional, mostrado como dica; o total vem do print ou digitado por ele).
"""
import datetime
import re
import unicodedata

from painel import app_dados as dados

DIAS_PADRAO = 30
HOTEL_PADRAO = "cecomtur"

# nome da coluna do formulário (sem acento, minúsculo) -> campo da lista; vale a primeira que tiver valor
_COLUNAS = {
    "nome": ("nome tomador", "nome do titular da reserva"),
    "titular": ("nome do titular da reserva",),
    "doc_titular": ("cpf do titular da reserva",),
    "doc": ("documento tomador", "cpf do titular da reserva"),
    "cep": ("cep",),
    "telefone": ("telefone para contato",),
    "checkin": ("check-in da hospedagem",),
    "checkout": ("check-out da hospedagem",),
    "informacoes": ("informacoes necessarias na nota fiscal",),
    "valor_informado": ("valor da nota fiscal",),
    "descricao": ("descricao especifica",),
    "acompanhantes": ("hospedes acompanhantes",),
}


def _sem_acento(texto):
    base = unicodedata.normalize("NFKD", str(texto or ""))
    return "".join(c for c in base if not unicodedata.combining(c)).lower().strip()


def _so_digitos(texto):
    return re.sub(r"\D", "", str(texto or ""))


def itens_pedidos(texto):
    """"Valor Diárias Hospedagem, Valor Consumo" (a pergunta do formulário) -> {"diarias": True, "consumo": True, "estacionamento": False}.
    None quando o hóspede não respondeu: a tela segue com o que ela já faz."""
    t = _sem_acento(texto)
    if not t:
        return None
    return {"diarias": "diaria" in t, "consumo": "consumo" in t, "estacionamento": "estacionamento" in t}


_FALA_DE_ESTACIONAMENTO = re.compile(r"estacion|garagem|vaga")
_PEDE_SEPARADO = re.compile(r"separad|separar|separa |a parte|outra nota|duas notas|2 notas|nota propria|notas diferentes|notas distintas")


_PEDE_DIVIDIR = re.compile(r"dividir|dividid|divisao|divide |em duas notas|em 2 notas|2 notas|duas notas|notas separadas|nota separada|separar a nota|outro cpf|outro cnpj|segundo cpf")


def pede_divisao(*textos):
    """O hóspede escreveu (descrição, informações ou acompanhantes) que quer a nota dividida/separada. Só uma dica para o operador:
    a decisão de dividir e como dividir é dele."""
    return bool(_PEDE_DIVIDIR.search(_sem_acento(" ".join(str(t or "") for t in textos))))


def pede_estacionamento_separado(descricao, itens):
    """O hóspede escreveu, na descrição, que o estacionamento vai em nota separada da diária ("duas notas", "separadas"...).
    Só vale quando ele marcou estacionamento. A tela já abre o pedido em 2 notas; o João pode juntar de novo."""
    t = _sem_acento(descricao)
    return bool(itens and itens.get("estacionamento") and _FALA_DE_ESTACIONAMENTO.search(t) and _PEDE_SEPARADO.search(t))


def valor_escrito(texto):
    """O que o hóspede digitou em "Valor da Nota Fiscal" -> número, ou None se não deu para entender. Não calcula nada:
    só lê ("700", "123.45", "1.234" = mil duzentos e trinta e quatro, "1234,50")."""
    t = re.sub(r"[^\d.,]", "", str(texto or "")).strip(".,")
    if not t:
        return None
    if "," in t:
        t = t.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(\.\d{3})+", t):
        t = t.replace(".", "")
    try:
        valor = float(t)
    except ValueError:
        return None
    return valor if valor > 0 else None


def configuracao(cfg):
    """(hotel em minúsculas, dias) do config.json -> nfse.pendentes_hotel / nfse.pendentes_dias."""
    nfse = (cfg or {}).get("nfse") or {}
    hotel = _sem_acento(nfse.get("pendentes_hotel") or HOTEL_PADRAO)
    try:
        dias = int(nfse.get("pendentes_dias", DIAS_PADRAO))
    except (TypeError, ValueError):
        dias = DIAS_PADRAO
    return hotel, min(max(dias, 1), 180)


def _campos(pedido):
    por_nome = {}
    for item in pedido.get("campos") or []:
        if len(item) >= 2 and str(item[1]).strip():
            por_nome.setdefault(_sem_acento(item[0]), str(item[1]).strip())
    saida = {}
    for campo, nomes in _COLUNAS.items():
        saida[campo] = next((por_nome[n] for n in nomes if n in por_nome), "")
    return saida


def _do_hotel(pedido, hotel):
    return hotel in _sem_acento(f"{pedido.get('hotel', '')} {pedido.get('aba', '')}")


def emails_informados(fila, cfg, notas):
    """Aba Enviar, notas sem e-mail guardado: acha no formulário o e-mail que o hóspede informou, pelo CPF/CNPJ e, se não, pelo nome.
    notas = [{"chave", "doc", "nome"}] -> {chave: email}. O pedido mais novo vale."""
    hotel, _ = configuracao(cfg)
    por_doc, por_nome = {}, {}
    for pedido in sorted(fila, key=lambda p: (p.get("data", ""), p.get("carimbo", ""))):
        email = str(pedido.get("email") or "").strip()
        if "@" not in email or not _do_hotel(pedido, hotel):
            continue
        c = _campos(pedido)
        if _so_digitos(c["doc"]):
            por_doc[_so_digitos(c["doc"])] = email
        for nome in (c["nome"], c["titular"]):
            if nome:
                por_nome[_sem_acento(nome).strip()] = email
    achados = {}
    for n in notas or []:
        email = por_doc.get(_so_digitos(str(n.get("doc") or ""))) or por_nome.get(_sem_acento(str(n.get("nome") or "")).strip())
        if email:
            achados[str(n.get("chave") or "")] = email
    return achados


def montar(fila, cfg, hoje=None):
    """fila = app_dados.montar_fila(...). -> lista dos pedidos do hotel, sem NF, dos últimos dias, do mais novo ao mais velho."""
    hotel, dias = configuracao(cfg)
    hoje = hoje or datetime.date.today()
    corte = (hoje - datetime.timedelta(days=dias)).isoformat()
    saida = []
    for pedido in fila:
        if not _do_hotel(pedido, hotel):
            continue
        if pedido.get("nfs") or pedido.get("situacao") == dados.CONCLUIDA:
            continue
        if pedido.get("data") and pedido["data"] < corte:
            continue
        c = _campos(pedido)
        doc = _so_digitos(c["doc"])
        saida.append({
            "chave": pedido["chave"], "carimbo": pedido.get("carimbo", ""), "data": pedido.get("data", ""),
            "nome": c["nome"], "titular": c["titular"], "doc_titular": _so_digitos(c["doc_titular"]), "doc": doc,
            "cep": _so_digitos(c["cep"]), "telefone": _so_digitos(c["telefone"]), "email": pedido.get("email", ""),
            "checkin": c["checkin"], "checkout": c["checkout"], "informacoes": c["informacoes"],
            "descricao": c["descricao"], "acompanhantes": c["acompanhantes"], "valor_informado": c["valor_informado"],
            "valor_num": valor_escrito(c["valor_informado"]), "itens": itens_pedidos(c["informacoes"]),
            "separar_estacionamento": pede_estacionamento_separado(c["descricao"], itens_pedidos(c["informacoes"])),
            "pede_divisao": pede_divisao(c["descricao"], c["informacoes"], c["acompanhantes"]),
            "partes": int(pedido.get("partes") or 1),
            "em_tratamento": bool(pedido.get("dono")),
        })
    saida.sort(key=lambda p: (p["data"], p["carimbo"]), reverse=True)
    return saida


# ---------------------------------------------------------------- a partir da Caixa de Entrada
JANELA_LIGACAO_SEGUNDOS = 2 * 3600   # o e-mail do robô chega alguns minutos depois do formulário (rodada de 10 em 10 min)
# Formulário do Rondonópolis e do Bahia (15/12/2026): o e-mail começa com "Operador: <e-mail do próprio hotel>", sem o endereço do
# hóspede. Aí só a hora liga o e-mail ao pedido (chega de 1 a 12 min depois), e só quando UM pedido do hotel cai nesta janela.
JANELA_SO_HORA_SEGUNDOS = 20 * 60
# Hotel que não é o Cecomtur (16/12/2026): o pedido do formulário entra na lista MESMO sem e-mail na caixa dele (a caixa do Boa Viagem
# quase não recebe o e-mail do robô, e o pedido ficava invisível). Vale o pedido da planilha, sem NF, destes últimos dias.
DIAS_SO_PLANILHA = 4
_ENVIADO_POR = re.compile(r"Enviado por:\s*([^\s<>]+@[^\s<>]+)", re.I)


def _email_do_hospede(previa):
    achado = _ENVIADO_POR.search(str(previa or ""))
    return achado.group(1).lower().rstrip(".,;:>") if achado else ""


def _quando(email):
    try:
        return datetime.datetime.fromisoformat(str(email.get("quando", ""))[:19])
    except ValueError:
        return None


def _so_pela_hora(pedidos, recebido):
    """[(diferença em segundos, pedido)] se exatamente UM pedido cai na janela do e-mail; senão [] (na dúvida, não liga)."""
    from notas import hospedes
    if not recebido:
        return []
    perto = []
    for pedido in pedidos:
        inicio = hospedes.inicio_do_pedido(pedido)
        if inicio and abs((recebido - inicio).total_seconds()) <= JANELA_SO_HORA_SEGUNDOS:
            perto.append((abs((recebido - inicio).total_seconds()), pedido))
    return perto if len(perto) == 1 else []


def _do_email(e, hotel, caixa):
    """O e-mail é do hotel? Outro hotel: pela caixa exata dele. Cecomtur (sem `caixa`): pelo nome, como sempre."""
    if caixa:
        return str(e.get("caixa", "")).strip().lower() == caixa
    return hotel in _sem_acento(e.get("hotel", ""))


def outros_hoteis(pedidos, caixas):
    """Os hotéis que a tela pediu além do Cecomtur: [{"id", "caixa"}] + o cadastro {caixa: hotel} -> [(id, caixa, nome, nome de busca)].
    Caixa que não é de hotel do cadastro fica de fora."""
    saida = []
    for h in pedidos if isinstance(pedidos, list) else []:
        if not isinstance(h, dict):
            continue
        id_, caixa = str(h.get("id") or "")[:40], str(h.get("caixa") or "").strip().lower()[:200]
        # O nome para procurar o hotel vem do Cadastro_Hoteis (pela caixa); se a caixa ainda não está lá, vale o nome da ficha de NFS-e,
        # para o hotel não sumir calado (a ligação do e-mail ao pedido é pelo e-mail do hóspede e pela hora, não pelo nome).
        nome = str((caixas or {}).get(caixa) or h.get("nome") or "")
        if id_ and id_ != HOTEL_PADRAO and nome:
            saida.append((id_, caixa, str(h.get("nome") or nome)[:60], nome.split(" / ")[0]))
    return saida


def juntar_hoteis(resposta, emails, fila, cfg, outros):
    """Soma à lista do Cecomtur os pendentes dos outros hotéis, cada um marcado com o hotel dele."""
    # por_hotel: quantos formulários a caixa de cada hotel mostrou e quantos não achei na planilha (a tela diz isso em vez de um total só)
    resposta["por_hotel"] = {HOTEL_PADRAO: {"emails": resposta["emails"], "sem_pedido": resposta["sem_pedido"]}}
    for id_, caixa, nome, busca in outros:
        cfg_dele = {**(cfg or {}), "nfse": {**((cfg or {}).get("nfse") or {}), "pendentes_hotel": busca}}
        r = montar_da_caixa(emails, fila, cfg_dele, caixa=caixa)
        resposta["pendentes"] += [{**p, "hotel_id": id_, "hotel_nome": nome} for p in r["pendentes"]]
        resposta["por_hotel"][id_] = {"emails": r["emails"], "sem_pedido": r["sem_pedido"]}
        for soma in ("sem_pedido", "ja_tem_nf", "emails"):
            resposta[soma] += r[soma]
    resposta["pendentes"].sort(key=lambda p: (p["data"], p["carimbo"]), reverse=True)
    return resposta


def montar_da_caixa(emails, fila, cfg, caixa=""):
    """emails = emails de /api/correio (todos os PCs); fila = app_dados.montar_fila(...).
    -> {"pendentes": [...], "sem_pedido": n, "ja_tem_nf": n, "emails": n}.
    Um pedido com vários e-mails na caixa aparece uma vez. `sem_pedido` = e-mail do formulário que não achei na planilha."""
    from notas import hospedes
    hotel, _dias = configuracao(cfg)
    por_email = {}
    for pedido in fila:
        if not _do_hotel(pedido, hotel):
            continue
        for x in {str(a).lower() for a in [pedido.get("email")] + list(pedido.get("emails") or []) if a}:
            por_email.setdefault(x, []).append(pedido)
    do_hotel = [p for p in fila if _do_hotel(p, hotel)]
    vistos, sem_pedido, ja_tem_nf, lidos = {}, 0, 0, 0
    for e in emails:
        if e.get("pasta") != "entrada" or "formulario" not in (e.get("classes") or []) or not _do_email(e, hotel, caixa):
            continue
        lidos += 1
        recebido, hospede = _quando(e), _email_do_hospede(e.get("previa"))
        candidatos = []
        for pedido in por_email.get(hospede, []):
            inicio = hospedes.inicio_do_pedido(pedido)
            if inicio and recebido:
                diferenca = abs((recebido - inicio).total_seconds())
                if diferenca <= JANELA_LIGACAO_SEGUNDOS:
                    candidatos.append((diferenca, pedido))
        if not candidatos and caixa and not hospede:     # outro hotel, e-mail sem o endereço do hóspede: só pela hora
            candidatos = _so_pela_hora(do_hotel, recebido)
        if not candidatos:
            sem_pedido += 1
            continue
        pedido = min(candidatos, key=lambda t: t[0])[1]
        if pedido.get("nfs") or pedido.get("situacao") == dados.CONCLUIDA:
            ja_tem_nf += 1
            continue
        vistos.setdefault(pedido["chave"], (pedido, []))[1].append(e)
    pendentes = []
    if caixa:   # outro hotel: os pedidos da planilha que ainda não têm NF entram também sem e-mail na caixa
        corte = (datetime.date.today() - datetime.timedelta(days=DIAS_SO_PLANILHA)).isoformat()
        for pedido in do_hotel:
            if pedido["chave"] in vistos or pedido.get("nfs") or pedido.get("situacao") == dados.CONCLUIDA or str(pedido.get("data") or "") < corte:
                continue
            item = montar([pedido], {**cfg, "nfse": {**((cfg or {}).get("nfse") or {}), "pendentes_dias": 180}}, hoje=datetime.date.today())
            if item:
                pendentes.append({**item[0], "na_caixa": {"pc": "", "recebido": "", "lido": False, "emails": [], "so_planilha": True}})
    for pedido, mails in vistos.values():
        e = mails[0]
        item = montar([pedido], {**cfg, "nfse": {**((cfg or {}).get("nfse") or {}), "pendentes_dias": 180}}, hoje=datetime.date.today())
        if item:
            pendentes.append({**item[0], "na_caixa": {"pc": e.get("pc", ""), "recebido": e.get("quando", ""), "lido": all(bool(m.get("lido")) for m in mails),
                                         # os e-mails do pedido que estão na caixa: o Delete da tela exclui todos (vão para Itens Excluídos do Outlook)
                                         "emails": [{"id": m.get("id", ""), "caixa": m.get("caixa", ""), "de": m.get("de", ""), "nome": m.get("nome", ""),
                                                     "hotel": m.get("hotel", ""), "assunto": m.get("assunto", "")} for m in mails]}})
    pendentes.sort(key=lambda p: (p["data"], p["carimbo"]), reverse=True)
    return {"pendentes": pendentes, "sem_pedido": sem_pedido, "ja_tem_nf": ja_tem_nf, "emails": lidos}
