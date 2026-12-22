"""EDITAR_TELA_EM_CASA.bat (ferramentas/tela_em_casa.py): a demonstração de casa não encosta no Painel já aberto nem na pasta estado/."""
import json
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PERGUNTA = """
import json, sys
from pathlib import Path
import tela_em_casa
painel = tela_em_casa.carregar_painel(Path(sys.argv[1]))
from painel import cache_estado, estado_painel, identidade_pc, laco_fundo, registros, rotas_nfse
from sistema import armazem
print(json.dumps({"porta": painel.PORTA, "pastas": [str(p) for p in (
    armazem.raiz(), cache_estado.CAMINHO_CACHE, estado_painel.CAMINHO_CANCELADAS, identidade_pc.CAMINHO_PREFS, laco_fundo.PASTA_ESTADO,
    registros.PASTA_LOGS, rotas_nfse.PASTA_ESTADO, painel.CAMINHO_VERSAO, painel.PASTA_LOGS)]}))
"""


def test_a_demonstracao_de_casa_usa_outra_porta_e_outra_pasta(tmp_path):
    """Roda noutro processo: neste, os módulos do Painel já foram carregados com as pastas de sempre."""
    r = subprocess.run([sys.executable, "-c", PERGUNTA, str(tmp_path)], cwd=RAIZ / "ferramentas", capture_output=True, text=True,
                       encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    achado = json.loads(r.stdout.splitlines()[-1])
    assert achado["porta"] not in (8765, 8766, 8780)   # o Painel, a rede entre os PCs e a tela de emissão
    fora = [p for p in achado["pastas"] if not Path(p).is_relative_to(tmp_path)]
    assert not fora, fora
