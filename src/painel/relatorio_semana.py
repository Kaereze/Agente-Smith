"""Relatório do dia e da semana na Gerência (usuário, 11/10/2026): os números que o Mail Analytics já grava na planilha dele
(e-mails recebidos e enviados, ligações, substituições/cancelamentos e NFs emitidas, por operador, dia e hotel)
mais os pedidos de formulário do Painel. Compara com a semana anterior e monta um resumo pronto pra mandar.

SÓ LÊ a planilha do Mail Analytics (o código dele não é mexido — regra do usuário). 1 leitura em lote das 4 abas,
guardada 30 min (cota do Google).

07/12/2026 (auditoria): o clique nunca espera o Google. Antes, com a cópia vencida, o clique lia a planilha na hora (até 112 s).
Agora uma linha do servidor deixa a leitura pronta (aquecer) e o clique usa ler_sem_esperar: devolve o que tem na hora e, se
venceu, relê por trás. Só a primeiríssima vez (Painel acabou de ligar, nada guardado) o clique espera.
"""
import datetime
import logging
import re
import threading
import time
import ajustes
from emails import ligacoes

logger = logging.getLogger(__name__)

PLANILHA_MAIL_ANALYTICS = "1e78L9EJeYzW_jWOZF5jqKPKu9vmKs1ZBstV_2FLZ_rY"
ABAS = {"João": "Agente_Joao", "Clara": "Agente_Clara", "Cristian": "Agente_Cristian", "Bernardo": "Agente_Bernardo", "Camila": "Agente_Camila"}
CAMPOS = [("recebidos", "Emails Recebidos"), ("enviados", "Emails Enviados"), ("ligacoes", "Ligações"),
          ("subst_canc", "Substituições/Cancelamentos"), ("nfs", "NFs Emitidas")]
CACHE_SEGUNDOS = ajustes.valor("google.relatorio_semana_cache_segundos")
_CACHE = {"em": -1e9, "dados": None}


def hora_do_carimbo(carimbo):
    """'07/12/2026 13:29:22' (ou '2026-12-07 13:29') -> 13; None se não há hora no texto."""
    m = re.search(r"(?<!\d)(\d{1,2}):\d{2}", str(carimbo or ""))
    return int(m.group(1)) if m and int(m.group(1)) < 24 else None


def _num(v):
    try:
        return int(float(str(v).replace(",", ".").strip() or 0))
    except ValueError:
        return 0


def _dia(texto):
    try:
        return datetime.datetime.strptime(str(texto).strip()[:10], "%d/%m/%Y").date()
    except ValueError:
        return None


def ler(backend, planilha=PLANILHA_MAIL_ANALYTICS, forcar=False):
    """-> {agente: [{"dia", "hotel", recebidos, enviados, ligacoes, subst_canc, nfs}]} (guardado 30 min)."""
    if not forcar and _CACHE["dados"] is not None and time.monotonic() - _CACHE["em"] < CACHE_SEGUNDOS:
        return _CACHE["dados"]
    lidas, _ = backend.ler_abas(planilha, list(ABAS.values()))
    saida = {}
    for agente, aba in ABAS.items():
        linhas = lidas.get(aba) or []
        if not linhas:
            continue
        cab = [str(c).strip().lower() for c in linhas[0]]   # 07/12/2026: a aba do Cristian tem "LIgações" (I maiúsculo)
        idx = {k: cab.index(nome.lower()) for k, nome in CAMPOS if nome.lower() in cab}
        regs = []
        for l in linhas[1:]:
            if not l or len(l) < 2:
                continue
            dia = _dia(l[0])
            if not dia:
                continue
            reg = {"dia": dia, "hotel": str(l[1]).strip()}
            for k, i in idx.items():
                reg[k] = _num(l[i]) if i < len(l) else 0
            regs.append(reg)
        saida[agente] = regs
    _CACHE.update(em=time.monotonic(), dados=saida)
    return saida


_RELENDO = threading.Lock()


def vencido():
    return _CACHE["dados"] is None or time.monotonic() - _CACHE["em"] >= CACHE_SEGUNDOS


def reler_por_tras(backend, planilha=PLANILHA_MAIL_ANALYTICS):
    """Relê a planilha numa linha própria (uma releitura por vez). -> True se começou uma agora."""
    if not _RELENDO.acquire(blocking=False):
        return False

    def corre():
        try:
            ler(backend, planilha, forcar=True)
        except Exception as e:   # a tela segue com a leitura anterior
            logger.warning(f"⚠️ Mail Analytics: releitura por trás falhou ({str(e)[:100]})")
        finally:
            _RELENDO.release()
    threading.Thread(target=corre, daemon=True, name="releitura_mail_analytics").start()
    return True


