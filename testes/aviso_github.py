"""No GitHub, o nome de cada teste que falhar aparece como aviso na página da conferência (o registro completo pede login).

O repositório é visível para quem tiver o endereço: só entram o nome do teste e a primeira linha do erro, e os testes usam dado inventado.
"""
import os


def _escapar(texto):
    return texto.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def pytest_terminal_summary(terminalreporter):
    if os.environ.get("GITHUB_ACTIONS") != "true":
        return
    for rel in terminalreporter.stats.get("failed", []) + terminalreporter.stats.get("error", []):
        linhas = str(getattr(getattr(rel.longrepr, "reprcrash", None), "message", None) or rel.longrepr or "").splitlines()
        terminalreporter.write_line(f"::error::{_escapar(f'{rel.nodeid} - {linhas[0][:300] if linhas else str()}')}")
