"""Onde as notas ficam guardadas e como a lista delas é escrita e lida. Só arquivos; não fala com o governo."""
import csv
import html
import re
from datetime import datetime
from pathlib import Path

PASTA_SAIDA = Path("saida_nfse_teste")        # no .gitignore; só dados de teste
PASTA_REAL = Path("saida_nfse_real")          # no .gitignore; notas REAIS (ADR-14). Nada aqui é apagado pelo programa.
ARQ_NOTAS = "notas_emitidas.csv"
ARQ_CANCELAMENTO = "{chave}_resposta_cancelamento.json"
COLUNAS = ("emitida_em", "n_dps", "id_dps", "chave_acesso", "tomador", "documento", "valor", "arquivos")
LIMITE_HISTORICO = 500


def pasta_do_perfil(perfil):
    return PASTA_REAL if perfil == "producao" else PASTA_SAIDA


def registrar_nota_real(dados, id_, chave, arquivos):
    """Uma linha por nota REAL (abre no Excel). Só acrescenta; nunca apaga."""
    PASTA_REAL.mkdir(exist_ok=True)
    arq = PASTA_REAL / ARQ_NOTAS
    novo = not arq.exists()
    with open(arq, "a", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        if novo:
            w.writerow(COLUNAS)
        w.writerow([datetime.now().astimezone().isoformat(timespec="seconds"), dados.n_dps, id_, chave or "",
                    dados.tomador_nome, dados.tomador_doc, str(dados.valor).replace(".", ","), " | ".join(str(a) for a in arquivos)])


def _texto_de(arquivo):
    try:
        return arquivo.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _tag(xml, nome):
    m = re.search(rf"<{nome}>([^<]*)</{nome}>", xml)
    return html.unescape(m.group(1).strip()) if m else ""


def historico(pasta=None):
    """As notas reais já enviadas (notas_emitidas.csv), da mais nova para a mais antiga. Só lê; não fala com o governo.

    situacao: "emitida"; "consultar" (enviada e sem resposta: não se sabe se saiu); "cancelada" (o governo registrou o evento
    pedido por este projeto; cancelamento feito no portal não aparece aqui)."""
    pasta = Path(pasta or PASTA_REAL)
    try:
        with open(pasta / ARQ_NOTAS, newline="", encoding="utf-8-sig", errors="replace") as f:
            linhas = list(csv.DictReader(f, delimiter=";"))
    except FileNotFoundError:
        return []
    notas = []
    for li in reversed(linhas[-LIMITE_HISTORICO:]):
        chave = (li.get("chave_acesso") or "").strip()
        chave = chave if re.fullmatch(r"[0-9A-Za-z]{50}", chave) else ""     # só chave válida vira nome de arquivo
        nota = {campo: li.get(coluna) or "" for campo, coluna in (
            ("emitida_em", "emitida_em"), ("n_dps", "n_dps"), ("id_dps", "id_dps"), ("tomador", "tomador"),
            ("documento", "documento"), ("valor", "valor"))}
        nota.update(chave=chave, situacao="emitida" if chave else "consultar", n_nfse="", descricao="", pdf=False)
        if chave:
            xml = _texto_de(pasta / f"NFSe_{chave}.xml")
            nota.update(n_nfse=_tag(xml, "nNFSe"), descricao=_tag(xml, "xDescServ"), pdf=(pasta / f"NFSe_{chave}.pdf").is_file())
            if "eventoXmlGZipB64" in _texto_de(pasta / ARQ_CANCELAMENTO.format(chave=chave)):
                nota["situacao"] = "cancelada"
        notas.append(nota)
    return notas


# ---- Nota em dúvida (enviada e sem resposta do governo) ----------------------------------------------------------------------
# A linha sem chave em notas_emitidas.csv ("SEM RESPOSTA: CONSULTAR") é uma dúvida ABERTA. Enquanto ela existir, o servidor recusa
# emitir de novo a mesma nota (mesmo hotel, mesmo CPF/CNPJ do tomador, mesmo valor): repetir poderia criar nota em duplicidade.
# Quem fecha a dúvida é o João, depois de consultar no portal: o id da DPS vai para duvidas_resolvidas.txt (só se acrescenta).
ARQ_RESOLVIDAS = "duvidas_resolvidas.txt"


def _decimal(texto):
    from decimal import Decimal, InvalidOperation
    t = str(texto or "").strip()
    if "," in t:
        t = t.replace(".", "").replace(",", ".")
    try:
        return Decimal(t)
    except InvalidOperation:
        return None


def _so_digitos(texto):
    return re.sub(r"\D", "", str(texto or ""))


def _resolvidas(pasta):
    try:
        return {li.strip() for li in (Path(pasta) / ARQ_RESOLVIDAS).read_text(encoding="utf-8").splitlines() if li.strip()}
    except OSError:
        return set()


def duvidas_abertas(pasta=None):
    """Notas reais enviadas sem resposta e ainda não resolvidas pelo João: [{id_dps, cnpj, documento, valor, n_dps, emitida_em}].
    Lê só o CSV (sem abrir XML/PDF de cada nota): isto roda antes de cada emissão."""
    pasta = Path(pasta or PASTA_REAL)
    resolvidas = _resolvidas(pasta)
    try:
        with open(pasta / ARQ_NOTAS, newline="", encoding="utf-8-sig", errors="replace") as f:
            linhas = list(csv.DictReader(f, delimiter=";"))
    except FileNotFoundError:
        return []
    abertas = []
    for li in linhas:
        id_ = (li.get("id_dps") or "").strip()
        chave = (li.get("chave_acesso") or "").strip()
        if chave or not id_ or id_ in resolvidas:
            continue
        abertas.append({"id_dps": id_, "cnpj": id_[11:25], "documento": _so_digitos(li.get("documento")),
                        "valor": str(_decimal(li.get("valor")) or ""), "n_dps": li.get("n_dps") or "", "emitida_em": li.get("emitida_em") or ""})
    return abertas


def _mesma_nota(d, cnpj, documento, valor):
    v = _decimal(valor)
    return d["cnpj"] == _so_digitos(cnpj) and d["documento"] == _so_digitos(documento) and v is not None and _decimal(d["valor"]) == v


def duvida_para(cnpj, documento, valor, pasta=None):
    """A dúvida aberta da mesma nota (hotel + documento + valor), ou None."""
    return next((d for d in duvidas_abertas(pasta) if _mesma_nota(d, cnpj, documento, valor)), None)


def resolver_duvidas(cnpj, documento, valor, pasta=None):
    """O João consultou e decidiu: fecha as dúvidas abertas dessa nota. Devolve quantas fechou. Só acrescenta ao arquivo."""
    pasta = Path(pasta or PASTA_REAL)
    achadas = [d for d in duvidas_abertas(pasta) if _mesma_nota(d, cnpj, documento, valor)]
    if achadas:
        pasta.mkdir(exist_ok=True)
        with open(pasta / ARQ_RESOLVIDAS, "a", encoding="utf-8") as f:
            for d in achadas:
                f.write(d["id_dps"] + "\n")
    return len(achadas)


# ---- Consulta automática da dúvida no governo ----------------------------------------------------------------------------------
ESPERA_DUVIDA_MIN = 10     # "o governo não conhece essa DPS" só vale depois disto (a nota pode estar sendo processada ainda)


def minutos_da_duvida(duvida, agora=None):
    """Há quantos minutos a nota foi enviada sem resposta (None se não deu para ler a hora: trata como recente)."""
    try:
        agora = agora or datetime.now().astimezone()
        return (agora - datetime.fromisoformat(duvida["emitida_em"])).total_seconds() / 60
    except (KeyError, ValueError, TypeError):
        return None


def fechar_duvida(id_dps, pasta=None):
    """Fecha a dúvida de UMA DPS (só acrescenta ao arquivo). Quem chama já consultou o governo."""
    pasta = Path(pasta or PASTA_REAL)
    pasta.mkdir(exist_ok=True)
    with open(pasta / ARQ_RESOLVIDAS, "a", encoding="utf-8") as f:
        f.write(str(id_dps) + "\n")


def registrar_chave_da_duvida(duvida, chave, pasta=None):
    """O governo confirmou que a nota saiu: acrescenta a linha COM a chave (o histórico passa a mostrar a nota) e fecha a dúvida."""
    pasta = Path(pasta or PASTA_REAL)
    pasta.mkdir(exist_ok=True)
    arq = pasta / ARQ_NOTAS
    with open(arq, "a", newline="", encoding="utf-8-sig") as f:
        csv.writer(f, delimiter=";").writerow([duvida["emitida_em"], duvida["n_dps"], duvida["id_dps"], chave, "", duvida["documento"],
                                               str(duvida["valor"]).replace(".", ","), "confirmada pela consulta automatica"])
    fechar_duvida(duvida["id_dps"], pasta)


# ---- Identificador por pedido ---------------------------------------------------------------------------------------------------
# O Painel manda com cada emissão o identificador do pedido (e da nota dentro dele). A nota emitida fica ligada a ele em
# pedidos_emitidos.csv (só se acrescenta): o mesmo identificador não vira outra nota, mesmo se a tela for recarregada ou reaberta.
# Se a nota foi cancelada (existe a resposta de cancelamento dela), o pedido volta a poder ser emitido.
ARQ_PEDIDOS = "pedidos_emitidos.csv"


def id_de_pedido_valido(texto):
    """O identificador como o Painel mandou (a chave do pedido tem acento, parênteses e barras): espaços normalizados, sem caracteres de
    controle; se passar de 200 caracteres vira um resumo (sha1) para caber numa linha do CSV."""
    t = " ".join(re.sub(r"[\x00-\x1f\x7f]", " ", str(texto or "")).split())
    if not t:
        return ""
    if len(t) > 200:
        import hashlib
        return "h:" + hashlib.sha1(t.encode("utf-8")).hexdigest()
    return t


def pedido_ja_emitido(pedido_id, pasta=None):
    """A chave da nota que já saiu para este pedido (e não foi cancelada), ou None."""
    pasta = Path(pasta or PASTA_REAL)
    alvo = id_de_pedido_valido(pedido_id)
    if not alvo:
        return None
    try:
        with open(pasta / ARQ_PEDIDOS, newline="", encoding="utf-8-sig", errors="replace") as f:
            linhas = list(csv.DictReader(f, delimiter=";"))
    except FileNotFoundError:
        return None
    for li in reversed(linhas):
        chave = (li.get("chave_acesso") or "").strip()
        if li.get("pedido") == alvo and chave and not (pasta / ARQ_CANCELAMENTO.format(chave=chave)).exists():
            return chave
    return None


def registrar_pedido(pedido_id, id_dps, chave, pasta=None):
    """Liga o pedido à nota que saiu. Só acrescenta."""
    alvo = id_de_pedido_valido(pedido_id)
    if not alvo or not chave:
        return
    pasta = Path(pasta or PASTA_REAL)
    pasta.mkdir(exist_ok=True)
    arq = pasta / ARQ_PEDIDOS
    novo = not arq.exists()
    with open(arq, "a", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        if novo:
            w.writerow(("quando", "pedido", "id_dps", "chave_acesso"))
        w.writerow([datetime.now().astimezone().isoformat(timespec="seconds"), alvo, id_dps, chave])
