"""Botão "+" da conferência (mais uma nota no pedido), estada herdada da primeira e nome do PDF. Rodado no Node. Dados INVENTADOS."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

PASTA = Path(__file__).resolve().parents[1] / "app_react" / "src" / "telas" / "notas"
SECOES, REGRAS = (PASTA / "secoes.js").as_uri(), (PASTA / "regras.js").as_uri()


def _node(corpo):
    if not shutil.which("node"):
        pytest.skip("Node não instalado")
    programa = f"""import * as s from '{SECOES}'; import * as r from '{REGRAS}';
const base = () => {{ const f = r.formVazio(); return {{ ...f, tomador_nome: 'ANA EXEMPLO', tomador_doc: '111.444.777-35', estada: '481516', checkin: '08/12/2026', checkout: '09/12/2026',
  diarias: '1', valor_diaria: '110,00', valor_estacionamento: '20,00', valor_consumo: '20,00', inc: {{ ...f.inc, diarias: true, estacionamento: true, consumo: true }} }}; }};
const unica = () => ({{ rotulo: 'NF 1', tipo: 'unica', titular: true, form: base(), conferido: '', emissao: null, resposta: null, empresa: null }});
const estado = (secoes, extra = {{}}) => ({{ ativo: 'p1', secoes, secao: 0, form: secoes[0].form, conferido: '', emissao: null, resposta: null, empresa: null,
  prontas: {{}}, feitas: [], pedido: null, leitura: null, ...extra }});
{corpo}"""
    saida = subprocess.run(["node", "--input-type=module", "-e", programa], capture_output=True, text=True, encoding="utf-8", timeout=90)
    assert saida.returncode == 0, saida.stderr
    return json.loads(saida.stdout)


def test_mais_numa_nota_so_cria_duas_dividias_com_a_mesma_estada():
    d = _node("const n = s.adicionarNota(estado([unica()])); "
              "console.log(JSON.stringify({ t: n.map((x) => [x.rotulo, x.tipo, x.form.estada, x.form.parte]), nome: n[0].form.tomador_nome }))")
    assert d["t"] == [["NF 1", "dividida", "481516", "NF1"], ["NF 2", "dividida", "481516", "NF2"]]
    assert d["nome"] == "ANA EXEMPLO"


def test_cada_mais_acrescenta_uma_nota():
    d = _node("const a = s.adicionarNota(estado([unica()])); const b = s.adicionarNota(estado(a)); const c = s.adicionarNota(estado(b));"
              "console.log(JSON.stringify(c.map((x) => x.rotulo)))")
    assert d == ["NF 1", "NF 2", "NF 3", "NF 4"]


def test_estada_da_primeira_vai_para_as_que_estao_vazias_ou_iguais_e_nao_mexe_nas_que_ele_mudou():
    d = _node("const n = s.adicionarNota(estado([unica()])); const m = s.adicionarNota(estado(n)); const o = s.adicionarNota(estado(m));"
              "o[2].form.estada = '777'; o[1].form.estada = '';"
              "const e = estado(o);"
              "const res = s.herdarEstada(e, '999');"
              "console.log(JSON.stringify(res.secoes.map((x) => x.form.estada)))")
    assert d == ["481516", "999", "777", "999"]   # a 1ª é gravada por quem chamou; a 2ª (vazia) e a 4ª (igual) seguem; a 3ª (777) fica


def test_nota_que_herda_estada_perde_a_conferencia_guardada():
    d = _node("const n = s.adicionarNota(estado([unica()])); const e = estado(n, { prontas: { 'p1#0': 1, 'p1#1': 1 } }); "
              "const res = s.herdarEstada(e, '555'); console.log(JSON.stringify(Object.keys(res.prontas)))")
    assert d == ["p1#0"]


def test_pdf_sai_com_o_nome_e_a_estada_da_primeira_nota():
    d = _node("const n = s.adicionarNota(estado([unica()])); n[1].form.tomador_nome = 'BRUNO MODELO'; n[1].form.estada = '222';"
              "const e = estado(n, { secao: 1, form: n[1].form }); console.log(JSON.stringify(s.titularEEstada(e, 'X - 222')))")
    assert d == {"titular": "ANA EXEMPLO", "estada": "481516"}


def test_tirar_a_ultima_volta_a_nota_original_e_so_tira_a_ultima():
    d = _node("const n = s.adicionarNota(estado([unica()])); "
              "const cedo = s.tirarNota({ ...estado(n), secao: 0 }); "
              "const res = s.tirarNota({ ...estado(n), secao: 1, form: n[1].form, prontas: { 'p1#0': 1, 'p1#1': 1 } });"
              "console.log(JSON.stringify({ cedo, tipo: res.secoes.map((x) => x.tipo), ficou: Object.keys(res.prontas) }))")
    assert d["cedo"] is None and d["tipo"] == ["unica"] and d["ficou"] == []


def test_nome_do_arquivo_e_o_hospede_do_print_e_nao_o_tomador():
    d = _node("console.log(JSON.stringify({ a: s.titularDaNota({ tomador_nome: 'CARLOS EXEMPLO' }, { hospede: 'MARIA EXEMPLO' }, { titular: 'OUTRA' }), "
              "b: s.titularDaNota({ tomador_nome: 'CARLOS EXEMPLO' }, null, null), c: s.titularDaNota({ tomador_nome: 'CARLOS EXEMPLO' }, { nome: 'ANA EXEMPLO' }, null) }))")
    assert d == {"a": "MARIA EXEMPLO", "b": "CARLOS EXEMPLO", "c": "ANA EXEMPLO"}


DUVIDA = "{ chave: 'k', enviando: false, r: { emitida: false, erro: 'NÃO sei se a nota saiu' } }"


def test_consultou_e_a_nota_nao_saiu_ela_volta_a_poder_ser_emitida():
    """22/12/2026: "Não saiu: voltar para emitir" tirava só o aviso da lista; o pedido abria travado, com a resposta incerta guardada nele."""
    d = _node(f"const duv = {DUVIDA}; const saiu = {{ chave: 'k', r: {{ emitida: true }} }};"
              "const secoes = s.adicionarNota(estado([unica()])).map((x, i) => ({ ...x, emissao: i ? duv : saiu }));"
              "const e = estado(secoes, { secao: 1, emissao: duv, rascunhos: { p1: { secoes, secao: 1 }, outro: { secoes: [{ emissao: duv }] } } });"
              "const d = s.consultadaNaoSaiu(e, 'p1', ['p1#1']);"
              "console.log(JSON.stringify({ guardado: d.rascunhos.p1.secoes.map((x) => !!x.emissao), aberto: d.secoes.map((x) => !!x.emissao), atual: d.emissao, outro: !!d.rascunhos.outro.secoes[0].emissao }))")
    assert d == {"guardado": [True, False], "aberto": [True, False], "atual": None, "outro": True}   # a que já saiu e os outros pedidos não mudam


def test_consultou_um_pedido_que_nao_esta_aberto_so_mexe_no_guardado():
    d = _node(f"const duv = {DUVIDA}; const e = estado([unica()], {{ emissao: duv, rascunhos: {{ p2: {{ secoes: [{{ emissao: duv }}], secao: 0 }} }} }});"
              "const d = s.consultadaNaoSaiu(e, 'p2', ['p2#0']);"
              "console.log(JSON.stringify([d.rascunhos.p2.secoes[0].emissao, 'emissao' in d, s.consultadaNaoSaiu({ ...e, rascunhos: {} }, 'p3', ['p3#0']).rascunhos]))")
    assert d == [None, False, {}]


def test_sair_para_o_historico_guarda_a_nota_aberta():
    """Nota sem formulário só existe no que está guardado: sem isto ela sumia da lista (e a dúvida ficava sem linha para resolver)."""
    d = _node(f"const e = estado([unica()], {{ ativo: 'manual:1', pedido: {{ chave: 'manual:1', origem: 'manual' }}, rascunhos: {{}}, emissao: {DUVIDA} }});"
              "const d = s.saindoPara('historico')(e);"
              "console.log(JSON.stringify([d.aba, Object.keys(d.rascunhos), d.rascunhos['manual:1'].secoes[0].form.tomador_nome, d.rascunhos['manual:1'].pedido.origem]))")
    assert d == ["historico", ["manual:1"], "ANA EXEMPLO", "manual"]
    tela = (PASTA / "Emitir.jsx").read_text(encoding="utf-8")
    assert 'mudar(saindoPara("historico"))' in tela and 'mudar({ aba: "historico" })' not in tela
