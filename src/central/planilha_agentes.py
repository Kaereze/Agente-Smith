"""A planilha "divisão de hotéis" manda no agente de cada hotel (João, 03/12/2026): o analista muda lá, o Painel segue.

- A planilha é SÓ LIDA. Quem muda é a coluna do agente na aba Cadastro_Hoteis da Central e (se `mail_analytics` estiver ligado) a
  coluna Operador do Cadastro_Hoteis do Mail Analytics, só no PC principal, a cada 10 min. O Mail Analytics descobre quem é cada
  máquina cruzando as caixas do Outlook com esse cadastro dele: por isso os dois mudam juntos.
- Formato dela: blocos lado a lado; o topo de cada bloco é o nome do agente, e abaixo vêm o hotel, a cidade e o e-mail da caixa.
- O hotel é reconhecido pelo E-MAIL da caixa (o nome pode variar). Só troca agente: hotel novo ou tirado só é avisado.
- Travas: leu menos hotéis que o mínimo, a mesma caixa em dois agentes, ou mudanças demais de uma vez = NÃO aplica nada e avisa.

O que aconteceu na última vez fica em estado/planilha_agentes.json.
"""
import json
import time
import unicodedata

from central.sheets import nome_intervalo
from painel.relatorio_semana import PLANILHA_MAIL_ANALYTICS
from sistema import armazem
from sistema.arquivos import salvar_json
from sistema.log_util import configurar_logging

logger = configurar_logging("planilha_agentes")

AGENTES = {"JOAO": "João", "CLARA": "Clara", "CRISTIAN": "Cristian", "CHRISTIAN": "Cristian", "BERNARDO": "Bernardo", "CAMILA": "Camila"}
MINIMO_HOTEIS, MAXIMO_MUDANCAS = 60, 25
ABA_MA = "Cadastro_Hoteis"


def _chave(texto):
    return " ".join(unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode().upper().split())


def ler_blocos(linhas):
    """-> ({e-mail: (hotel, agente)}, [problemas]) da aba em blocos."""
    def cel(r, c):
        return str(linhas[r][c]).strip() if 0 <= r < len(linhas) and 0 <= c < len(linhas[r]) else ""
    blocos = [(r, c, AGENTES[_chave(cel(r, c))]) for r in range(len(linhas)) for c in range(len(linhas[r])) if _chave(cel(r, c)) in AGENTES]
    achados, problemas = {}, []
    for r, c, agente in blocos:
        for i in range(r + 1, len(linhas)):
            if _chave(cel(i, c)) in AGENTES:      # começou o bloco de baixo
                break
            email = next((cel(i, k).lower() for k in (c + 2, c + 1, c + 3) if "@" in cel(i, k)), "")
            if not email:
                continue
            antes = achados.get(email)
            if antes and antes[1] != agente:
                problemas.append(f"{email} aparece com {antes[1]} e com {agente}")
            achados[email] = (cel(i, c), agente)
    return achados, problemas


def planejar(achados, central, coluna_email=1, coluna_agente=2):
    """-> ([(linha na planilha, hotel, agente atual, agente novo)], [hotéis da planilha sem linha na Central])."""
    mudancas, vistos = [], set()
    for n, linha in enumerate(central or [], start=1):
        email = str(linha[coluna_email]).strip().lower() if len(linha) > coluna_email else ""
        if email not in achados:
            continue
        vistos.add(email)
        atual = str(linha[coluna_agente]).strip() if len(linha) > coluna_agente else ""
        novo = achados[email][1]
        if _chave(atual) != _chave(novo):
            mudancas.append((n, str(linha[0]).strip(), atual, novo))
    return mudancas, sorted(achados[e][0] for e in achados if e not in vistos)


