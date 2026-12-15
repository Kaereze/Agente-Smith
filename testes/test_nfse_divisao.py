"""Nota dividida em partes iguais, em centavos: a soma sempre fecha com o total (secoes.js dividirTotal), rodada no Node. Dados INVENTADOS."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

SECOES = (Path(__file__).resolve().parents[1] / "app_react" / "src" / "telas" / "notas" / "secoes.js").as_uri()
REGRAS = (Path(__file__).resolve().parents[1] / "app_react" / "src" / "telas" / "notas" / "regras.js").as_uri()


def _divide(total, partes, estacionamento=0):
    if not shutil.which("node"):
        pytest.skip("Node não instalado")
    programa = f"""import * as s from '{SECOES}'; import * as r from '{REGRAS}';
const f = r.formVazio();
const secoes = Array.from({{ length: {partes} }}, () => ({{ tipo: 'dividida', form: {{ ...f }}, conferido: '', emissao: null, resposta: null, empresa: null }}));
{"secoes.push({ tipo: 'estacionamento', form: { ...f }, conferido: '', emissao: null, resposta: null, empresa: null });" if estacionamento else ""}
const e = {{ secoes, secao: 0, form: f, conferido: '', emissao: null, resposta: null, empresa: null, leitura: {{ valor_total: {total}, valor_estacionamento: {estacionamento} }} }};
const out = s.dividirTotal(e);
console.log(JSON.stringify(out.erro ? out : out.secoes.filter((x) => x.tipo === 'dividida').map((x) => x.form.valor_despesas)));
"""
    saida = subprocess.run(["node", "--input-type=module", "-e", programa], capture_output=True, text=True, encoding="utf-8", timeout=90)
    assert saida.returncode == 0, saida.stderr
    return json.loads(saida.stdout)


def _soma(valores):
    return sum(round(float(v.replace(".", "").replace(",", ".")) * 100) for v in valores)


def test_600_em_duas_partes_iguais():
    assert _divide(600, 2) == ["300,00", "300,00"]


def test_centavos_que_sobram_vao_para_a_ultima_nota_e_a_soma_fecha():
    v = _divide(100.01, 2)
    assert v == ["50,00", "50,01"] and _soma(v) == 10001


def test_100_em_tres_partes():
    v = _divide(100, 3)
    assert v == ["33,33", "33,33", "33,34"] and _soma(v) == 10000


def test_estacionamento_fica_fora_da_divisao():
    v = _divide(620, 2, estacionamento=20)
    assert v == ["300,00", "300,00"]
