"""A conferência automática do GitHub só roda se o arquivo dela estiver bem escrito: um nome de etapa com ": " sem aspas invalida o
arquivo inteiro, e toda subida aparece como falha sem rodar teste nenhum. Ficou assim de 08/11 a 23/12/2026."""
from pathlib import Path

import pytest

PASTA = Path(__file__).resolve().parent.parent / ".github" / "workflows"


def test_o_github_consegue_ler_a_conferencia():
    yaml = pytest.importorskip("yaml")   # vem junto do bandit (requirements-dev.txt)
    arquivos = sorted(PASTA.glob("*.yml"))
    assert arquivos
    for arquivo in arquivos:
        jobs = yaml.safe_load(arquivo.read_text(encoding="utf-8"))["jobs"]   # erro de escrita estoura aqui, com a linha
        assert all(job["steps"] for job in jobs.values()), arquivo.name