def ler_sem_esperar(backend, planilha=PLANILHA_MAIL_ANALYTICS):
    """Para o clique: o que já está guardado, na hora (mesmo vencido, aí relê por trás). Nada guardado ainda: lê agora."""
    if _CACHE["dados"] is None:
        return ler(backend, planilha, forcar=True)
    if vencido():
        reler_por_tras(backend, planilha)
    return _CACHE["dados"]


def aquecer(backend, planilha=PLANILHA_MAIL_ANALYTICS):
    """Para a linha do servidor: deixa a leitura pronta antes de alguém abrir a Gerência (só lê quando venceu)."""
    if vencido():
        ler(backend, planilha, forcar=True)


def semana(referencia, deslocamento=0):
    """Segunda a domingo da semana de `referencia` (deslocamento 1 = a semana anterior)."""
    ini = referencia - datetime.timedelta(days=referencia.weekday() + 7 * deslocamento)
    return ini, ini + datetime.timedelta(days=6)


def agentes_faltando(rel):
    """Quem ainda precisa gravar o Mail Analytics. Com alguém aqui, o relatório NÃO vai aos gerentes (João, 05/12/2026).
    Dia de semana: os 5 agentes. Sábado e domingo: só quem trabalhou (tem NF na própria pasta do Dropbox naquele dia).
    Na semana e no mês: os 5, gravados até o último dia útil do período."""
    por, ultimo, ref = rel.get("por_agente") or {}, rel.get("ultimo_dia") or {}, rel.get("ref_dia") or ""

    def sem(a):
        return not (por.get(a) or {}).get("dias")
    if rel.get("tipo") == "dia" and rel.get("ini") and (rel.get("bloco") or datetime.date.fromisoformat(rel["ini"]).weekday() >= 5):
        pastas = rel.get("nf_dropbox") or {}
        sexta = list(AGENTES_COM_SEXTA) if rel.get("bloco") else []   # relatório do fim de semana: a sexta deles também vale
        if not pastas.get("disponivel"):   # sem as pastas não dá para saber: exige os três do fim de semana
            return [a for a in list(AGENTES_FIM_DE_SEMANA) + sexta if sem(a)]
        trabalhou = [a for a in ABAS if (pastas.get("por_agente", {}).get(a) or {}).get("total") or a in sexta]
        if not trabalhou and all(sem(a) for a in ABAS):   # ninguém gravou nada: não há o que enviar
            return list(AGENTES_FIM_DE_SEMANA)
        return [a for a in trabalhou if sem(a)]
    if rel.get("tipo") != "dia" and ref:
        util = datetime.date.fromisoformat(ref)
        while util.weekday() >= 5:
            util -= datetime.timedelta(days=1)
        ref = util.isoformat()
    return [a for a in ABAS if sem(a) or (rel.get("tipo") != "dia" and (ultimo.get(a) or "") < ref)]


AGENTES_FIM_DE_SEMANA = ("João", "Cristian", "Camila")   # o mesmo de contagem_painel (um teste confere)
AGENTES_COM_SEXTA = ("Bernardo", "Clara")   # no relatório de segunda entra também a sexta deles (João, 07/12/2026)


def faixa_do_agente(agente, ini, fim, bloco):
    """(ini, fim) do agente no período. Fim de semana (relatório de segunda): sábado e domingo; Bernardo e Clara também a sexta."""
    if not bloco:
        return ini, fim
    return (fim - datetime.timedelta(days=2) if agente in AGENTES_COM_SEXTA else fim - datetime.timedelta(days=1)), fim


def _somar(regs, ini, fim):
    total = {k: 0 for k, _ in CAMPOS}
    dias = set()
    for r in regs:
        if ini <= r["dia"] <= fim:
            dias.add(r["dia"])
            for k, _ in CAMPOS:
                total[k] += r.get(k, 0)
    total["dias"] = len(dias)
    return total


