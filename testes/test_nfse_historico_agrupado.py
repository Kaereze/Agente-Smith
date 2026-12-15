"""Histórico agrupado por estada (agrupar.js), rodado no Node. Notas, nomes e chaves INVENTADOS."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

MOD = (Path(__file__).resolve().parents[1] / "app_react" / "src" / "telas" / "notas" / "agrupar.js").as_uri()
CNPJ_A, CNPJ_B = "11222333000181", "44555666000100"


def _nota(i, cnpj=CNPJ_A, valor="300,00", situacao="emitida"):
    return {"chave": f"c{i}", "id_dps": "DPS" + "0" * 8 + cnpj + "0" * 20, "valor": valor, "situacao": situacao, "tomador": f"HOSPEDE {i}", "documento": "11144477735"}


def _agrupa(notas, envios, busca=None):
    if not shutil.which("node"):
        pytest.skip("Node não instalado")
    bate = "() => true" if busca is None else f"(n) => n.tomador.includes({json.dumps(busca)})"
    programa = f"""import * as a from '{MOD}';
const out = a.agruparPorEstada({json.dumps(notas)}, {json.dumps(envios)}, {bate});
console.log(JSON.stringify(out.map((x) => x.tipo === 'grupo' ? ['grupo', x.estada, x.notas.length, x.total, x.canceladas] : ['nota', x.nota.chave])));"""
    saida = subprocess.run(["node", "--input-type=module", "-e", programa], capture_output=True, text=True, encoding="utf-8", timeout=90)
    assert saida.returncode == 0, saida.stderr
    return json.loads(saida.stdout)


ENV = {"c1": {"nome": "NF 10 - FULANO - 000123"}, "c2": {"nome": "NF 11 - FULANO - 000123"}, "c3": {"nome": "NF 12 - CICRANO - 000999"}}


def test_duas_notas_da_mesma_estada_viram_um_grupo_com_a_soma():
    r = _agrupa([_nota(1), _nota(2), _nota(3), _nota(4)], ENV)
    assert r == [["grupo", "000123", 2, 60000, 0], ["nota", "c3"], ["nota", "c4"]]   # c3 sozinha na estada e c4 sem nome: linhas comuns


def test_mesma_estada_em_hoteis_diferentes_nao_se_mistura():
    r = _agrupa([_nota(1), _nota(2, cnpj=CNPJ_B)], ENV)
    assert [x[0] for x in r] == ["nota", "nota"]


def test_cancelada_nao_entra_na_soma_e_e_avisada():
    r = _agrupa([_nota(1), _nota(2, situacao="cancelada")], ENV)
    assert r == [["grupo", "000123", 2, 30000, 1]]


def test_busca_por_uma_nota_mostra_o_grupo_inteiro_e_esconde_o_resto():
    r = _agrupa([_nota(1), _nota(2), _nota(3)], ENV, busca="HOSPEDE 2")
    assert r == [["grupo", "000123", 2, 60000, 0]]
    assert _agrupa([_nota(1), _nota(2), _nota(3)], ENV, busca="ninguem") == []


def test_centavos_somam_sem_erro_de_ponto_flutuante():
    r = _agrupa([_nota(1, valor="100,10"), _nota(2, valor="200,20")], ENV)
    assert r[0][3] == 30030


def test_nome_sem_estada_nao_agrupa():
    r = _agrupa([_nota(1), _nota(2)], {"c1": {"nome": "NF 10 - FULANO"}, "c2": {"nome": "NF 11 - FULANO"}})
    assert [x[0] for x in r] == ["nota", "nota"]
