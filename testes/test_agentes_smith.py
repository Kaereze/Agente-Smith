"""Aba Agentes do Smith (28/10/2026): estado ao vivo só com sinal real, rota só do administrador e mapa completo."""
import datetime
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from painel import agentes_smith
import app_servidor
from codigo_fonte import fonte_servidor, modulos

RAIZ = Path(__file__).resolve().parents[1]
AGORA = datetime.datetime(2026, 10, 28, 14, 0, 0)


def _pc(agente, online=True, **extra):
    base = {"pc": "PC-" + agente.upper(), "agente": agente, "online": online, "visto": "2026-10-28T13:59:30", "outlook": "aberto",
            "versao": "'2026.10.28.1", "papel": "conferente", "conferencia": "2026-10-28T13:58:00", "conferencia_resumo": "2 NF · 0 tratativa",
            "conferencia_atrasada": False, "rede": "192.168.0.10:8766", "saude": {"saida": 0}}
    base.update(extra)
    return base


def _est(res, agente_id, quem):
    return next(x for x in res["agentes"][agente_id] if x["pc"] == quem)


def test_pc_ligado_e_em_dia():
    res = agentes_smith.estado([_pc("Clara"), _pc("João", papel="principal")], AGORA)
    assert res["pcs_total"] == 2 and res["pcs_ligados"] == 2
    for id_agente in ("app_servidor", "rede_pcs", "saude", "atualizador", "outlook_vivo", "conferente", "rede_local"):
        assert _est(res, id_agente, "Clara")["est"] == "ok", id_agente


def test_pc_desligado_aparece_como_desligado_e_nao_como_defeito():
    res = agentes_smith.estado([_pc("Clara", online=False, visto="2026-10-28T12:40:00"), _pc("João")], AGORA)
    assert res["pcs_ligados"] == 1
    assert _est(res, "conferente", "Clara") == {"pc": "Clara", "est": "desligado", "texto": "PC sem sinal desde as 12:40."}
    assert _est(res, "conferente", "João")["est"] == "ok"


def test_pc_sem_horario_nao_escreve_ponto_de_interrogacao():
    texto = _est(agentes_smith.estado([_pc("Clara", online=False, visto="")], AGORA), "saude", "Clara")["texto"]
    assert texto == "PC sem sinal." and "?" not in texto


def test_versao_diferente_pede_atencao_so_de_quem_esta_atras():
    res = agentes_smith.estado([_pc("Clara", versao="'2026.10.27.15"), _pc("João"), _pc("Cristian")], AGORA)
    assert _est(res, "atualizador", "Clara")["est"] == "atencao"
    assert "2026.10.28.1" in _est(res, "atualizador", "Clara")["texto"]
    assert _est(res, "atualizador", "João")["est"] == "ok"


def test_outlook_sem_janela_e_fechado():
    res = agentes_smith.estado([_pc("Clara", outlook="sem janela"), _pc("Cristian", outlook="fechado"), _pc("João")], AGORA)
    assert _est(res, "outlook_vivo", "Clara")["est"] == "atencao"
    assert _est(res, "outlook_vivo", "Cristian")["est"] == "parado"
    assert _est(res, "outlook_vivo", "João")["est"] == "ok"


def test_conferente_atrasado_e_email_preso_na_saida():
    res = agentes_smith.estado([_pc("Clara", conferencia_atrasada=True, saude={"saida": 3}), _pc("João")], AGORA)
    assert _est(res, "conferente", "Clara")["est"] == "atencao"
    assert _est(res, "saude", "Clara")["est"] == "atencao" and "3 e-mail" in _est(res, "saude", "Clara")["texto"]


def test_rede_local_sem_endereco_pede_atencao():
    res = agentes_smith.estado([_pc("Clara", rede=""), _pc("João")], AGORA)
    assert _est(res, "rede_local", "Clara")["est"] == "atencao"


