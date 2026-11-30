"""Endereços do Para e do Cc (30/11/2026): o Outlook recusava "a@x.com b@y.com" só no PC dono. As mesmas regras no Python
(fila e entrega ao Outlook) e na tela (app_react/src/dados/enderecos.js, rodada no Node)."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from emails import enderecos

JS = (Path(__file__).resolve().parents[1] / "app_react" / "src" / "dados" / "enderecos.js").as_uri()

# texto digitado -> (endereços que saem, pedaços recusados)
CASOS = [
    ("a@x.com", ["a@x.com"], []),
    ("a@x.com b@y.com.br", ["a@x.com", "b@y.com.br"], []),
    ("a@x.com   b@y.com", ["a@x.com", "b@y.com"], []),
    ("a@x.com, b@y.com; c@z.com;", ["a@x.com", "b@y.com", "c@z.com"], []),
    ("a@x.com\tA@X.com", ["a@x.com"], []),
    ("a@x.com  E-mail:b@y.com", ["a@x.com", "b@y.com"], []),
    ("mailto:a@x.com.", ["a@x.com"], []),
    ('Fulano de Tal <a@x.com>; "Silva, Ana" <b@y.com>', ["a@x.com", "b@y.com"], []),
    ("<a@x.com>", ["a@x.com"], []),
    ("", [], []),
    ("fulano", [], ["fulano"]),
    ("a@x", [], ["a@x"]),
    ("a@x.com b@@y.com", ["a@x.com"], ["b@@y.com"]),
    ("a@x.com financeiro", ["a@x.com"], ["financeiro"]),
    ("financeiro a@x.com", ["a@x.com"], ["financeiro"]),
]


@pytest.mark.parametrize("texto,saem,recusados", CASOS)
def test_le_o_que_foi_digitado(texto, saem, recusados):
    assert enderecos.ler(texto) == (saem, recusados)


def test_a_tela_segue_as_mesmas_regras():
    if not shutil.which("node"):
        pytest.skip("Node não instalado")
    codigo = (f"import {{ lerEnderecos }} from '{JS}';\n"
              f"console.log(JSON.stringify({json.dumps([c[0] for c in CASOS])}.map(lerEnderecos)));")
    saida = subprocess.run(["node", "--input-type=module", "-e", codigo], capture_output=True, text=True, encoding="utf-8", timeout=30)
    assert saida.returncode == 0, saida.stderr
    assert [[r["validos"], r["invalidos"]] for r in json.loads(saida.stdout)] == [[c[1], c[2]] for c in CASOS]


def test_ao_entregar_ao_outlook_nada_some_calado():
    assert enderecos.arrumar("a@x.com b@y.com") == "a@x.com;b@y.com"
    assert enderecos.arrumar("a@x.com financeiro") == "a@x.com financeiro"   # fica como está: o Outlook recusa e a falha aparece


def _servico():
    from emails.envio_nf import ServicoEnvio
    pc = ServicoEnvio(None, {"planilha_central_id": "C"}, "PC-A", lambda *a: None, ler_contas=lambda: [])
    pc.gravados = []
    pc.backend = type("B", (), {"anexar_linhas": lambda _s, _c, aba, linhas: pc.gravados.append((aba, linhas))})()
    pc.destino_para = lambda *a, **k: ("PC-DONO", "")
    return pc


SOL = {"aba": "", "carimbo": "", "email": "h@x.com", "hotel": "H", "nome": "N"}


def test_o_pedido_entra_na_fila_ja_arrumado():
    pc = _servico()
    r = pc.pedir(SOL, "a@x.com b@y.com", "NF 1", "caixa@h.com", [], "Ana", "oi", "c@z.com, d@w.com", livre=True)
    assert r["ok"]
    pedido = json.loads(pc.gravados[-1][1][0][-1])
    assert pedido["para"] == "a@x.com;b@y.com" and pedido["cc"] == "c@z.com;d@w.com"


def test_endereco_errado_volta_na_hora_e_nada_entra_na_fila():
    pc = _servico()
    r = pc.pedir(SOL, "a@x.com fulano", "NF 1", "caixa@h.com", [], "Ana", "oi", livre=True)
    assert not r["ok"] and "fulano" in r["motivo"] and not pc.gravados
