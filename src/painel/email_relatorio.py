"""O e-mail gráfico do relatório da Gerência, nas versões clara e escura (formato aprovado pelo João em 03/12/2026; refeito em 07/12/2026).

Ordem do e-mail (pedido do João, 07/12/2026): o resumo do dia em 5 cartões; o hora a hora (pedidos e NF por hora, com o pico); os
pontos de atenção, comparando com o mesmo dia da semana passada em linguagem simples, mais um check-up automático; e por último a
tabela por agente com o total da equipe.

Só tabelas e estilo na própria marca, com bgcolor e width: é o que o Outlook entende. Entra o relatório já montado
(relatorio_semana.montar + nf_dropbox + por_hora); sai o HTML. Agente sem dia gravado no Mail Analytics aparece como "sem dados"
(nunca como zero) e, faltando alguém, os números do Mail Analytics não são comparados com o período anterior.
Nada aqui envia e-mail: o envio é do botão "Enviar relatório" (ou do automático, se estiver ligado).

Novas regras de atenção: acrescente uma em `pontos_de_atencao` (uma entrada na lista, com nível, título, detalhe e a regra em palavras).
"""
import datetime
import html

TEMAS = {
    "claro": {"fora": "#eef0e8", "cartao": "#fcfaf4", "bloco": "#f2efe4", "texto": "#1a1c19", "apagado": "#545b52", "linha": "#e3e0d3",
              "verde": "#0b6c5f", "cheio": "#14917f", "fraco": "#8cbfb5", "trilho": "#e7e3d4", "ambar": "#7a4f00", "destaque": "#dcefe8",
              "ambar_fundo": "#fff1d2", "ambar_borda": "#e0a82e", "verm": "#a3211b", "verm_fundo": "#fdebe8", "serie2": "#a45a00", "serie3": "#4a5fa0", "botao": "#ffffff"},
    "escuro": {"fora": "#0d1410", "cartao": "#17201a", "bloco": "#222d26", "texto": "#f3efe4", "apagado": "#aeb3a6", "linha": "#323d36",
               "verde": "#86dcb0", "cheio": "#2fb38f", "fraco": "#2c6f5b", "trilho": "#2c3831", "ambar": "#f2c76b", "destaque": "#1f3a2f",
               "ambar_fundo": "#2e2610", "ambar_borda": "#8a6a1d", "verm": "#ff9f94", "verm_fundo": "#33191a", "serie2": "#f2c76b", "serie3": "#9db4ff", "botao": "#06281d"},
}
DIAS = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]
LIMITE_VERMELHO, LIMITE_AMBAR = 50, 20      # variação (%) contra o período anterior: a partir daqui vira ponto vermelho ou âmbar
HORAS_MINIMAS = (8, 18)                     # o hora a hora mostra pelo menos das 08h às 18h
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


def _textos(rel, hoje):
    """Palavras do período em linguagem simples: 'Ontem', 'sexta passada', 'Como foi o dia de ontem?'."""
    t = _textos_base(rel, hoje)
    fem = t["antes"].endswith("passada") or t["antes"].startswith("semana")
    t["contra"] = f'{"a" if fem else "o"} {t["antes"]}'                       # a sexta passada / o fim de semana anterior
    t["agora_min"] = t["agora"].lower() if t["agora"] in ("Ontem", "Hoje") else t["agora"]   # ontem / Sex 04/12
    return t


