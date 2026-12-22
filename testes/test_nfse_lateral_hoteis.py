"""Lateral de hotéis dos Pendentes (lateral.js), rodada no Node. Hotéis INVENTADOS."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

LATERAL = (Path(__file__).resolve().parents[1] / "app_react" / "src" / "telas" / "notas" / "lateral.js").as_uri()

HOTEIS = [{"id": f"h{i}", "nome": f"Hotel {i:03d}", "municipio": "Cuiabá"} for i in range(1, 121)]
HOTEIS[0] = {"id": "cecomtur", "nome": "Cecomtur", "municipio": "Cuiabá"}


def _node(expr):
    if not shutil.which("node"):
        pytest.skip("Node não instalado")
    programa = f"""import * as l from '{LATERAL}';
const H = {json.dumps(HOTEIS)};
console.log(JSON.stringify({expr}));"""
    saida = subprocess.run(["node", "--input-type=module", "-e", programa], capture_output=True, text=True, encoding="utf-8", timeout=90)
    assert saida.returncode == 0, saida.stderr
    return json.loads(saida.stdout)


def _ids(itens):
    return [(i["tipo"], i["hotel"]["id"] if i["tipo"] == "hotel" else i.get("texto", i.get("n"))) for i in itens]


def test_fixado_no_alto_e_o_resto_na_ordem_que_a_lista_recebe():
    """A lateral segue a ordem da lista (a da Caixa de entrada, organizar.js); o fixado aparece no alto e continua no lugar dele, como os Favoritos do Outlook."""
    itens = _node("""l.organizarLateral({hoteis: H, fixados: ['cecomtur'],
      contagem: {cecomtur: {n: 2, prontas: 0, aten: 0}, h5: {n: 9, prontas: 0, aten: 0}, h7: {n: 3, prontas: 0, aten: 2}, h9: {n: 3, prontas: 0, aten: 0}}})""")
    assert _ids(itens)[:7] == [("titulo", "Fixados"), ("hotel", "cecomtur"), ("titulo", "Com pedidos"), ("hotel", "cecomtur"), ("hotel", "h5"), ("hotel", "h7"), ("hotel", "h9")]
    assert itens[-1]["tipo"] == "mais" and itens[-1]["n"] == 116


def test_um_titulo_por_agente_com_a_soma_dos_pedidos():
    itens = _node("""l.organizarLateral({hoteis: [{id: 'a', nome: 'A', agente: 'Bruno'}, {id: 'b', nome: 'B', agente: 'Bruno'}, {id: 'c', nome: 'C', agente: 'Alice'}, {id: 'd', nome: 'D', agente: ''}],
      contagem: {a: {n: 2, prontas: 0, aten: 0}, b: {n: 1, prontas: 0, aten: 0}, c: {n: 4, prontas: 0, aten: 0}, d: {n: 1, prontas: 0, aten: 0}}})""")
    assert _ids(itens) == [("titulo", "Bruno"), ("hotel", "a"), ("hotel", "b"), ("titulo", "Alice"), ("hotel", "c"), ("titulo", "Sem agente"), ("hotel", "d")]
    assert [i["n"] for i in itens if i["tipo"] == "titulo"] == [3, 4, 1]


def test_com_100_hoteis_os_sem_pedido_ficam_escondidos_ate_pedir():
    fechado = _node("l.organizarLateral({hoteis: H, contagem: {h5: {n: 1, prontas: 0, aten: 0}}})")
    assert len([i for i in fechado if i["tipo"] == "hotel"]) == 1
    assert fechado[-1] == {"tipo": "mais", "n": 119, "aberto": False}
    aberto = _node("l.organizarLateral({hoteis: H, mostrarOutros: true, contagem: {h5: {n: 1, prontas: 0, aten: 0}}})")
    assert len([i for i in aberto if i["tipo"] == "hotel"]) == 120


def test_busca_ignora_acento_e_mostra_so_o_que_bate():
    itens = _node("l.organizarLateral({hoteis: H, busca: 'cuiaba', contagem: {}}).length")
    assert itens == 120
    um = _node("l.organizarLateral({hoteis: H, busca: 'hotel 042', contagem: {}})")
    assert _ids(um) == [("hotel", "h42")]
    nada = _node("l.organizarLateral({hoteis: H, busca: 'zzzz', contagem: {}})")
    assert nada == [{"tipo": "nada"}]


def test_total_de_pedidos():
    assert _node("l.totalDe({a: {n: 2, prontas: 1, aten: 1}, b: {n: 3, prontas: 0, aten: 2}})") == {"n": 5, "prontas": 1, "aten": 3}