def test_copia_e_robo_so_do_pc_principal_e_pela_idade():
    principal = _pc("João", papel="principal", saude={"saida": 0, "copia": "2026-10-28T13:55:00", "robo": "2026-10-28T13:20:00"})
    res = agentes_smith.estado([principal, _pc("Clara", saude={"saida": 0, "copia": "2026-10-28T08:00:00"})], AGORA)
    assert _est(res, "sincronizar", "João")["est"] == "ok"
    assert _est(res, "main", "João")["est"] == "atencao"      # 40 min: era esperado a cada 10
    assert len(res["agentes"]["sincronizar"]) == 1            # a Clara não é o principal: o dado dela não conta
    antigo = _pc("João", papel="principal", saude={"saida": 0, "copia": "2026-10-28T10:30:00"})
    assert _est(agentes_smith.estado([antigo], AGORA), "sincronizar", "João")["est"] == "parado"


def test_agente_sem_sinal_real_nao_aparece_na_resposta():
    res = agentes_smith.estado([_pc("João", papel="principal")], AGORA)
    for sem_sinal in ("faxina", "espelho_emails", "indice_emails", "nf_achadas", "painel_metricas", "vigia_formularios", "envio_pc_dono"):
        assert sem_sinal not in res["agentes"], sem_sinal


def test_rota_so_do_administrador_e_arquivo_fora_da_lista_publica():
    fonte = fonte_servidor(RAIZ)
    trecho = fonte[fonte.index('if url.path in ("/api/agentes/mapa", "/api/agentes", "/api/desempenho", "/api/agentes/registro")'):]
    trecho = trecho[:trecho.index("estatico = ESTATICOS.get(url.path)")]
    assert "e_admin_aqui(estado.cfg, nome_do_agente(), liberado())" in trecho and "403" in trecho
    assert trecho.index("e_admin_aqui") < trecho.index("agentes_smith.estado") < trecho.index("mapa.json")   # nada é lido antes de checar
    assert not [c for c in app_servidor.ESTATICOS if c.startswith("/agentes")]                                # o mapa não sai pela lista pública


MAPA = RAIZ / "app_ui" / "agentes" / "mapa.json"
TELA_AGENTES = RAIZ / "app_react" / "src" / "telas" / "agentes"


def _mapa():
    return json.loads(MAPA.read_text(encoding="utf-8"))


def test_mapa_tem_todos_os_modulos_de_src():
    """O mapa precisa conter tudo (pedido do João, 28/10/2026). Módulo novo em src/? Acrescente o bloco em "N" e as ligações
    em "E" de app_ui/agentes/mapa.json (e no Mapa do sistema.drawio): Segundo Cérebro/3 Mapa do projeto/Mapa visual do sistema.md."""
    blocos = {n["id"] for n in _mapa()["N"]}
    faltando = [m for m in modulos(RAIZ) if m not in blocos]
    assert not faltando, f"módulo(s) de src/ fora do mapa de Agentes do Smith: {faltando}"


def test_mapa_coerente_e_agentes_que_existem():
    m = _mapa()
    blocos = {n["id"] for n in m["N"]}
    assert not [e for e in m["E"] if e[0] not in blocos or e[1] not in blocos]                    # toda ligação liga dois blocos
    assert not [f for f in m["FR"] for i in f["m"] if i not in blocos]                           # todo quadro tem blocos de verdade
    caminhos = {f["id"] for f in m["FLOWS"]}
    assert not [e for e in m["E"] if e[2] not in caminhos]
    ids = [a[0] for a in m["AG"]]
    assert len(ids) >= 19 and not [i for i in ids if i not in blocos] and all(a[3] in ("João", "4 PCs") for a in m["AG"])


def test_mapa_fala_da_tela_de_hoje():
    """27/11/2026: a tela é React (app_react). Nenhum bloco aponta para os arquivos da tela antiga, que saíram."""
    texto = MAPA.read_text(encoding="utf-8")
    assert not re.search(r"app_ui/(?:[a-z_]+\.js|index\.html|pecas/|fontes/)|Nada de React|agentes/mapa\.html", texto)


def test_tela_dos_agentes_le_o_mapa_do_servidor_e_nao_chama_a_internet():
    """Os blocos do mapa não entram no pacote da tela (que vai para todos os PCs): a aba pede ao servidor, que só entrega ao administrador."""
    fontes = "".join(p.read_text(encoding="utf-8") for p in [*TELA_AGENTES.glob("*.js*"), RAIZ / "app_react" / "src" / "telas" / "Agentes.jsx"])
    assert "/api/agentes/mapa" in fontes and "/api/agentes" in fontes
    assert not re.search(r"import[^;]*mapa\.json", fontes)                                              # nada importado direto
    assert not re.search(r"https?://", fontes.replace("http://www.w3.org/2000/svg", ""))
    montada = "".join(p.read_text(encoding="utf-8", errors="replace") for p in (RAIZ / "app_ui" / "v2" / "assets").glob("*.js"))
    if montada:
        assert "Hóspede pede a nota" not in montada                                                # o texto dos blocos fica fora do pacote