def _textos_base(rel, hoje):
    tipo, ini = rel.get("tipo"), rel.get("ini", "")
    if rel.get("bloco"):
        return {"agora": "Fim de semana", "antes": "fim de semana anterior", "titulo": "Como foi o fim de semana?", "quando": "do fim de semana"}
    if tipo == "dia" and ini:
        dia = datetime.date.fromisoformat(ini)
        ontem = (hoje - dia).days == 1
        agora = "Ontem" if ontem else "Hoje" if dia == hoje else f"{DIAS[dia.weekday()][:3].capitalize()} {_br(ini)}"
        antes = "dia anterior"
        try:
            if (dia - datetime.date.fromisoformat(rel.get("ini_anterior", ""))).days == 7:
                antes = f"{DIAS[dia.weekday()]} passad{'o' if dia.weekday() >= 5 else 'a'}"   # sexta passada, sábado passado
        except ValueError:
            pass
        return {"agora": agora, "antes": antes, "titulo": "Como foi o dia de ontem?" if ontem else "Como foi o dia?",
                "quando": "de ontem" if ontem else "do dia"}
    if tipo == "mes":
        return {"agora": "Este mês", "antes": "mês anterior", "titulo": "Como foi o mês?", "quando": "do mês"}
    return {"agora": "Esta semana", "antes": "semana anterior", "titulo": "Como foi a semana?", "quando": "da semana"}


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


def _barra(pct, cor, c, altura=12):
    pct = max(1, min(100, pct)) if pct else 0
    cheio = f'<td width="{pct}%" bgcolor="{cor}" style="height:{altura}px;line-height:{altura}px;font-size:1px">&nbsp;</td>' if pct else ""
    return (f'<table role="presentation" cellpadding="0" cellspacing="0" width="100%"><tr>{cheio}'
            f'<td bgcolor="{c["trilho"]}" style="height:{altura}px;line-height:{altura}px;font-size:1px">&nbsp;</td></tr></table>')


def sem_dados(rel):
    """Agentes sem nenhum dia gravado no Mail Analytics no período."""
    return [a for a, v in (rel.get("por_agente") or {}).items() if not v.get("dias")]


def _nf_agentes(rel):
    """{agente: (NF no período, NF no anterior ou None)}: das pastas do Dropbox; sem elas, do Mail Analytics (só com os dois períodos inteiros)."""
    nd = rel.get("nf_dropbox") if (rel.get("nf_dropbox") or {}).get("disponivel") else None
    por, ant = rel.get("por_agente") or {}, rel.get("anterior") or {}
    if nd:
        return {a: (v.get("total", 0) or 0, v.get("anterior")) for a, v in nd.get("por_agente", {}).items()}
    return {a: (v.get("nfs", 0) or 0, ant.get(a, {}).get("nfs") if v.get("dias") and ant.get(a, {}).get("dias") else None) for a, v in por.items()}


def _porque_sem(rel, t):
    """Por que o número do Mail Analytics não é comparado: quem não gravou o dia de agora ou o anterior."""
    faltam = sem_dados(rel)
    antes = [a for a, v in (rel.get("anterior") or {}).items() if not v.get("dias")]
    if faltam:
        return f"sem comparação: falta o Mail Analytics de {', '.join(faltam)}"
    return f"sem comparação: falta {t['antes']} de {', '.join(antes)}" if antes else "sem comparação"


def _completo(rel):
    return not sem_dados(rel) and all(v.get("dias") for v in (rel.get("anterior") or {}).values())


def indicadores(rel):
    """Os números do dia, cada um com o do período anterior (None = não dá para comparar)."""
    total, tant = rel.get("total") or {}, rel.get("total_anterior") or {}
    nd = rel.get("nf_dropbox") if (rel.get("nf_dropbox") or {}).get("disponivel") else None
    completo = _completo(rel)

    def ma(chave):   # número do Mail Analytics: só compara com os dois períodos inteiros
        return tant.get(chave) if completo and chave in tant else None
    nf, nf_ant = (nd["total"], nd.get("total_anterior")) if nd else (total.get("nfs", 0), ma("nfs"))
    return [
        {"k": "ped", "nome": "Pedidos pelo formulário", "v": total.get("pedidos", 0), "a": tant.get("pedidos")},
        {"k": "env", "nome": "E-mails enviados", "v": total.get("enviados", 0), "a": ma("enviados")},
        {"k": "nf", "nome": "NF emitidas", "v": nf, "a": nf_ant},
        {"k": "lig", "nome": "Ligações", "v": total.get("ligacoes", 0), "a": ma("ligacoes")},
        {"k": "sub", "nome": "Substituições ou cancelamentos", "v": total.get("subst_canc", 0), "a": ma("subst_canc")},
        {"k": "rec", "nome": "E-mails recebidos", "v": total.get("recebidos", 0), "a": ma("recebidos")},
    ]


