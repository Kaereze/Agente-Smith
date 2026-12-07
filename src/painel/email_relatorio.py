"""O e-mail gráfico do relatório da Gerência, nas versões clara e escura (formato aprovado pelo João em 03/12/2026).

Só tabelas e estilo na própria marca, com bgcolor e width: é o que o Outlook entende. Entra o relatório já montado
(relatorio_semana.montar + nf_dropbox); sai o HTML. Agente sem dia gravado no Mail Analytics aparece como "sem dados"
(nunca como zero) e, faltando alguém, os números do Mail Analytics não são comparados com o período anterior.
"""
import datetime
import html

TEMAS = {
    "claro": {"fora": "#eef0e8", "cartao": "#fcfaf4", "bloco": "#f2efe4", "texto": "#1a1c19", "apagado": "#545b52", "linha": "#e3e0d3",
              "verde": "#0b6c5f", "cheio": "#14917f", "fraco": "#8cbfb5", "trilho": "#e7e3d4", "ambar": "#7a4f00", "destaque": "#dcefe8"},
    "escuro": {"fora": "#0d1410", "cartao": "#17201a", "bloco": "#222d26", "texto": "#f3efe4", "apagado": "#aeb3a6", "linha": "#323d36",
               "verde": "#86dcb0", "cheio": "#2fb38f", "fraco": "#2c6f5b", "trilho": "#2c3831", "ambar": "#f2c76b", "destaque": "#1f3a2f"},
}
DIAS = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]
HOTEIS_NO_EMAIL = 5
e = html.escape


def _br(iso):
    return f"{iso[8:10]}/{iso[5:7]}" if iso else ""


def _periodo(rel):
    """-> (rótulo de cima, 'comparado com …', nome curto do anterior)."""
    tipo, ini, ate = rel.get("tipo"), rel.get("ini", ""), rel.get("ate") or rel.get("fim", "")
    ant, ant_fim = rel.get("ini_anterior", ""), rel.get("fim_anterior", "")
    if rel.get("bloco"):
        return (f"RELATÓRIO DO FIM DE SEMANA · SÁB {_br(ini)} A DOM {_br(ate)}", f"comparado com {_br(ant)} a {_br(ant_fim)}", "fim de semana anterior")
    if tipo == "dia":
        dia = datetime.date.fromisoformat(ini)
        return f"RELATÓRIO DO DIA · {DIAS[dia.weekday()].upper()} {_br(ini)}", f"comparado com {_br(ant)}", _br(ant)
    nome = "DO MÊS" if tipo == "mes" else "DA SEMANA"
    return f"RELATÓRIO {nome} · {_br(ini)} A {_br(ate)}", f"comparado com {_br(ant)} a {_br(ant_fim)}", "anterior"


def _pct(parte, todo):
    return round(100 * parte / todo) if todo else None


def _variacao(agora, antes, c, com_valor=True):
    """'▼ −10 (32%)' na cor do sentido (com a seta, para não depender só da cor); '—' sem base."""
    if antes is None:
        return f'<span style="color:{c["apagado"]}">—</span>'
    d = agora - antes
    if d == 0:
        return f'<span style="color:{c["apagado"]}">= igual</span>'
    cor, seta = (c["verde"], "▲ +") if d > 0 else (c["ambar"], "▼ −")
    pct = _pct(abs(d), antes)
    texto = f"{seta}{abs(d)}" + (f" ({pct}%)" if pct is not None and com_valor else "")
    return f'<span style="color:{cor};font-weight:600;white-space:nowrap">{texto}</span>'


def _barra(pct, cor, c):
    cheio = f'<td width="{pct}%" bgcolor="{cor}" style="height:12px;line-height:12px;font-size:1px">&nbsp;</td>' if pct else ""
    return (f'<table role="presentation" cellpadding="0" cellspacing="0" width="100%"><tr>{cheio}'
            f'<td bgcolor="{c["trilho"]}" style="height:12px;line-height:12px;font-size:1px">&nbsp;</td></tr></table>')


