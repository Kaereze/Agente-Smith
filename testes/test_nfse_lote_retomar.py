"""Retomar o lote que parou (lote.js): nota emitida nunca é refeita, nota em dúvida não é retomada. Rodado no Node; dados inventados."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

MOD = (Path(__file__).resolve().parents[1] / "app_react" / "src" / "telas" / "notas" / "lote.js").as_uri()


def _node(corpo):
    if not shutil.which("node"):
        pytest.skip("Node não instalado")
    programa = f"import * as l from '{MOD}'; const n = (chave, estado) => ({{ chave, estado }});\n{corpo}"
    saida = subprocess.run(["node", "--input-type=module", "-e", programa], capture_output=True, text=True, encoding="utf-8", timeout=90)
    assert saida.returncode == 0, saida.stderr
    return json.loads(saida.stdout)


def test_segunda_nota_falhou_a_primeira_nao_volta_e_a_terceira_entra_na_retomada():
    d = _node("const lote = [n('a', 'emitida'), n('b', 'falhou'), n('c', 'nao_enviada')];"
              "console.log(JSON.stringify([l.retomaveis(lote).map((x) => x.chave), l.mantidas(lote).map((x) => x.chave)]))")
    assert d == [["b", "c"], ["a"]]


def test_nota_em_duvida_nao_e_retomada_nem_refeita():
    d = _node("const lote = [n('a', 'emitida'), n('b', 'duvida'), n('c', 'nao_enviada')];"
              "console.log(JSON.stringify([l.retomaveis(lote).map((x) => x.chave), l.mantidas(lote).map((x) => x.chave)]))")
    assert d == [["c"], ["a", "b"]]


def test_nota_que_fica_de_fora_ou_pronta_nao_entra_na_retomada():
    d = _node("console.log(JSON.stringify(l.retomaveis([n('a', 'fora'), n('b', 'pronta'), n('c', 'enviando')]).length))")
    assert d == 0


def test_trava_contra_reemitir_uma_nota_que_ja_saiu_ou_ficou_em_duvida():
    d = _node("console.log(JSON.stringify([l.jaSaiu('p#0', ['p#0']), l.jaSaiu('p#1', ['p#0']), l.jaSaiu('p#1', [], ['p#1']), l.jaSaiu('p#2', undefined)]))")
    assert d == [True, False, True, False]


def test_nada_a_retomar_quando_tudo_saiu():
    assert _node("console.log(JSON.stringify(l.retomaveis([n('a', 'emitida'), n('b', 'emitida')]).length))") == 0
