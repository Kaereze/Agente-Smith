"""Vigia do servidor central (30/11/2026): banco travado encerra o programa e grava onde estava; quem cuida liga de novo."""
import subprocess
import sys
import textwrap
import threading
from pathlib import Path

from servidor_central import vigia

RAIZ = Path(__file__).resolve().parent.parent


def _rodar(corpo, registro, tempo=60):
    codigo = textwrap.dedent(f"""
        import sys, threading, time
        sys.path.insert(0, {str(RAIZ / 'src')!r})
        from servidor_central import vigia
        from servidor_central.armazem import Armazem
        armazem = Armazem()
    """) + textwrap.dedent(corpo).replace("REGISTRO", repr(str(registro)))
    return subprocess.run([sys.executable, "-c", codigo], capture_output=True, text=True, timeout=tempo)


def test_banco_preso_encerra_o_programa_e_grava_onde_cada_fio_estava(tmp_path):
    registro = tmp_path / "travamentos.log"
    r = _rodar("""
        def prender():
            with armazem._tranca:
                time.sleep(60)
        threading.Thread(target=prender, daemon=True).start()
        time.sleep(0.3)
        vigia.iniciar(armazem, REGISTRO, limite=2, passo=0.2)
        time.sleep(30)
        print("continuou")
    """, registro)
    assert r.returncode != 0 and "continuou" not in r.stdout
    texto = registro.read_text(encoding="utf-8")
    assert "vigia ligado" in texto and "prender" in texto


def test_banco_livre_o_programa_segue(tmp_path):
    r = _rodar("""
        vigia.iniciar(armazem, REGISTRO, limite=2, passo=0.2)
        time.sleep(4)
        print("continuou")
    """, tmp_path / "travamentos.log")
    assert r.returncode == 0 and "continuou" in r.stdout


def _ferramenta():
    import importlib.util
    spec = importlib.util.spec_from_file_location("rodar_central_vigia", RAIZ / "ferramentas" / "rodar_servidor_central.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_religa_o_que_parou_depois_de_servir_e_desiste_do_que_nem_subiu():
    f = _ferramenta()
    relogio = [0.0]
    saidas = [(3600, 1), (600, 1), (1, "porta ocupada")]   # (segundos no ar, código)
    anotado = []

    def rodar(_comando):
        durou, codigo = saidas.pop(0)
        relogio[0] += durou
        return codigo

    assert f.cuidar(["x"], rodar=rodar, relogio=lambda: relogio[0], dormir=lambda s: None, anotar=anotado.append) == "porta ocupada"
    assert len(anotado) == 2 and not saidas


def test_vigia_devolve_o_wal_de_tempos_em_tempos(tmp_path):
    """09/12/2026: sem isto o WAL só cresce (20 MB achados depois de só 9 dias) — toda leitura fica mais pesada."""
    chamadas = []

    class ArmazemFalso:
        def conferir_trava(self):
            return []

        def checkpoint(self):
            chamadas.append(1)

    parar = threading.Event()
    relogio = [0.0]

    def tempo():
        relogio[0] += 1
        if relogio[0] > 25:
            parar.set()
        return relogio[0]

    with open(tmp_path / "travamentos.log", "a", encoding="utf-8") as registro:
        vigia.vigiar(ArmazemFalso(), registro, limite=1000, passo=0, parar=parar, checkpoint_a_cada=10, relogio=tempo)

    assert len(chamadas) >= 2   # pelo menos em 10 e em 20 "segundos" simulados


def test_vigia_segue_vivo_se_o_checkpoint_falhar(tmp_path):
    """Erro no checkpoint (banco ocupado bem naquela hora, por exemplo) nunca derruba o vigia: tenta de novo depois."""
    class ArmazemQuebrado:
        def conferir_trava(self):
            return []

        def checkpoint(self):
            raise RuntimeError("banco ocupado")

    parar = threading.Event()
    relogio = [0.0]

    def tempo():
        relogio[0] += 1
        if relogio[0] > 15:
            parar.set()
        return relogio[0]

    registro = tmp_path / "travamentos.log"
    with open(registro, "a", encoding="utf-8") as f:
        vigia.vigiar(ArmazemQuebrado(), f, limite=1000, passo=0, parar=parar, checkpoint_a_cada=10, relogio=tempo)   # não levanta

    assert "checkpoint do WAL falhou" in registro.read_text(encoding="utf-8")


def test_instalador_usa_prioridade_normal():
    assert "-Priority 4" in (RAIZ / "Automacoes" / "agendar_servidor_central.ps1").read_text(encoding="utf-8")


def test_o_servidor_liga_o_vigia_ao_subir(tmp_path):
    r = _rodar("""
        import os, urllib.request
        from servidor_central import servidor
        os.environ.update(CENTRAL_TOKEN="t" * 32, CENTRAL_BANCO=str(PASTA / "central.sqlite"), CENTRAL_PORTA="0")
        original, criados = servidor.servir, []
        def so_neste_pc(a, token, porta):
            criados.append(original(a, token, porta, "127.0.0.1"))
            return criados[0]
        servidor.servir = so_neste_pc
        threading.Thread(target=servidor.main, daemon=True).start()
        while not criados:
            time.sleep(0.05)
        print(urllib.request.urlopen("http://127.0.0.1:%d/v1/saude" % criados[0].server_address[1], timeout=10).status)
        time.sleep(0.3)
    """.replace("PASTA", f"__import__('pathlib').Path({str(tmp_path)!r})"), tmp_path / "nao_usado")
    assert r.returncode == 0 and "200" in r.stdout, r.stderr
    assert "vigia ligado" in (tmp_path / "travamentos.log").read_text(encoding="utf-8")