def sem_dados(rel):
    """Agentes sem nenhum dia gravado no Mail Analytics no período."""
    return [a for a, v in (rel.get("por_agente") or {}).items() if not v.get("dias")]


def montar(rel, tema="claro"):
    c = TEMAS.get(tema) or TEMAS["claro"]
    por, ant = rel.get("por_agente") or {}, rel.get("anterior") or {}
    total, total_ant = rel.get("total") or {}, rel.get("total_anterior") or {}
    nd = rel.get("nf_dropbox") if (rel.get("nf_dropbox") or {}).get("disponivel") else None
    faltam = sem_dados(rel)
    completo = not faltam and all(v.get("dias") for v in ant.values())   # só compara Mail Analytics com os dois períodos inteiros
    rotulo, comparado, curto = _periodo(rel)
    nomes = sorted(set(por) | set((nd or {}).get("por_agente", {})), key=lambda a: -(por.get(a, {}).get("recebidos") or 0))

    def nf_de(a):
        return (nd["por_agente"].get(a, {}).get("total", 0) if nd else por.get(a, {}).get("nfs", 0)) or 0
    total_nf = nd["total"] if nd else total.get("nfs", 0)
    linha = f'border-bottom:1px solid {c["linha"]};'

    def titulo(t, s=""):
        extra = f' <span style="font-size:12px;color:{c["apagado"]}">&nbsp;{s}</span>' if s else ""
        return f'<tr><td style="padding:32px 32px 12px"><span style="font-size:17px;font-weight:600;color:{c["texto"]}">{t}</span>{extra}</td></tr>'

    def celula(valor, extra=""):
        return f'<td style="{linha}padding:0 6px{extra}">{valor}</td>'

    colunas = ["PEDIDOS", "RECEBIDOS", "ENVIADOS", "NF EMITIDAS", "% DAS NF", "SUBST./CANC.", "LIGAÇÕES"]   # NF = pasta de cada agente
    linhas = []
    for i, a in enumerate(nomes):
        v = por.get(a, {})
        fundo = f' bgcolor="{c["bloco"]}"' if i % 2 else ""
        tds = [celula(v.get("pedidos", 0))]
        if v.get("dias"):
            tds += [celula(v.get("recebidos", 0)), celula(v.get("enviados", 0))]
        else:
            tds.append(f'<td colspan="2" style="{linha}padding:0 6px;text-align:center;color:{c["apagado"]};font-style:italic">sem dados no Mail Analytics</td>')
        tds.append(celula(nf_de(a) if nd or v.get("dias") else "—"))
        parte = _pct(nf_de(a), total_nf)
        tds.append(celula("—" if parte is None else f"{parte}%"))
        tds += [celula(v.get("subst_canc", 0) if v.get("dias") else "—"), celula(v.get("ligacoes", 0) if v.get("dias") else "—")]
        antes = ((nd["por_agente"].get(a) or {}).get("anterior") if nd else
                 ant.get(a, {}).get("nfs") if v.get("dias") and ant.get(a, {}).get("dias") else None)
        linhas.append(f'<tr{fundo}><td style="{linha}padding:12px 10px;text-align:left;font-weight:600">{e(a)}</td>{"".join(tds)}'
                      f'<td style="{linha}padding:0 10px">{_variacao(nf_de(a), antes, c)}</td></tr>')
    somas = [total.get("pedidos", 0), total.get("recebidos", 0), total.get("enviados", 0), total_nf] + \
            ["100%" if total_nf else "—", total.get("subst_canc", 0), total.get("ligacoes", 0)]
    linhas.append(f'<tr bgcolor="{c["destaque"]}" style="font-weight:700"><td style="padding:12px 10px;text-align:left">Equipe</td>'
                  + "".join(f'<td style="padding:0 6px">{v}</td>' for v in somas) + '<td style="padding:0 10px">&nbsp;</td></tr>')

    estado = (f'<span style="color:{c["verde"]}">●</span> Os {len(por)} agentes com dados' if not faltam else
              f'<span style="color:{c["ambar"]};font-weight:600">▲ Incompleto: o Mail Analytics de {e(", ".join(faltam))} não gravou este período. '
              f'Os totais de e-mails são só dos demais.</span>')

    def cartao(nome, valor, antes, comparavel=True):
        if comparavel and antes:
            d = _pct(abs(valor - antes), antes)
            cor, seta = (c["verde"], "▲") if valor > antes else (c["ambar"], "▼") if valor < antes else (c["apagado"], "＝")
            nota = f'<span style="color:{cor};font-weight:600">{seta} {d}%</span> <span style="color:{c["apagado"]}">eram {antes}</span>'
        else:
            nota = f'<span style="color:{c["apagado"]}">{"incompleto, sem comparação" if not comparavel else "sem período anterior"}</span>'
        return (f'<td width="25%" bgcolor="{c["bloco"]}" style="padding:16px;vertical-align:top"><div style="font-size:12px;color:{c["apagado"]}">{nome}</div>'
                f'<div style="font-size:30px;font-weight:600;line-height:1.3">{valor}</div><div style="font-size:12px">{nota}</div></td>')
    cartoes = [cartao("Pedidos pelo formulário", total.get("pedidos", 0), total_ant.get("pedidos"))]
    cartoes.append(cartao("NF emitidas", nd["total"], nd.get("total_anterior")) if nd else
                   cartao("NF emitidas", total.get("nfs", 0), total_ant.get("nfs"), completo))
    cartoes += [cartao("E-mails recebidos", total.get("recebidos", 0), total_ant.get("recebidos"), completo),
                cartao("E-mails enviados", total.get("enviados", 0), total_ant.get("enviados"), completo)]

    partes = sorted(((a, _pct(nf_de(a), total_nf) or 0, nf_de(a)) for a in nomes), key=lambda x: -x[2])
    maior = max((p[2] for p in partes), default=0)
    barras = "".join(
        f'<tr><td width="100" style="padding:7px 0;font-weight:{700 if n and n == maior else 400}">{e(a)}</td><td style="padding:7px 0">'
        f'{_barra(p, c["cheio"] if n and n == maior else c["fraco"], c)}</td><td width="120" style="text-align:right;white-space:nowrap"><b>{p}%</b> '
        f'<span style="color:{c["apagado"]}">· {n} NF</span></td></tr>' for a, p, n in partes)

    taxas = []
    for nome, parte, todo in (("E-mails enviados para cada 100 recebidos", total.get("enviados", 0), total.get("recebidos", 0)),
                              ("NF emitidas para cada 100 e-mails recebidos", 0 if faltam else total_nf, 0 if faltam else total.get("recebidos", 0)),
                              ("NF substituídas ou canceladas", total.get("subst_canc", 0), total_nf)):
        p = _pct(parte, todo)
        taxas.append(f'<tr><td width="300" style="padding:8px 0">{nome}</td><td style="padding:8px 0">{_barra(min(100, p or 0), c["cheio"], c)}</td>'
                     f'<td width="130" style="text-align:right;white-space:nowrap"><b>{"—" if p is None else f"{p}%"}</b> '
                     f'<span style="color:{c["apagado"]}">· {parte} de {todo}</span></td></tr>')
    taxas.append(f'<tr><td style="padding:8px 0">Ligações no período</td><td></td><td style="text-align:right;white-space:nowrap"><b>{total.get("ligacoes", 0)}</b> '
                 f'{_variacao(total.get("ligacoes", 0), total_ant.get("ligacoes") if completo else None, c, False) if completo else ""}</td></tr>')

    hoteis = sorted(rel.get("hoteis_todos") or [], key=lambda h: -(h.get("recebidos") or 0))[:HOTEIS_NO_EMAIL]
    linhas_h = "".join(
        f'<tr><td style="{linha}padding:11px 10px;text-align:left;font-weight:600">{e(str(h.get("hotel", "")))}</td>'
        f'<td style="{linha}padding:0 10px;text-align:left">{e(str(h.get("agente", "")))}</td><td style="{linha}padding:0 10px">{h.get("recebidos", 0)}</td>'
        f'<td style="{linha}padding:0 10px">{_pct(h.get("recebidos", 0), total.get("recebidos", 0)) or 0}%</td>' + ("" if nd else f'<td style="{linha}padding:0 10px">{h.get("nfs", 0)}</td>') + '</tr>'
        for h in hoteis)
    tabela_hoteis = "" if not hoteis else (
        titulo("Hotéis com mais movimento")
        + f'<tr><td style="padding:0 32px"><table cellpadding="0" cellspacing="0" width="100%" style="border-collapse:collapse;font-size:13px;text-align:right;color:{c["texto"]}">'
        f'<tr bgcolor="{c["bloco"]}" style="font-size:11px;font-weight:700;color:{c["apagado"]}"><td style="padding:10px;text-align:left">HOTEL</td>'
        f'<td style="padding:10px;text-align:left">AGENTE</td><td style="padding:10px">E-MAILS</td><td style="padding:10px">% DO TOTAL</td>' + ("" if nd else '<td style="padding:10px">NF</td>') + '</tr>'
        f'{linhas_h}</table></td></tr>')

    fonte = ('NF emitidas: notas salvas na pasta de cada agente. E-mails, ligações e substituições: Mail Analytics.' if nd
             else "Números do Mail Analytics e do Painel.")
    cab = "".join(f'<td style="padding:10px 6px">{t}</td>' for t in colunas)
    return (
        '<meta charset="utf-8">'
        f'<table role="presentation" cellpadding="0" cellspacing="0" width="100%" bgcolor="{c["fora"]}" style="min-width:760px;font-family:\'Segoe UI\',Arial,sans-serif;color:{c["texto"]}">'
        f'<tr><td style="padding:20px"><table role="presentation" cellpadding="0" cellspacing="0" width="100%" bgcolor="{c["cartao"]}" style="color:{c["texto"]}">'
        f'<tr><td style="padding:28px 32px 8px"><div style="font-size:12px;font-weight:700;letter-spacing:1px;color:{c["verde"]}">{rotulo}</div>'
        f'<h2 style="margin:6px 0 0;font-size:24px;font-weight:600;color:{c["texto"]}">Quanto cada agente fez?</h2>'
        f'<div style="font-size:13px;color:{c["apagado"]};margin-top:4px">{estado}</div></td></tr>'
        f'<tr><td style="padding:16px 32px 0"><table cellpadding="0" cellspacing="0" width="100%" style="border-collapse:collapse;font-size:13px;text-align:right;color:{c["texto"]}">'
        f'<tr bgcolor="{c["bloco"]}" style="font-size:11px;font-weight:700;color:{c["apagado"]}"><td style="padding:10px;text-align:left">AGENTE</td>{cab}'
        f'<td style="padding:10px">NF X {curto.upper()}</td></tr>{"".join(linhas)}</table></td></tr>'
        + titulo("O período em números", comparado)
        + f'<tr><td style="padding:0 24px"><table role="presentation" cellpadding="0" cellspacing="8" width="100%" style="color:{c["texto"]}"><tr>{"".join(cartoes)}</tr></table></td></tr>'
        + titulo("Parte de cada um nas NF", "notas salvas na pasta de cada agente" if nd else "")
        + f'<tr><td style="padding:0 32px"><table role="presentation" cellpadding="0" cellspacing="0" width="100%" style="font-size:13px;color:{c["texto"]}">{barras}</table></td></tr>'
        + titulo("Em porcentagem")
        + f'<tr><td style="padding:0 32px"><table role="presentation" cellpadding="0" cellspacing="0" width="100%" style="font-size:13px;color:{c["texto"]}">{"".join(taxas)}</table></td></tr>'
        + tabela_hoteis
        + f'<tr><td style="padding:24px 32px 28px;font-size:12px;color:{c["apagado"]}">{fonte}<br>Enviado pelo Painel Fiscal.</td></tr></table></td></tr></table>')