def _variacao_pct(i):
    v, a = i["v"], i["a"]
    if a is None or v == a:
        return 0
    return round(100 * abs(v - a) / a) if a else 100


def nivel(i):
    """'verm' (olhar agora), 'amb' (ficar de olho), 'ok' ou 'sem' (sem com o que comparar)."""
    if i["a"] is None:
        return "sem"
    if i["k"] == "sub":   # qualquer substituição ou cancelamento merece um olhar; nenhum é bom sinal
        return "ok" if i["v"] == 0 else "amb"
    p = _variacao_pct(i)
    return "verm" if p >= LIMITE_VERMELHO else "amb" if p >= LIMITE_AMBAR else "ok"


def _vezes(x):
    return f"{x:.1f}".replace(".", ",").replace(",0", "")


def veredito(i):
    """A comparação em palavras simples: '▲ 10,7 vezes mais', '▼ Caiu 51%', '＝ Igual'."""
    v, a = i["v"], i["a"]
    if a is None:
        return "sem comparação"
    if v == a:
        return "＝ Igual"
    if i["k"] == "sub" and v == 0:
        return "Nenhuma"
    if a == 0:
        return f"▲ +{v}"
    if v == 0:
        return "▼ Zerou"
    if v > a and v / a >= 2:
        return f"▲ {_vezes(v / a)} vezes mais"
    p = round(100 * abs(v - a) / a)
    return f"▲ Subiu {p}%" if v > a else f"▼ Caiu {p}%"


def _quem(por, campo, quantos=3):
    itens = sorted(((a, v.get(campo, 0)) for a, v in por.items() if v.get(campo)), key=lambda x: -x[1])[:quantos]
    return ", ".join(f"{a} {n}" for a, n in itens)


def pontos_de_atencao(rel, hoje=None):
    """O check-up para começar o dia: lista de {"nivel", "titulo", "detalhe", "regra"}, do mais urgente ao menos.
    Cada regra é um bloco abaixo; para ensinar uma nova, acrescente um bloco que faça `pontos.append(...)`."""
    t = _textos(rel, hoje or datetime.date.today())
    por, pontos = rel.get("por_agente") or {}, []
    faltam = sem_dados(rel)
    if faltam:
        pontos.append({"nivel": "verm", "titulo": f"Mail Analytics sem dados de {', '.join(faltam)}",
                       "detalhe": "Os totais de e-mails e ligações são só dos demais e não são comparados.", "regra": "Regra: agente sem os dados do Mail Analytics"})
    itens = indicadores(rel)
    for i in sorted((x for x in itens if nivel(x) in ("verm", "amb")), key=lambda x: (nivel(x) != "verm", -_variacao_pct(x))):
        if i["k"] == "sub":
            continue   # tem regra própria, mais abaixo
        detalhe = ""
        if i["k"] == "lig":
            detalhe = ("Quem atendeu: " + _quem(por, "ligacoes") + ".") if _quem(por, "ligacoes") else ""
        elif i["k"] == "nf":
            quedas = sorted(((a, v, ant) for a, (v, ant) in _nf_agentes(rel).items() if ant is not None and v < ant), key=lambda x: x[1] - x[2])
            if quedas:
                a, v, ant = quedas[0]
                detalhe = f"A maior queda foi a de {a}: {v} NF contra {ant}."
        pontos.append({"nivel": nivel(i), "titulo": f'{i["nome"]}: {i["v"]} ({i["a"]} na {t["antes"]})', "detalhe": detalhe,
                       "regra": "Regra: variação de 50% ou mais" if nivel(i) == "verm" else "Regra: variação de 20% a 49%"})
    for a, (v, ant) in sorted(_nf_agentes(rel).items()):   # tinha NF no período anterior e hoje ficou sem
        if ant and v == 0 and (por.get(a, {}).get("pedidos") or 0) > 0:
            pontos.append({"nivel": "amb", "titulo": f"{a} ficou sem NF ({ant} na {t['antes']})", "detalhe": f"{por[a]['pedidos']} pedidos pelo formulário.",
                           "regra": "Regra: agente que tinha NF e ficou sem"})
    sub = next((x for x in itens if x["k"] == "sub"), None)
    if sub:
        if sub["v"]:
            quem = _quem(por, "subst_canc")
            pontos.append({"nivel": "amb", "titulo": f'Substituições ou cancelamentos: {sub["v"]}', "detalhe": ("Quem: " + quem + ".") if quem else "",
                           "regra": "Regra: toda substituição ou cancelamento aparece aqui"})
        elif sub["a"] is not None:
            pontos.append({"nivel": "ok", "titulo": "Substituições e cancelamentos: nenhum", "detalhe": f'Na {t["antes"]} foram {sub["a"]}.' if sub["a"] else "",
                           "regra": "Regra: toda substituição ou cancelamento aparece aqui"})
    return pontos