def relatorio():
    try:
        return json.loads(armazem.caminho("planilha_agentes.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def sincronizar(backend, central, cfg, linhas_central, aba, guardar=None):
    """Roda no PC principal, junto da releitura do cadastro. -> True quando gravou (aí o cadastro precisa ser relido)."""
    conf = cfg.get("planilha_agentes") or {}
    if not conf.get("ativo") or not conf.get("id"):
        return False
    guardar = guardar or (lambda r: salvar_json(armazem.caminho("planilha_agentes.json"), r))
    nome = conf.get("aba", "DIVISÕES DE HOTEIS")
    rel = {"quando": time.strftime("%Y-%m-%d %H:%M")}

    def parar(motivo):
        logger.warning(f"⚠️ Planilha de agentes: {motivo}. Nada foi mudado.")
        guardar({**rel, "erro": motivo})
        return False
    try:
        lidas, erros = backend.ler_abas(conf["id"], [nome])
    except Exception as e:
        return parar(f"não consegui ler ({str(e)[:120]})")
    if nome not in lidas:
        return parar(f"a aba \"{nome}\" não foi encontrada ({str((erros or {}).get(nome, ''))[:80]})")
    achados, problemas = ler_blocos(lidas[nome])
    if problemas:
        return parar("; ".join(problemas[:3]))
    if len(achados) < int(conf.get("minimo_hoteis", MINIMO_HOTEIS)):
        return parar(f"só reconheci {len(achados)} hotéis (o formato mudou?)")
    colunas = cfg.get("cadastro_colunas") or {}
    letra = str(colunas.get("agente", "C")).upper()
    mudancas, fora = planejar(achados, linhas_central, ord(str(colunas.get("email_hotel", "B")).upper()) - 65, ord(letra) - 65)
    rel.update(hoteis=len(achados), fora_do_cadastro=fora)
    maximo = int(conf.get("maximo_mudancas", MAXIMO_MUDANCAS))
    if len(mudancas) > maximo:
        return parar(f"{len(mudancas)} hotéis mudariam de agente de uma vez (acima do limite)")
    do_ma, id_ma = [], str(cfg.get("mail_analytics_planilha") or PLANILHA_MAIL_ANALYTICS)
    if conf.get("mail_analytics"):   # lê antes de gravar qualquer coisa: com problema lá, nada muda em lugar nenhum
        try:
            linhas_ma = backend.ler_abas(id_ma, [ABA_MA])[0][ABA_MA]
        except Exception as e:
            return parar(f"não consegui ler o cadastro do Mail Analytics ({str(e)[:120]})")
        if [_chave(c) for c in (linhas_ma[0] if linhas_ma else [])[:3]] != ["NOME", "EMAIL", "OPERADOR"]:
            return parar("o cadastro do Mail Analytics mudou de formato (esperava Nome, Email, Operador)")
        do_ma = planejar(achados, linhas_ma)[0]
        if len(do_ma) > maximo:
            return parar(f"{len(do_ma)} hotéis mudariam no Mail Analytics de uma vez (acima do limite)")
    if not mudancas and not do_ma:
        guardar({**rel, "mudou": [], "mudou_mail_analytics": []})
        return False
    frases = lambda lista: [f"{hotel}: {antigo or '(sem agente)'} → {novo}" for _l, hotel, antigo, novo in lista]
    try:
        if mudancas:
            backend.escrever(central, [(f"{nome_intervalo(aba)}!{letra}{linha}", novo) for linha, _h, _a, novo in mudancas])
        if do_ma:
            backend.escrever(id_ma, [(f"{nome_intervalo(ABA_MA)}!C{linha}", novo) for linha, _h, _a, novo in do_ma])
    except Exception as e:
        return parar(f"não consegui gravar o cadastro ({str(e)[:120]})")   # na próxima volta aplica o que faltou
    guardar({**rel, "mudou": frases(mudancas), "mudou_mail_analytics": frases(do_ma)})
    logger.info(f"🏨 Planilha de agentes aplicada. Painel: {'; '.join(frases(mudancas)) or 'nada'} | Mail Analytics: {'; '.join(frases(do_ma)) or 'nada'}")
    return bool(mudancas)
