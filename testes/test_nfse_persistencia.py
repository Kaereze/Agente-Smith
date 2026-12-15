"""Fase 1: o trabalho já conferido sobrevive a F5/reinício (app_react/src/telas/notas/persistencia.js), rodado no Node. Dados INVENTADOS."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

MOD = (Path(__file__).resolve().parents[1] / "app_react" / "src" / "telas" / "notas" / "persistencia.js").as_uri()


def _node(codigo):
    if not shutil.which("node"):
        pytest.skip("Node não instalado")
    programa = (f"import * as p from '{MOD}';\n"
                "const fake = () => { const m = new Map(); return { getItem: (k) => m.has(k) ? m.get(k) : null, setItem: (k, v) => m.set(k, v), removeItem: (k) => m.delete(k), m }; };\n"
                f"{codigo}")
    saida = subprocess.run(["node", "--input-type=module", "-e", programa], capture_output=True, text=True, encoding="utf-8", timeout=90)
    assert saida.returncode == 0, saida.stderr
    return json.loads(saida.stdout)


ESTADO = ("{ prontas: { a: { form: { tomador_nome: 'FULANO DE TESTE' }, marca: 'x' } }, rascunhos: { b: { form: { checkin: '01/12/2026' } } },"
          " leituras: { b: { nome: 'FULANO' } }, feitas: ['c'], escondidas: ['d'], print: { url: 'blob:nao-guarda' }, form: { senha: 'nao-guarda' } }")


def test_grava_e_restaura_so_o_trabalho():
    r = _node(f"const a = fake(); p.gravar(a, {ESTADO}); console.log(JSON.stringify([p.restaurar(a), a.getItem(p.CHAVE).includes('nao-guarda')]))")
    dados, vazou = r
    assert dados["prontas"]["a"]["form"]["tomador_nome"] == "FULANO DE TESTE" and dados["feitas"] == ["c"] and dados["escondidas"] == ["d"]
    assert dados["rascunhos"]["b"]["form"]["checkin"] == "01/12/2026" and dados["leituras"]["b"]["nome"] == "FULANO"
    assert vazou is False        # print (imagem) e outros campos da tela não vão para o disco


def test_depois_de_tres_dias_comeca_vazio():
    r = _node(f"const a = fake(); p.gravar(a, {ESTADO}, 1000); console.log(JSON.stringify([p.restaurar(a, 1000 + p.VALIDADE_MS - 1), p.restaurar(a, 1000 + p.VALIDADE_MS + 1)]))")
    assert r[0]["prontas"]["a"] and r[1] == {"prontas": {}, "rascunhos": {}, "leituras": {}, "feitas": [], "escondidas": [], "duvidosas": []}


def test_arquivo_estragado_ou_de_outra_versao_nao_trava():
    r = _node("const a = fake(); a.setItem(p.CHAVE, '{lixo'); const b = fake(); b.setItem(p.CHAVE, JSON.stringify({ v: 9, t: 1, dados: {} })); "
              "const c = fake(); c.setItem(p.CHAVE, JSON.stringify({ v: 1, t: Date.now(), dados: { prontas: [1], feitas: 'x' } }));"
              "console.log(JSON.stringify([p.restaurar(a), p.restaurar(b), p.restaurar(c)]))")
    vazio = {"prontas": {}, "rascunhos": {}, "leituras": {}, "feitas": [], "escondidas": [], "duvidosas": []}
    assert r == [vazio, vazio, vazio]


def test_armazenamento_cheio_nao_quebra_e_nao_regrava_igual():
    r = _node("const cheio = { getItem: () => null, setItem: () => { throw new Error('cheio'); } };"
              f"const a = fake(); const x = p.gravar(a, {ESTADO}); const y = p.gravar(a, {ESTADO});"
              f"console.log(JSON.stringify([p.gravar(cheio, {ESTADO}), x, y]))")
    assert r == [False, True, False]


def test_nota_em_duvida_sobrevive_ao_f5():
    r = _node("const a = fake(); p.gravar(a, { prontas: {}, rascunhos: {}, leituras: {}, feitas: [], escondidas: [], duvidosas: ['x#1'] });"
              "console.log(JSON.stringify(p.restaurar(a).duvidosas))")
    assert r == ["x#1"]


def test_nota_em_duvida_nao_vence_com_os_tres_dias_e_o_resto_vence():
    r = _node("const a = fake(); p.gravar(a, { prontas: { z: { form: {} } }, rascunhos: {}, leituras: {}, feitas: ['f'], escondidas: [], duvidosas: ['x#1'] }, 1000);"
              "console.log(JSON.stringify([p.restaurar(a, 1000 + p.VALIDADE_MS + 1), p.restaurar(a, 1000 + p.VALIDADE_MS - 1).feitas]))")
    vencido, valido = r
    assert vencido["duvidosas"] == ["x#1"] and vencido["prontas"] == {} and vencido["feitas"] == []
    assert valido == ["f"]
