"""A planilha "divisão de hotéis" é a única fonte do cadastro de agentes (João, 03 e 05/12/2026): mudou lá, o Painel segue.

- A planilha é SÓ LIDA. Quem muda é a coluna do agente na aba Cadastro_Hoteis da Central e (se `mail_analytics` estiver ligado) a
  coluna Operador do Cadastro_Hoteis do Mail Analytics, só no PC principal, a cada 10 min. O Mail Analytics descobre quem é cada
  máquina cruzando as caixas do Outlook com esse cadastro dele: por isso os dois mudam juntos.
- Formato dela: blocos lado a lado; o topo de cada bloco é o nome do agente, e abaixo vêm o hotel, a cidade e o e-mail da caixa.
- O hotel é reconhecido pelo E-MAIL da caixa (o nome pode variar). Troca o agente e cadastra no Painel o hotel novo; hotel tirado
  da planilha não é apagado, e um e-mail novo para um nome que já existe só é avisado (para não duplicar hotel).
- Travas: leu menos hotéis que o mínimo, a mesma caixa em dois agentes, ou mudanças demais de uma vez = NÃO aplica nada e avisa.

O que aconteceu na última vez fica em estado/planilha_agentes.json.
"""
import hashlib
import json
import re
import time
import unicodedata

from central.hoteis import CadastroHoteis
from central.sheets import nome_intervalo
from painel.relatorio_semana import PLANILHA_MAIL_ANALYTICS
from sistema import armazem
from sistema.arquivos import salvar_json
from sistema.log_util import configurar_logging

logger = configurar_logging("planilha_agentes")

AGENTES = {"JOAO": "João", "CLARA": "Clara", "CRISTIAN": "Cristian", "CHRISTIAN": "Cristian", "BERNARDO": "Bernardo", "CAMILA": "Camila"}
MINIMO_HOTEIS, MAXIMO_MUDANCAS, MAXIMO_NOVOS = 60, 25, 5
CONFERIR_DE_NOVO_SEGUNDOS = 600   # sem mudança na planilha, ainda assim confere o cadastro de tanto em tanto tempo
_VISTO = {"marca": None, "em": -1e9}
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


def hoteis_novos(achados, central, apelidos, colunas):
    """Caixas da planilha que não têm linha na Central -> ([(HOTEL, e-mail, agente)] a cadastrar, [avisos])."""
    letras = {k: ord(str((colunas or {}).get(k, v)).upper()) - 65 for k, v in (("hotel", "A"), ("email_hotel", "B"), ("agente", "C"))}
    emails = {str(l[letras["email_hotel"]]).strip().lower() for l in central or [] if len(l) > letras["email_hotel"]}
    cadastro = CadastroHoteis(central or [], apelidos or {}, colunas)
    existentes = {_chave(n) for n in cadastro.nomes()}
    novos, avisos = [], []
    for email, (hotel, agente) in sorted(achados.items()):
        if email in emails:
            continue
        nome = re.sub(r"\s*\(\d+\)\s*$", "", hotel).strip().upper()
        if not nome:
            continue
        igual = cadastro.canonico(nome)
        if (igual and _chave(igual) in existentes) or _chave(nome) in existentes:
            avisos.append(f"{nome}: a planilha tem outro e-mail para um hotel que já existe (acerte à mão)")
            continue
        novos.append((nome, email, agente))
    return novos, avisos


def relatorio():
    try:
        return json.loads(armazem.caminho("planilha_agentes.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def sincronizar(backend, central, cfg, linhas_central, aba, guardar=None, so_se_mudou=False, relogio=time.monotonic):
    """Roda no PC principal. -> True quando gravou (aí o cadastro precisa ser relido). `linhas_central` pode ser uma função (só é
    chamada quando for preciso ler o cadastro). `so_se_mudou`: planilha igual à da última vez não lê mais nada por 10 minutos."""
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
    marca = hashlib.sha1(json.dumps(sorted(achados.items()), ensure_ascii=False).encode("utf-8"), usedforsecurity=False).hexdigest()
    if so_se_mudou and marca == _VISTO["marca"] and relogio() - _VISTO["em"] < CONFERIR_DE_NOVO_SEGUNDOS:
        return False
    if callable(linhas_central):
        linhas_central = linhas_central()
    colunas = cfg.get("cadastro_colunas") or {}
    letra = str(colunas.get("agente", "C")).upper()
    mudancas, fora = planejar(achados, linhas_central, ord(str(colunas.get("email_hotel", "B")).upper()) - 65, ord(letra) - 65)
    rel.update(hoteis=len(achados), fora_do_cadastro=fora)
    maximo = int(conf.get("maximo_mudancas", MAXIMO_MUDANCAS))
    if len(mudancas) > maximo:
        return parar(f"{len(mudancas)} hotéis mudariam de agente de uma vez (acima do limite)")
    novos, avisos = hoteis_novos(achados, linhas_central, cfg.get("apelidos_hoteis"), colunas)
    if len(novos) > int(conf.get("maximo_novos", MAXIMO_NOVOS)):
        return parar(f"{len(novos)} hotéis novos de uma vez (acima do limite)")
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
    if not mudancas and not do_ma and not novos:
        guardar({**rel, "mudou": [], "mudou_mail_analytics": [], "novos": [], "avisos": avisos})
        _VISTO.update(marca=marca, em=relogio())
        return False
    frases = lambda lista: [f"{hotel}: {antigo or '(sem agente)'} → {novo}" for _l, hotel, antigo, novo in lista]
    try:
        if mudancas:
            backend.escrever(central, [(f"{nome_intervalo(aba)}!{letra}{linha}", novo) for linha, _h, _a, novo in mudancas])
        if novos:
            posicao = {k: ord(str(colunas.get(k, v)).upper()) - 65 for k, v in (("hotel", "A"), ("email_hotel", "B"), ("agente", "C"))}
            linhas_novas = []
            for nome, email, agente in novos:
                linha = [""] * (max(posicao.values()) + 1)
                linha[posicao["hotel"]], linha[posicao["email_hotel"]], linha[posicao["agente"]] = nome, email, agente
                linhas_novas.append(linha)
            backend.anexar_linhas(central, aba, linhas_novas)
        if do_ma:
            backend.escrever(id_ma, [(f"{nome_intervalo(ABA_MA)}!C{linha}", novo) for linha, _h, _a, novo in do_ma])
    except Exception as e:
        return parar(f"não consegui gravar o cadastro ({str(e)[:120]})")   # na próxima volta aplica o que faltou
    entrou = [f"{nome} entrou no cadastro ({agente})" for nome, _email, agente in novos]
    guardar({**rel, "mudou": frases(mudancas), "mudou_mail_analytics": frases(do_ma), "novos": entrou, "avisos": avisos})
    _VISTO.update(marca=marca, em=relogio())
    logger.info(f"🏨 Planilha de agentes aplicada. Painel: {'; '.join(frases(mudancas) + entrou) or 'nada'} | Mail Analytics: {'; '.join(frases(do_ma)) or 'nada'}")
    return bool(mudancas or novos)
