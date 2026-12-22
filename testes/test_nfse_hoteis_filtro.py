"""Filtro de hotéis da tela de Notas (hoteis.js), rodado no Node. Hotéis e CNPJs INVENTADOS."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

HOTEIS = (Path(__file__).resolve().parents[1] / "app_react" / "src" / "telas" / "notas" / "hoteis.js").as_uri()

LISTA = [
    {"id": "cecomtur", "nome": "Cecomtur", "municipio": "Cuiabá", "prestador_cnpj": "11.222.333/0001-81"},
    {"id": "rondonopolis", "nome": "Hotel Rondonópolis", "municipio": "Rondonópolis", "prestador_cnpj": "44.555.666/0001-00"},
    {"id": "sinop", "nome": "Hotel Sinop", "municipio": "Sinop", "prestador_cnpj": "77.888.999/0001-00"},
]


def _filtra(texto):
    return _node(f"h.filtrarHoteis({json.dumps(LISTA)}, {json.dumps(texto)}).map((x) => x.id)")


def _node(expr):
    if not shutil.which("node"):
        pytest.skip("Node não instalado")
    programa = f"""import * as h from '{HOTEIS}';
console.log(JSON.stringify({expr}));"""
    saida = subprocess.run(["node", "--input-type=module", "-e", programa], capture_output=True, text=True, encoding="utf-8", timeout=90)
    assert saida.returncode == 0, saida.stderr
    return json.loads(saida.stdout)


def test_vazio_mostra_todos():
    assert _filtra("") == ["cecomtur", "rondonopolis", "sinop"]


def test_acha_sem_acento_e_sem_maiuscula():
    assert _filtra("RONDONOPOLIS") == ["rondonopolis"]
    assert _filtra("cuiaba") == ["cecomtur"]


def test_acha_pela_cidade_e_pelo_cnpj():
    assert _filtra("sinop") == ["sinop"]
    assert _filtra("44.555.666") == ["rondonopolis"]


def test_hotel_inexistente_nao_acha_nada():
    assert _filtra("zzz") == []


def test_dados_do_hotel_escolhido_por_cima_dos_do_projeto():
    """O servidor manda o Cecomtur na raiz e também na lista; o prazo do certificado só vem na lista (22/12/2026: o aviso dele nunca aparecia)."""
    base = {"emissao": True, "municipio": "Florianópolis / SC", "token": "t", "hoteis": [
        {"id": "cecomtur", "nome": "Cecomtur", "certificado_dias": 5, "emissao": False}, {"id": "sinop", "nome": "Sinop", "municipio": "Sinop / MT", "certificado_dias": -1}]}
    cecomtur, sinop, outro = _node(f"['cecomtur', 'sinop', 'nenhum'].map((id) => h.baseDoHotel({json.dumps(base)}, id))")
    assert (cecomtur["nome"], cecomtur["certificado_dias"], cecomtur["emissao"], "id" in cecomtur) == ("Cecomtur", 5, True, False)
    assert (sinop["municipio"], sinop["certificado_dias"], sinop["id"]) == ("Sinop / MT", -1, "sinop")
    assert "nome" not in outro
