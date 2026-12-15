"""Nota dividida com tomadores diferentes (modo C do prompt, 3.8b), rodada no Node. Nomes e documentos INVENTADOS."""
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
const base = () => {{ const f = r.formVazio(); return {{ ...f, tomador_nome: 'ANA EXEMPLO', tomador_doc: '111.444.777-35', checkin: '08/12/2026', checkout: '09/12/2026',
  diarias: '1', valor_diaria: '110,00', valor_estacionamento: '20,00', valor_consumo: '20,00', inc: {{ ...f.inc, diarias: true, estacionamento: true, consumo: true }} }}; }};
const unica = () => ({{ rotulo: 'NF 1', tipo: 'unica', titular: true, form: base(), conferido: '', emissao: null, resposta: null, empresa: null }});
{corpo}"""
    saida = subprocess.run(["node", "--input-type=module", "-e", programa], capture_output=True, text=True, encoding="utf-8", timeout=90)
    assert saida.returncode == 0, saida.stderr
    return json.loads(saida.stdout)


def test_estacionamento_em_nome_de_outra_pessoa_nasce_sem_tomador_e_a_diaria_fica_com_o_titular():
    d = _node("const [a, b] = s.separarOutroTomador(unica()); "
              "console.log(JSON.stringify({ a: [a.form.tomador_nome, a.form.tomador_doc, a.titular], b: [b.form.tomador_nome, b.form.tomador_doc, b.titular, b.tipo], "
              "ea: a.form.inc.estacionamento, eb: b.form.inc }))")
    assert d["a"] == ["ANA EXEMPLO", "111.444.777-35", True] and d["ea"] is False
    assert d["b"] == ["", "", False, "estacionamento"] and d["eb"]["estacionamento"] is True and d["eb"]["diarias"] is False


def test_o_tomador_novo_nao_e_trocado_pelo_titular_quando_o_print_e_lido():
    d = _node("const [a, b] = s.separarOutroTomador(unica()); b.form.tomador_nome = 'BRUNO MODELO'; b.form.tomador_doc = '11.222.333/0001-81';"
              "const e = { secoes: [a, b], secao: 0, form: a.form, conferido: '', emissao: null, resposta: null, empresa: null, pedido: null, leitura: null };"
              "const out = s.aplicarLeitura(e, { nome: 'ANA EXEMPLO', cpf: '11144477735', checkin: '2026-12-08', checkout: '2026-12-09', diarias: 1, apartamentos: 1, valor_diaria: '110.00', valor_estacionamento: '20.00', valor_consumo: '20.00', valor_total: '150.00' });"
              "console.log(JSON.stringify(out.secoes.map((x) => [x.form.tomador_nome, x.form.tomador_doc])))")
    assert d[1] == ["BRUNO MODELO", "11.222.333/0001-81"]      # CPF + CNPJ na mesma estada: cada nota com o seu


def test_soma_das_notas_fecha_com_o_total_ou_mostra_a_diferenca():
    d = _node("const [a, b] = s.separarOutroTomador(unica());"
              "const ok = s.conservacao([a, b], { valor_total: '150.00' });"
              "const falta = s.conservacao([a, b], { valor_total: '162.00' });"
              "const sobra = s.conservacao([a, b], { valor_total: '147.00' });"
              "console.log(JSON.stringify([ok, falta.diferenca, sobra.diferenca, s.conservacao([a], { valor_total: '150.00' }), s.conservacao([a, b], null)]))")
    assert d[0] == {"total": 15000, "soma": 15000, "diferenca": 0}
    assert d[1] == 1200 and d[2] == -300      # faltam R$ 12,00 / sobram R$ 3,00
    assert d[3] is None and d[4] is None


def test_diferenca_vira_aviso_grave_na_conferencia_e_some_quando_fecha():
    d = _node("const f = base(); const g = { total: 16200, soma: 15000, diferenca: 1200 };"
              "const com = r.conferencia({ form: f, leitura: null, historico: [], resposta: null, hoje: '2026-12-10', empresa: null, base: null, grupo: g });"
              "const sem = r.conferencia({ form: f, leitura: null, historico: [], resposta: null, hoje: '2026-12-10', empresa: null, base: null, grupo: { total: 15000, soma: 15000, diferenca: 0 } });"
              "console.log(JSON.stringify([com.filter((x) => /faltam/.test(x.texto)).map((x) => x.tom), sem.filter((x) => /somam/.test(x.texto)).length]))")
    assert d[0] == ["grave"] and d[1] == 0