def juntar_fontes(ma, painel, tipo):
    """Mail Analytics + contagem do fim de semana do Painel, sem contar em dobro (usuário, 11/10/2026).
    O Mail Analytics de João e Cristian grava sexta+sábado+domingo numa linha só (a do domingo), na segunda de manhã.
    - Semana: se a linha do domingo já existe, vale a dela; se não, entra a contagem do Painel daqueles dias.
    - Dia: sexta, sábado e domingo vêm da contagem do Painel (separada por dia); a linha somada do domingo sai.
    -> ({agente: [registros]}, [agentes com dias contados pelo Painel])"""
    saida, usou = {}, []
    for agente in set(ma) | set(painel or {}):
        regs = list(ma.get(agente, []))
        p = (painel or {}).get(agente, [])
        if p and agente in AGENTES_FIM_DE_SEMANA:
            dias_ma = {r["dia"] for r in regs}
            blocos = {}
            for r in p:
                blocos.setdefault(r["dia"] + datetime.timedelta(days=6 - r["dia"].weekday()), []).append(r)
            for domingo, rp in blocos.items():
                if tipo == "dia":
                    regs = [r for r in regs if r["dia"] != domingo] + rp
                elif domingo not in dias_ma:
                    regs += rp
                else:
                    continue
                if agente not in usou:
                    usou.append(agente)
        saida[agente] = regs
    return saida, sorted(usou)


def _mes(ano, mes):
    """-> (primeiro dia, último dia) do mês (mes pode passar de 12 ou ficar abaixo de 1)."""
    ano, mes = ano + (mes - 1) // 12, (mes - 1) % 12 + 1
    ini = datetime.date(ano, mes, 1)
    prox = datetime.date(ano + (mes == 12), mes % 12 + 1, 1)
    return ini, prox - datetime.timedelta(days=1)


def periodo(hoje, tipo="semana", deslocamento=0, contra="anterior"):
    """-> (ini, fim, ini_anterior, fim_anterior). Dia: o dia (hoje - deslocamento) contra o dia anterior.
    Mês (repaginação v2, 14/10/2026): o mês contra o anterior; no mês corrente, compara os mesmos dias (01 a hoje)."""
    if tipo == "mes":
        ini, fim = _mes(hoje.year, hoje.month - deslocamento)
        ini_ant, fim_mes_ant = _mes(hoje.year, hoje.month - deslocamento - 1)
        dias = (min(fim, hoje) - ini).days
        return ini, fim, ini_ant, min(fim_mes_ant, ini_ant + datetime.timedelta(days=dias))
    if tipo == "dia":
        d = hoje - datetime.timedelta(days=deslocamento)
        antes = d - datetime.timedelta(days=7 if contra == "semana" else 1)   # segunda contra segunda, não contra o domingo
        return d, d, antes, antes
    ini, fim = semana(hoje, deslocamento)
    return (ini, fim) + semana(hoje, deslocamento + 1)