def _horas(por_hora):
    """-> (primeira, última) hora mostrada, ou None sem nenhuma série com dado."""
    series = {k: v for k, v in (por_hora or {}).items() if v and any(v)}
    if not series:
        return None
    usadas = [h for v in series.values() for h, n in enumerate(v) if n]
    return min(HORAS_MINIMAS[0], min(usadas)), max(HORAS_MINIMAS[1], max(usadas))


def montar(rel, tema="claro", hoje=None):
    c = TEMAS.get(tema) or TEMAS["claro"]
    hoje = hoje or datetime.date.today()
    por, ant = rel.get("por_agente") or {}, rel.get("anterior") or {}
    total = rel.get("total") or {}
    nd = rel.get("nf_dropbox") if (rel.get("nf_dropbox") or {}).get("disponivel") else None
    faltam = sem_dados(rel)
    rotulo, comparado, curto = _periodo(rel)
    t = _textos(rel, hoje)
    nomes = sorted(set(por) | set((nd or {}).get("por_agente", {})), key=lambda a: -(por.get(a, {}).get("recebidos") or 0))

    def nf_de(a):
        return (nd["por_agente"].get(a, {}).get("total", 0) if nd else por.get(a, {}).get("nfs", 0)) or 0
    total_nf = nd["total"] if nd else total.get("nfs", 0)
    linha = f'border-bottom:1px solid {c["linha"]};'
    tab = "font-variant-numeric:tabular-nums;"
    horas = _horas(rel.get("por_hora"))

    def secao(id_, titulo, sub=""):
        extra = f' <span style="font-size:12px;color:{c["apagado"]}">&nbsp;{sub}</span>' if sub else ""
        return (f'<tr><td id="{id_}" style="padding:34px 32px 12px"><span style="font-size:18px;font-weight:600;color:{c["texto"]}">{titulo}</span>{extra}</td></tr>')

    def celula(valor, extra=""):
        return f'<td style="{linha}padding:0 6px;{tab}{extra}">{valor}</td>'

    # ---- cabeçalho, conferência e atalhos
    conferidos = len(por) - len(faltam)
    estado = (f'<span style="color:{c["verde"]}">●</span> Lido automaticamente do Mail Analytics e das pastas do Dropbox' if not faltam else
              f'<span style="color:{c["ambar"]};font-weight:600">▲ Incompleto: o Mail Analytics de {e(", ".join(faltam))} não gravou este período.</span>')
    barra_conf = _barra(round(100 * conferidos / len(por)) if por else 0, c["cheio"], c)
    cab = (f'<tr><td id="topo" style="padding:30px 32px 6px"><div style="font-size:12px;font-weight:700;letter-spacing:1px;color:{c["verde"]}">{rotulo}</div>'
           f'<h2 style="margin:6px 0 0;font-size:26px;font-weight:600;color:{c["texto"]}">{t["titulo"]}</h2></td></tr>'
           f'<tr><td style="padding:6px 32px 4px"><table role="presentation" cellpadding="0" cellspacing="0" width="100%"><tr>'
           f'<td style="font-size:12.5px;color:{c["apagado"]};padding:4px 0">{estado}</td>'
           f'<td align="right" style="font-size:12.5px;color:{c["apagado"]};white-space:nowrap">{conferidos} de {len(por)} agentes conferidos</td>'
           f'<td width="90" style="padding-left:8px">{barra_conf}</td></tr></table></td></tr>'
           )

    # ---- os 5 cartões do dia
    itens = {i["k"]: i for i in indicadores(rel)}

    def cartao(i, nome=None):
        v, a, nv = i["v"], i["a"], nivel(i)
        if a is None:
            nota = f'<span style="color:{c["apagado"]}">{_porque_sem(rel, t) if i["k"] != "ped" else "sem período anterior"}</span>'
        elif v == a:
            nota = f'<span style="color:{c["apagado"]};font-weight:600">＝ igual</span> <span style="color:{c["apagado"]}">eram {a}</span>'
        else:
            bom = (v > a) != (i["k"] == "sub")
            cor = c["verde"] if bom else c["ambar"]
            mudou = f"{_pct(abs(v - a), a)}%" if a else f"+{v}"
            nota = f'<span style="color:{cor};font-weight:600">{"▲" if v > a else "▼"} {mudou}</span> <span style="color:{c["apagado"]}">eram {a}</span>'
        destaque = nv in ("verm", "amb")
        fundo = c["ambar_fundo"] if destaque else c["bloco"]
        borda = f"border:1px solid {c['ambar_borda']};" if destaque else ""
        return (f'<td width="20%" valign="top" bgcolor="{fundo}" style="padding:16px;{borda}"><div style="font-size:12.5px;color:{c["apagado"]};height:34px;line-height:1.3">{nome or i["nome"]}</div>'
                f'<div style="font-size:36px;font-weight:600;line-height:1.2;{tab}">{i["v"]}</div><div style="font-size:12px">{nota}</div></td>')
    resumo = (f'<tr><td id="s-res" style="padding:30px 32px 12px"><span style="font-size:18px;font-weight:600;color:{c["texto"]}">O dia em números</span>'
              f' <span style="font-size:12px;color:{c["apagado"]}">&nbsp;comparado com {t["contra"]}</span></td></tr>'
              f'<tr><td style="padding:0 24px"><table role="presentation" cellpadding="0" cellspacing="8" width="100%" style="color:{c["texto"]}"><tr>'
              + "".join(cartao(itens[k]) for k in ("ped", "env", "nf", "lig", "sub")) + '</tr></table></td></tr>')
    if not any(rel.get(k) for k in ("total", "por_agente")):
        resumo = ""

    # ---- hora a hora
    hora_a_hora = ""
    if horas:
        ini_h, fim_h = horas
        ph = {k: v for k, v in rel["por_hora"].items() if v and any(v)}
        cores = {"pedidos": c["cheio"], "recebidos": c["serie3"], "enviados": c["fraco"], "nf": c["serie2"]}
        nomes_serie = {"pedidos": "Pedidos pelo formulário", "recebidos": "E-mails recebidos", "enviados": "E-mails enviados", "nf": "NF no Dropbox"}
        ordem = [k for k in ("pedidos", "recebidos", "enviados", "nf") if k in ph]
        largura = 10 if len(ordem) <= 2 else 8 if len(ordem) == 3 else 6
        alto = max(max(ph[k][ini_h:fim_h + 1]) for k in ordem) or 1
        movimento = {h: sum(ph[k][h] for k in ordem) for h in range(ini_h, fim_h + 1)}   # tudo o que aconteceu naquela hora
        pico = max(movimento, key=lambda h: (movimento[h], -h))
        calmo = min(range(HORAS_MINIMAS[0], HORAS_MINIMAS[1] + 1), key=lambda h: (movimento.get(h, 0), h))

        def barrinha(valor, cor):
            return (f'<td valign="bottom" style="padding:0 1px"><table role="presentation" cellpadding="0" cellspacing="0"><tr>'
                    f'<td width="{largura}" height="{max(2, round(100 * valor / alto))}" bgcolor="{cor}" style="font-size:1px;line-height:1px">&nbsp;</td></tr></table></td>')
        colunas_h = "".join(
            '<td align="center" valign="bottom" height="116"><table role="presentation" cellpadding="0" cellspacing="0" align="center"><tr>'
            + "".join(barrinha(ph[k][h], cores[k]) for k in ordem) + '</tr></table></td>' for h in range(ini_h, fim_h + 1))
        rotulos_h = "".join(
            f'<td align="center" style="padding:6px 0;border-top:1px solid {c["linha"]};font-size:11px;color:{c["texto"] if h == pico else c["apagado"]};'
            f'font-weight:{700 if h == pico else 400}">{h:02d}h{"<br>pico" if h == pico else ""}</td>' for h in range(ini_h, fim_h + 1))
        legenda = "".join(f'<td style="padding-right:16px"><span style="color:{cores[k]}">■</span> {nomes_serie[k]}</td>' for k in ordem)
        def quantos(k, hora):
            n = ph[k][hora]
            if k == "nf":
                return f"{n} NF"
            if k == "pedidos":
                return f'{n} pedido{"" if n == 1 else "s"}'
            return f'{n} e-mail{"" if n == 1 else "s"} {"recebido" if k == "recebidos" else "enviado"}{"" if n == 1 else "s"}'
        def junta(hora):
            partes = [quantos(k, hora) for k in ordem]
            return ", ".join(partes[:-1]) + " e " + partes[-1] if len(partes) > 1 else partes[0]
        pico_txt, calmo_txt = junta(pico), junta(calmo)
        sem_hora = rel.get("por_hora_sem") or []
        aviso_hora = (f'<tr><td style="padding:8px 32px 0;font-size:12px;color:{c["ambar"]}">Faltou a contagem de e-mails por hora de {e(", ".join(sem_hora))} '
                      f'(o PC não contou o dia); esses e-mails não estão nas barras.</td></tr>') if sem_hora else ""
        titulo_h = "Pedidos, e-mails e NF por hora" if ("recebidos" in ph or "enviados" in ph) else "Pedidos e NF por hora"
        hora_a_hora = (
            secao("s-hora", titulo_h, "somando sábado e domingo" if rel.get("bloco") else "")
            + f'<tr><td style="padding:0 32px"><table role="presentation" cellpadding="0" cellspacing="0" width="100%" style="color:{c["texto"]}"><tr>{colunas_h}</tr><tr>{rotulos_h}</tr></table>'
            f'<table role="presentation" cellpadding="0" cellspacing="0" style="font-size:12px;color:{c["apagado"]};margin-top:8px"><tr>{legenda}</tr></table></td></tr>'
            f'<tr><td style="padding:12px 32px 0"><table role="presentation" cellpadding="0" cellspacing="0" width="100%"><tr><td bgcolor="{c["destaque"]}" style="padding:12px 16px;font-size:13.5px;color:{c["texto"]}">'
            f'<b>Pico às {pico:02d}h:</b> {pico_txt}. <b>Mais calmo às {calmo:02d}h:</b> {calmo_txt}.</td></tr></table></td></tr>' + aviso_hora)

    # ---- pontos de atenção
    cores_n = {"verm": c["verm"], "amb": c["ambar"], "ok": c["verde"], "sem": c["apagado"]}
    fundos_n = {"verm": c["verm_fundo"], "amb": c["ambar_fundo"], "ok": c["bloco"], "sem": c["bloco"]}
    textos_n = {"verm": "● Olhar agora", "amb": "● Ficar de olho", "ok": "✓ Normal", "sem": "Sem comparação"}
    ordem_n = {"verm": 0, "amb": 1, "ok": 2, "sem": 3}
    comparaveis = sorted((i for i in itens.values()), key=lambda i: (ordem_n[nivel(i)], list(itens).index(i["k"])))
    linhas_c = []
    for i in comparaveis:
        nv = nivel(i)
        mx = max(i["v"], i["a"] or 0, 1)
        if i["a"] is None:
            barras = f'<div style="font-size:12px;color:{c["apagado"]}">{i["v"]} agora; {_porque_sem(rel, t)}.</div>'
        else:
            barras = (f'<table role="presentation" cellpadding="0" cellspacing="0" width="100%" style="font-size:12px;color:{c["apagado"]}">'
                      f'<tr><td width="92">{t["agora"]}</td><td>{_barra(round(100 * i["v"] / mx), c["cheio"], c, 10)}</td><td width="44" align="right" style="color:{c["texto"]};font-weight:700;{tab}">{i["v"]}</td></tr>'
                      f'<tr><td height="5" colspan="3" style="font-size:1px;line-height:1px">&nbsp;</td></tr>'
                      f'<tr><td>{t["antes"].capitalize()}</td><td>{_barra(round(100 * i["a"] / mx), c["fraco"], c, 10)}</td><td align="right" style="{tab}">{i["a"]}</td></tr></table>')
        linhas_c.append(
            f'<tr><td bgcolor="{fundos_n[nv]}" style="border-left:6px solid {cores_n[nv]};padding:14px 16px"><table role="presentation" cellpadding="0" cellspacing="0" width="100%"><tr>'
            f'<td width="190" valign="middle"><div style="font-size:15px;font-weight:700;color:{c["texto"]}">{i["nome"]}</div>'
            f'<div style="font-size:12px;font-weight:700;color:{cores_n[nv]};padding-top:2px">{textos_n[nv]}</div></td>'
            f'<td valign="middle" style="padding:0 14px">{barras}</td>'
            f'<td width="170" align="right" valign="middle" style="font-size:15px;font-weight:700;color:{cores_n[nv]}">{veredito(i)}</td></tr></table></td></tr>')
    cheque = pontos_de_atencao(rel, hoje)
    simbolo = {"verm": ("☐", c["verm"]), "amb": ("☐", c["ambar"]), "ok": ("✓", c["verde"])}
    itens_cheque = "".join(
        f'<tr><td width="34" valign="top" style="padding:10px 0;{linha}font-size:18px;font-weight:700;color:{simbolo[p["nivel"]][1]}">{simbolo[p["nivel"]][0]}</td>'
        f'<td style="padding:10px 0;{linha}color:{c["texto"]};font-size:13.5px"><b>{e(p["titulo"])}</b>'
        + (f'<br><span style="color:{c["apagado"]}">{e(p["detalhe"])}</span>' if p["detalhe"] else "")
        + f'<br><span style="font-size:11px;color:{c["apagado"]};letter-spacing:.3px">{e(p["regra"])}</span></td></tr>' for p in cheque)
    atencao = (
        secao("s-atn", "Pontos de atenção", f'{t["agora_min"]} contra {t["contra"]}')
        + f'<tr><td style="padding:0 32px 10px;font-size:13.5px;color:{c["apagado"]}">Para ler: a barra de cima é <b style="color:{c["texto"]}">{t["agora_min"]}</b> '
          f'e a de baixo é a <b style="color:{c["texto"]}">{t["antes"]}</b>. Quanto maior a diferença entre as duas, mais atenção.</td></tr>'
        + f'<tr><td style="padding:0 24px"><table role="presentation" cellpadding="0" cellspacing="6" width="100%">{"".join(linhas_c)}</table></td></tr>'
        + f'<tr><td style="padding:22px 32px 6px"><span style="font-size:15px;font-weight:700;color:{c["texto"]}">Para começar o dia</span>'
          f' <span style="font-size:12px;color:{c["apagado"]}">&nbsp;check-up automático</span></td></tr>'
        + (f'<tr><td style="padding:0 32px"><table role="presentation" cellpadding="0" cellspacing="0" width="100%">{itens_cheque}'
           f'<tr><td colspan="2" style="padding:12px 0;font-size:12.5px;color:{c["apagado"]}">＋ Novas regras de atenção entram aqui, uma linha para cada.</td></tr></table></td></tr>' if cheque else
           f'<tr><td style="padding:0 32px;font-size:13px;color:{c["apagado"]}">Nada para olhar com os números deste período.</td></tr>'))
    if not itens["ped"]["v"] and not total and not por:
        atencao = ""

    # ---- tabela por agente e total da equipe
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
        linhas.append(f'<tr{fundo}><td style="{linha}padding:13px 10px;text-align:left;font-weight:600">{e(a)}</td>{"".join(tds)}'
                      f'<td style="{linha}padding:0 10px">{_variacao(nf_de(a), antes, c)}</td></tr>')
    somas = [total.get("pedidos", 0), total.get("recebidos", 0), total.get("enviados", 0), total_nf] + \
            ["100%" if total_nf else "—", total.get("subst_canc", 0), total.get("ligacoes", 0)]
    linhas.append(f'<tr bgcolor="{c["destaque"]}" style="font-weight:700"><td style="padding:14px 10px;text-align:left">Equipe</td>'
                  + "".join(f'<td style="padding:0 6px;{tab}">{v}</td>' for v in somas) + '<td style="padding:0 10px">&nbsp;</td></tr>')
    cabecalho = "".join(f'<td style="padding:10px 6px">{x}</td>' for x in colunas)
    tabela = (secao("s-ag", "Quanto cada agente fez", f'tudo {t["quando"]}, separado por pessoa')
              + f'<tr><td style="padding:0 24px"><table cellpadding="0" cellspacing="0" width="100%" style="border-collapse:collapse;font-size:13px;text-align:right;color:{c["texto"]}">'
              f'<tr bgcolor="{c["bloco"]}" style="font-size:11px;font-weight:700;color:{c["apagado"]}"><td style="padding:10px;text-align:left">AGENTE</td>{cabecalho}'
              f'<td style="padding:10px">NF X {t["antes"].upper()}</td></tr>{"".join(linhas)}</table></td></tr>')

    fonte = ('NF emitidas: notas salvas na pasta de cada agente. Pedidos: formulário. E-mails, ligações e substituições: Mail Analytics.' if nd
             else "Números do Mail Analytics e do Painel.")
    return (
        '<meta charset="utf-8">'
        f'<table role="presentation" cellpadding="0" cellspacing="0" width="100%" bgcolor="{c["fora"]}" style="min-width:780px;font-family:\'Segoe UI\',Arial,sans-serif;color:{c["texto"]}">'
        f'<tr><td style="padding:20px"><table role="presentation" cellpadding="0" cellspacing="0" width="100%" bgcolor="{c["cartao"]}" style="color:{c["texto"]}">'
        + cab + resumo + hora_a_hora + atencao + tabela
        + f'<tr><td style="padding:28px 32px 28px;font-size:12px;color:{c["apagado"]}">{fonte}<br>Enviado pelo Painel Fiscal.</td></tr></table></td></tr></table>')