def test_pc_so_painel_sem_outlook_nao_vira_atencao_no_guardiao():
    """03/11/2026: Ingrid e Afonso não têm Outlook de propósito; o Guardião do Outlook não se aplica a eles (antes: "Atenção")."""
    res = agentes_smith.estado([_pc("Clara"), _pc("Afonso", outlook="sem Outlook", papel="so_painel", conferencia="", conferencia_resumo="")], AGORA)
    assert all(x["pc"] != "Afonso" for x in res["agentes"]["outlook_vivo"])             # sem linha: não se aplica
    assert _est(res, "outlook_vivo", "Clara")["est"] == "ok"
    for id_agente in ("app_servidor", "rede_pcs", "saude", "atualizador", "rede_local"):
        assert _est(res, id_agente, "Afonso")["est"] == "ok", id_agente                 # o resto do PC dele segue sendo conferido
    ruim = agentes_smith.estado([_pc("Cristian", outlook="aberto sem janela")], AGORA)  # PC com Outlook de verdade continua avisando
    assert _est(ruim, "outlook_vivo", "Cristian")["est"] == "atencao"


def _node_estado(expr):
    if not shutil.which("node"):
        pytest.skip("Node não instalado")
    url = (TELA_AGENTES / "estado.js").as_uri()
    codigo = f"import * as e from '{url}';\nconsole.log(JSON.stringify(((e) => {expr})(e)));"
    saida = subprocess.run(["node", "--input-type=module", "-e", codigo], capture_output=True, text=True, encoding="utf-8", timeout=30)
    assert saida.returncode == 0, saida.stderr
    return json.loads(saida.stdout)


def test_tela_sem_sinal_nunca_vira_estado_inventado():
    ag = '[["conferente", "Conferente", "a cada 1 a 2 min", "4 PCs"], ["faxina", "Faxina diária", "1 vez por dia", "João"]]'
    r = _node_estado(f"e.montarAgentes({ag}, {{agentes: {{conferente: [{{pc: 'Clara', est: 'ok', texto: 'ok'}}, "
                     f"{{pc: 'Bernardo', est: 'desligado', texto: 'PC sem sinal.'}}]}}}})")
    assert r["faxina"]["pcs"] == [{"pc": "João", "est": "semdado", "texto": "O Painel ainda não recebe sinal ao vivo deste agente."}]
    g = _node_estado(f"e.agregado(e.montarAgentes({ag}, {{agentes: {{conferente: [{{pc: 'Clara', est: 'ok', texto: 'ok'}}, "
                     f"{{pc: 'Bernardo', est: 'desligado', texto: 'x'}}]}}}}).conferente)")
    assert g == {"est": "ok", "resumo": "Em dia em 1 de 2 PCs (Bernardo desligado). a cada 1 a 2 min."}


def test_tela_frase_de_cima_conta_o_que_pede_atencao():
    ag = '[["conferente", "Conferente", "x", "4 PCs"], ["saude", "Saúde", "x", "4 PCs"], ["faxina", "Faxina", "x", "João"]]'
    dados = "{pcs_ligados: 3, pcs_total: 4, agentes: {conferente: [{pc: 'Clara', est: 'parado', texto: 'parou'}], saude: [{pc: 'Clara', est: 'atencao', texto: 'lento'}]}}"
    assert _node_estado(f"e.fraseResumo(e.montarAgentes({ag}, {dados}), {dados}, false)") == \
        "1 está parado e 1 pede atenção. 1 ainda sem sinal ao vivo. 3 de 4 PCs ligados."
    assert _node_estado(f"e.ordenados(e.montarAgentes({ag}, {dados})).map((a) => a.id)") == ["conferente", "saude", "faxina"]
    assert _node_estado("e.fraseResumo({}, null, true)") == "Não consegui ler o estado dos PCs agora."