def montar(dados, hoje, deslocamento=0, pedidos=None, tipo="semana", painel=None, contra="anterior", marcadas=None):
    """dados: ler() (Mail Analytics). pedidos: [(data iso, agente)] dos formulários do Painel. tipo: "semana" | "dia".
    painel: contagem do fim de semana do Painel (contagem_painel.ler_abas). marcadas: estado.ligacoes (marca de ligação
    do Painel, 09/12/2026) — soma em cima do que o Mail Analytics já conta, não substitui (duas formas de marcar a
    mesma ligação). -> dict pro Painel."""
    dados, contado_painel = juntar_fontes(dados, painel, tipo)
    if tipo == "dia" and deslocamento < 0:   # "auto": o último dia que o Mail Analytics já gravou
        ultimo = max((r["dia"] for regs in dados.values() for r in regs if r["dia"] <= hoje), default=hoje)
        deslocamento = (hoje - ultimo).days
    ini, fim, ini_ant, fim_ant = periodo(hoje, tipo, deslocamento, contra)
    # Domingo (João, 07/12/2026): o "dia" de domingo é o relatório do FIM DE SEMANA, que sai na segunda: sábado e domingo somados
    # (Bernardo e Clara também com a sexta), contra o fim de semana anterior. Os outros dias seguem sem soma.
    bloco = tipo == "dia" and ini.weekday() == 6
    sete = datetime.timedelta(days=7)
    faixas = {a: faixa_do_agente(a, ini, fim, bloco) for a in dados}
    if bloco:
        ini, ini_ant, fim_ant = ini - datetime.timedelta(days=1), ini - datetime.timedelta(days=1) - sete, fim - sete
    fim_real = min(fim, hoje)
    por_agente, anterior = {}, {}
    for agente, regs in dados.items():
        a_ini, a_fim = faixas[agente] if bloco else (ini, fim)
        a_ini_ant, a_fim_ant = (a_ini - sete, a_fim - sete) if bloco else (ini_ant, fim_ant)
        por_agente[agente] = _somar(regs, a_ini, a_fim)
        anterior[agente] = _somar(regs, a_ini_ant, a_fim_ant)
        if marcadas:
            por_agente[agente]["ligacoes"] += ligacoes.contar_por_agente(marcadas, a_ini, a_fim).get(agente, 0)
            anterior[agente]["ligacoes"] += ligacoes.contar_por_agente(marcadas, a_ini_ant, a_fim_ant).get(agente, 0)
    for agente, d in por_agente.items():
        d["pedidos"] = sum(1 for q, a in (pedidos or []) if a == agente and ini.isoformat() <= q <= fim.isoformat())
        anterior[agente]["pedidos"] = sum(1 for q, a in (pedidos or []) if a == agente and ini_ant.isoformat() <= q <= fim_ant.isoformat())
    chaves = [k for k, _ in CAMPOS] + ["pedidos"]
    total = {k: sum(d.get(k, 0) for d in por_agente.values()) for k in chaves}
    total_ant = {k: sum(d.get(k, 0) for d in anterior.values()) for k in chaves}
    hoteis = {}
    for agente, regs in dados.items():
        a_ini, a_fim = faixas[agente] if bloco else (ini, fim)
        for r in regs:
            agora_ = a_ini <= r["dia"] <= a_fim
            if agora_ or (a_ini - sete <= r["dia"] <= a_fim - sete if bloco else ini_ant <= r["dia"] <= fim_ant):
                h = hoteis.setdefault(r["hotel"], {"hotel": r["hotel"], "agente": agente, "recebidos": 0, "nfs": 0, "subst_canc": 0,
                                                   "recebidos_ant": 0, "nfs_ant": 0, "subst_canc_ant": 0})
                for k in ("recebidos", "nfs", "subst_canc"):
                    h[k if agora_ else k + "_ant"] += r.get(k, 0)
    top = sorted((h for h in hoteis.values() if h["recebidos"] or h["nfs"]), key=lambda h: (h["recebidos"], h["nfs"]), reverse=True)[:8]
    todos_hoteis = sorted(hoteis.values(), key=lambda h: h["hotel"])
    ultimo_dia = {a: max((r["dia"] for r in regs), default=None) for a, regs in dados.items()}
    por_dia = {}   # o movimento de cada dia do período, somando os agentes (gráfico da sub-aba Mail Analytics)
    gravado_ate = max((q for q in ultimo_dia.values() if q), default=fim_real)   # dia que o Mail Analytics ainda não gravou não vira zero no gráfico
    d = ini
    while d <= min(fim_real, gravado_ate):
        por_dia[d] = {k: 0 for k, _ in CAMPOS}
        d += datetime.timedelta(days=1)
    for agente, regs in dados.items():
        for r in regs:
            if r["dia"] in por_dia and (not bloco or faixas[agente][0] <= r["dia"] <= faixas[agente][1]):
                for k, _ in CAMPOS:
                    por_dia[r["dia"]][k] += r.get(k, 0)
    ref = min(fim_real, gravado_ate)   # o dia mais novo COM dado dentro do período: dele saem os gráficos e as comparações
    pedidos_por_dia = {}
    for q, _a in (pedidos or []):
        pedidos_por_dia[q] = pedidos_por_dia.get(q, 0) + 1
    serie, d = [], ref - datetime.timedelta(days=27)
    while d <= ref:
        dia_ = {k: 0 for k, _ in CAMPOS}
        for regs in dados.values():
            for r in regs:
                if r["dia"] == d:
                    for k, _ in CAMPOS:
                        dia_[k] += r.get(k, 0)
        serie.append({"dia": d.isoformat(), **dia_, "pedidos": pedidos_por_dia.get(d.isoformat(), 0)})
        d += datetime.timedelta(days=1)
    return {"ref_dia": ref.isoformat(), "serie": serie, "contra": contra,
            "ini": ini.isoformat(), "fim": fim.isoformat(), "ate": fim_real.isoformat(), "deslocamento": deslocamento,
            "por_agente": por_agente, "anterior": anterior, "total": total, "total_anterior": total_ant,
            "hoteis": top, "hoteis_todos": todos_hoteis, "por_dia": [{"dia": q.isoformat(), **v} for q, v in por_dia.items()], "ini_anterior": ini_ant.isoformat(), "fim_anterior": fim_ant.isoformat(),
            "ultimo_dia": {a: d.isoformat() if d else "" for a, d in ultimo_dia.items()},
            "tipo": tipo, "contado_painel": [a for a in contado_painel if por_agente.get(a, {}).get("dias")],
            "bloco": bloco, "ini_agente": {a: f[0].isoformat() for a, f in faixas.items()} if bloco else {},
            "texto": resumo_texto(ini, fim_real, por_agente, total, total_ant, top,
                                  "fim_de_semana" if bloco else "dia_semana" if tipo == "dia" and contra == "semana" else tipo)}


