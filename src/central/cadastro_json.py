"""cadastros/hoteis.json manda no cadastro dos hotéis (João, 30/11/2026: "trocou no JSON, muda na planilha, no código, em tudo").

Quem edita: o João, à mão, no arquivo (um hotel por linha: hotel, agente, e-mail da caixa, apelidos).
Quem aplica: só o PC principal, que fala com a Central de verdade (o servidor central). Os outros PCs leem a Central como sempre.

Como aplica, sem desfazer nada que ninguém pediu:
- O principal guarda a última versão que aplicou (estado/cadastro_json_aplicado.json).
- A primeira vez que vê o arquivo, só guarda essa versão (não grava nada): o arquivo pode ter nascido de uma cópia antiga.
- Depois, quando o arquivo muda, aplica só o que mudou entre as duas versões: hotel novo (linha nova), agente ou e-mail
  trocado (a célula da linha do hotel) e hotel tirado (a linha fica em branco; nada de apagar linhas da aba).
- O que a Central tem e o arquivo não (ou o contrário) aparece como "diferença" no Monitoramento, para o João acertar.
O relatório da última vez fica em estado/cadastro_json.json e o Painel mostra no Monitoramento → Cadastro.
"""
import json
import logging
import time

from config import CAMINHO_HOTEIS, ErroDeConfig, ler_hoteis_json
from sistema import armazem
from central.sheets import nome_intervalo
from central.tratamento import normalizar

logger = logging.getLogger(__name__)

CAMINHO_BASE = armazem.caminho("cadastro_json_aplicado.json")
CAMINHO_RELATORIO = armazem.caminho("cadastro_json.json")


def agentes_validos(cfg):
    nomes = set((cfg.get("agentes") or {}).keys()) | set((cfg.get("nomes_dos_pcs") or {}).values())
    if cfg.get("agente_principal"):
        nomes.add(cfg["agente_principal"])
    return {n for n in nomes if n and not str(n).startswith("_") and normalizar(n) not in ("servidor ra", "usuario")}


def validar(dados, validos):
    """Lista de problemas em frases (vazia = tudo certo)."""
    erros, vistos = [], {}
    for i, h in enumerate(dados.get("hoteis") or [], start=1):
        if not isinstance(h, dict):
            erros.append(f"linha {i} da lista não é um hotel ({{\"hotel\": ..., \"agente\": ...}})")
            continue
        nome = str(h.get("hotel") or "").strip()
        if not nome:
            erros.append(f"hotel {i} da lista está sem nome")
            continue
        n = normalizar(nome)
        if n in vistos:
            erros.append(f"{nome} aparece duas vezes")
        vistos[n] = nome
        agente = str(h.get("agente") or "").strip()
        if agente not in validos:
            erros.append(f"{nome}: agente \"{agente}\" não existe (use {', '.join(sorted(validos))})")
        email = str(h.get("email") or "").strip()
        if email and ("@" not in email or " " in email):
            erros.append(f"{nome}: e-mail \"{email}\" não parece um e-mail")
        if not isinstance(h.get("apelidos", []), list):
            erros.append(f"{nome}: apelidos precisa ser uma lista, ex.: [\"CWB\"]")
    return erros


def por_hotel(dados):
    """{nome normalizado: {"hotel", "agente", "email"}} do arquivo."""
    return {normalizar(h["hotel"]): {"hotel": str(h["hotel"]).strip().upper(), "agente": str(h.get("agente") or "").strip(),
                                     "email": str(h.get("email") or "").strip().lower()}
            for h in dados.get("hoteis") or [] if isinstance(h, dict) and str(h.get("hotel") or "").strip()}


def mudancas(antes, depois):
    """O que mudou de uma versão do arquivo para a outra: [(tipo, hotel novo/atual)]; tipo = novo | tirar | trocar."""
    a, d = por_hotel(antes), por_hotel(depois)
    ops = [("novo", d[k]) for k in d if k not in a]
    ops += [("trocar", d[k]) for k in d if k in a and (a[k]["agente"] != d[k]["agente"] or a[k]["email"] != d[k]["email"])]
    ops += [("tirar", a[k]) for k in a if k not in d]
    return ops


def _colunas(cfg):
    col = cfg.get("cadastro_colunas") or {}
    letra = {k: str(col.get(k, padrao)).upper() for k, padrao in (("hotel", "A"), ("email_hotel", "B"), ("agente", "C"))}
    return letra, {k: ord(v) - 65 for k, v in letra.items()}


def da_central(linhas, cfg):
    """{nome normalizado: {"hotel", "agente", "email", "linha"}} da aba Cadastro_Hoteis (linha = nº na planilha, 1 = cabeçalho)."""
    _, i = _colunas(cfg)
    out = {}
    for n, l in enumerate(linhas or [], start=1):
        cel = lambda k: str(l[i[k]]).strip() if len(l) > i[k] else ""
        nome = cel("hotel")
        if not nome or normalizar(cel("agente")) in ("agente", "operador") or normalizar(nome) in ("nome", "hotel"):
            continue
        out.setdefault(normalizar(nome), {"hotel": nome, "agente": cel("agente"), "email": cel("email_hotel").lower(), "linha": n})
    return out


