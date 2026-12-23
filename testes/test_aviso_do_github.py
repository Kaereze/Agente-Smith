"""Quando um teste falha no GitHub, o nome dele precisa aparecer na página da conferência: o registro completo pede login (23/12/2026)."""
import os
import subprocess
import sys
from pathlib import Path


def _rodar(pasta, no_github):
    (pasta / "test_quebrado.py").write_text("def test_quebra():\n    assert False, 'deu 100% errado'\n", encoding="utf-8")
    amb = {**os.environ, "GITHUB_ACTIONS": "true" if no_github else "", "PYTHONPATH": str(Path(__file__).parent)}
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "aviso_github", "-p", "no:cacheprovider", str(pasta)],
                       cwd=pasta, env=amb, capture_output=True, text=True, encoding="utf-8", errors="replace")
    assert "1 failed" in r.stdout, r.stdout + r.stderr   # o teste quebrado rodou mesmo, com o plugin carregado
    return [linha for linha in r.stdout.splitlines() if linha.startswith("::error")]


def test_no_github_o_teste_que_falhou_vira_aviso(tmp_path):
    avisos = _rodar(tmp_path, no_github=True)
    assert len(avisos) == 1
    assert "test_quebrado.py::test_quebra" in avisos[0]
    assert "100%25" in avisos[0]   # o GitHub lê "%" como código: tem de ir como %25


def test_fora_do_github_nao_muda_nada(tmp_path):
    assert _rodar(tmp_path, no_github=False) == []