def html_do_relatorio(texto):
    """O texto do relatório como HTML simples para o e-mail da Gerência (título, tópicos e blocos), sem nada além do que está no texto."""
    import html
    partes = ['<div style="font-family:Segoe UI,Arial,sans-serif;font-size:14px;color:#1a1c19">']
    for i, linha in enumerate(str(texto or "").split("\n")):
        linha = linha.rstrip()
        if i == 0:
            partes.append(f'<h2 style="margin:0 0 8px;font-size:18px">{html.escape(linha)}</h2>')
        elif not linha:
            partes.append("<br>")
        elif linha.startswith("• "):
            partes.append(f'<div style="margin:2px 0">• {html.escape(linha[2:])}</div>')
        else:
            partes.append(f'<div style="font-weight:600;margin-top:8px">{html.escape(linha)}</div>')
    partes.append('<p style="color:#666;font-size:12px;margin-top:18px">Enviado pelo Painel Fiscal, com os números do Mail Analytics e do Painel.</p></div>')
    return "".join(partes)


def _var(agora, antes, tipo="semana"):
    if not antes:
        return ""
    v = round(100 * (agora - antes) / antes)
    contra = {"dia": "dia anterior", "dia_semana": "mesmo dia da semana passada", "mes": "mês anterior",
              "fim_de_semana": "fim de semana anterior"}.get(tipo, "semana anterior")
    return f" ({'+' if v > 0 else ''}{v}% vs {contra})" if v else f" (igual ao {contra})" if tipo in ("dia", "dia_semana", "mes", "fim_de_semana") else f" (igual à {contra})"


DIAS = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo"]


def resumo_texto(ini, fim, por_agente, total, total_ant, top, tipo="semana"):
    """Texto pronto pra colar no WhatsApp/e-mail do gerente."""
    titulo = (f"Relatório do dia — {ini:%d/%m/%Y} ({DIAS[ini.weekday()]})" if tipo in ("dia", "dia_semana") else f"Relatório do mês — {ini:%d/%m} a {fim:%d/%m}"
              if tipo == "mes" else f"Relatório do fim de semana — {ini:%d/%m} a {fim:%d/%m}" if tipo == "fim_de_semana"
              else f"Relatório da semana — {ini:%d/%m} a {fim:%d/%m}")
    _v = lambda a, b: _var(a, b, tipo)
    linhas = [titulo, "",
              f"• Pedidos de NF (formulário): {total['pedidos']}{_v(total['pedidos'], total_ant['pedidos'])}",
              f"• E-mails recebidos: {total['recebidos']}{_v(total['recebidos'], total_ant['recebidos'])}",
              f"• E-mails enviados: {total['enviados']}{_v(total['enviados'], total_ant['enviados'])}",
              f"• NFs emitidas: {total['nfs']}{_v(total['nfs'], total_ant['nfs'])}",
              f"• Substituições/cancelamentos: {total['subst_canc']}",
              f"• Ligações: {total['ligacoes']}", "", "Por operador:"]
    for a, d in sorted(por_agente.items(), key=lambda x: -x[1]["nfs"]):
        linhas.append(f"• {a}: {d['nfs']} NFs · {d['recebidos']} e-mails recebidos · {d['enviados']} enviados · "
                      f"{d['pedidos']} pedidos · {d['subst_canc']} subst./canc.")
    if top:
        linhas += ["", "Hotéis com mais movimento:"]
        linhas += [f"• {h['hotel']} ({h['agente']}): {h['recebidos']} e-mails" + (f" · {h['nfs']} NFs" if "nfs" in h else "") for h in top[:5]]
    return "\n".join(linhas)