def diferencas(dados, linhas, cfg):
    """Frases curtas com o que a Central e o arquivo não concordam."""
    arq, cen = por_hotel(dados), da_central(linhas, cfg)
    out = [f"{cen[k]['hotel']} está na Central ({cen[k]['agente']}) e não no hoteis.json" for k in cen if k not in arq]
    out += [f"{arq[k]['hotel']} está no hoteis.json e não na Central" for k in arq if k not in cen]
    for k in arq:
        if k in cen and normalizar(arq[k]["agente"]) != normalizar(cen[k]["agente"]):
            out.append(f"{arq[k]['hotel']}: no hoteis.json é {arq[k]['agente']}, na Central é {cen[k]['agente'] or '(sem agente)'}")
        elif k in cen and arq[k]["email"] != cen[k]["email"]:
            out.append(f"{arq[k]['hotel']}: e-mail diferente (hoteis.json {arq[k]['email'] or 'vazio'}, Central {cen[k]['email'] or 'vazio'})")
    return out


def _ler_json(caminho, padrao):
    try:
        return json.loads(caminho.read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return padrao


def _gravar_json(caminho, dados):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    tmp = caminho.with_suffix(".tmp")
    tmp.write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(caminho)


def relatorio():
    return _ler_json(CAMINHO_RELATORIO, {})


def sincronizar(backend, central, cfg, linhas_cadastro, aba, caminho=None, base=None, saida=None):
    """Roda no PC principal, junto da releitura do cadastro (a cada 10 min e ao abrir o Painel).
    Devolve True quando gravou algo na Central (aí o cadastro precisa ser relido)."""
    base_p, saida_p = base or CAMINHO_BASE, saida or CAMINHO_RELATORIO
    agora = time.strftime("%Y-%m-%d %H:%M")
    try:
        dados = ler_hoteis_json(caminho or CAMINHO_HOTEIS)
    except ErroDeConfig as e:
        _gravar_json(saida_p, {"quando": agora, "erro": str(e)})
        logger.warning(f"⚠️ hoteis.json: {e}")
        return False
    erros = validar(dados, agentes_validos(cfg))
    if erros:
        _gravar_json(saida_p, {"quando": agora, "erro": "hoteis.json com problema; nada foi aplicado", "problemas": erros})
        logger.warning(f"⚠️ hoteis.json com problema, nada aplicado: {'; '.join(erros[:5])}")
        return False
    antes = _ler_json(base_p, None)
    rel = {"quando": agora, "hoteis": len(dados.get("hoteis") or []), "anterior": relatorio().get("aplicado")}
    if antes is None:   # primeira vez: só guarda (o arquivo pode ter nascido de uma cópia antiga; nada é sobrescrito)
        _gravar_json(base_p, dados)
        rel.update(primeira=True, diferencas=diferencas(dados, linhas_cadastro, cfg))
        _gravar_json(saida_p, rel)
        logger.info(f"🏨 hoteis.json visto pela primeira vez ({rel['hoteis']} hotéis): guardado, nada gravado na Central")
        return False
    ops = mudancas(antes, dados)
    if not ops:
        rel.update(aplicado=rel.pop("anterior"), diferencas=diferencas(dados, linhas_cadastro, cfg))
        _gravar_json(saida_p, rel)
        return False

    letra, _ = _colunas(cfg)
    cen, nome_aba = da_central(linhas_cadastro, cfg), nome_intervalo(aba)
    celulas, novas, feitas = [], [], []
    for tipo, h in ops:
        k = normalizar(h["hotel"])
        if tipo == "tirar":
            if k in cen:
                celulas += [(f"{nome_aba}!{letra[c]}{cen[k]['linha']}", "") for c in ("hotel", "email_hotel", "agente")]
                feitas.append(f"{h['hotel']} saiu do cadastro")
            continue
        if k in cen:   # novo no arquivo, mas já na Central: só acerta agente e e-mail
            celulas += [(f"{nome_aba}!{letra['agente']}{cen[k]['linha']}", h["agente"]),
                        (f"{nome_aba}!{letra['email_hotel']}{cen[k]['linha']}", h["email"])]
            feitas.append(f"{h['hotel']} → {h['agente']}" + (f" ({h['email']})" if h["email"] else ""))
        else:
            linha = [""] * (max(ord(v) - 65 for v in letra.values()) + 1)
            for c, v in (("hotel", h["hotel"]), ("email_hotel", h["email"]), ("agente", h["agente"])):
                linha[ord(letra[c]) - 65] = v
            novas.append(linha)
            feitas.append(f"{h['hotel']} entrou no cadastro ({h['agente']})")
    try:
        if celulas:
            backend.escrever(central, celulas)
        if novas:
            backend.anexar_linhas(central, aba, novas)
    except Exception as e:   # não guarda a versão: tenta de novo na próxima volta
        _gravar_json(saida_p, {**rel, "erro": f"não consegui gravar na Central agora ({e}); tento de novo em 10 min"})
        logger.warning(f"⚠️ hoteis.json: não consegui gravar na Central ({e})")
        return False
    _gravar_json(base_p, dados)
    rel.update(aplicado=agora, mudancas=feitas, diferencas=[])
    _gravar_json(saida_p, rel)
    logger.info(f"🏨 hoteis.json aplicado na Central: {'; '.join(feitas)}")
    return True
