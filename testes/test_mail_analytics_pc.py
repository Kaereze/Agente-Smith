"""Recuperar dias do Mail Analytics pelo Painel: só datas válidas, um programa fixo, um pedido por vez. Nada de verdade é executado."""
import datetime

import pytest

from painel import mail_analytics_pc as ma

HOJE = datetime.date(2026, 12, 3)


@pytest.fixture(autouse=True)
def _sem_tarefas_de_verdade(monkeypatch):
    """A busca de pasta lê as tarefas agendadas do PC; nos testes, nenhuma (o teste da leitura usa a função guardada)."""
    monkeypatch.setattr(ma, "_pastas_das_tarefas", lambda *a, **k: [])
    monkeypatch.setattr(ma, "_texto_das_tarefas", lambda *a, **k: "")


def instalado(tmp_path):
    (tmp_path / ".venv" / "Scripts").mkdir(parents=True)
    (tmp_path / ".venv" / "Scripts" / "python.exe").write_text("")
    (tmp_path / "robo.py").write_text("")
    return tmp_path


def ontem(n=1):
    return (datetime.date.today() - datetime.timedelta(days=n)).isoformat()


def test_datas_do_pedido_valem_so_no_passado_e_com_limite():
    dias = ma.datas_do_pedido("mail_dias 2026-11-26 2026-12-01", HOJE)
    assert [f"{d:%d/%m}" for d in dias] == ["26/11", "27/11", "28/11", "29/11", "30/11", "01/12"]
    for ruim in ("mail_dias 2026-12-01 2026-11-26", "mail_dias 2026-12-03 2026-12-03", "mail_dias 2026-01-01 2026-01-02",
                 "mail_dias 2026-11-01 2026-11-20", "mail_dias 2026-11-26", "mail_dias 2026-11-26 2026-12-01 & calc",
                 "mail_dias 2026-13-01 2026-13-02", "atualizar"):
        with pytest.raises(ValueError):
            ma.datas_do_pedido(ruim, HOJE)


def test_roda_um_dia_de_cada_vez_e_conta_os_que_falharam(tmp_path):
    chamadas, fim = [], []

    def executar(pasta, dia):
        chamadas.append((pasta, dia.isoformat()))
        return 1 if len(chamadas) == 2 else 0
    texto = ma.recuperar(f"mail_dias {ontem(3)} {ontem(1)}", instalado(tmp_path), executar, fim.append, em_segundo_plano=False)
    assert texto.startswith("comecei a recuperar 3 dia(s)") and [d for _, d in chamadas] == [ontem(3), ontem(2), ontem(1)]
    assert "2 de 3" in fim[0] and "falhou" in fim[0]


def test_sem_o_programa_ou_com_um_pedido_em_andamento_nao_faz(tmp_path):
    pedido = f"mail_dias {ontem(1)} {ontem(1)}"
    assert "não está instalado" in ma.recuperar(pedido, tmp_path / "nada", lambda *_: 0, em_segundo_plano=False)
    pasta = instalado(tmp_path)
    assert ma._rodando.acquire(blocking=False)
    try:
        assert "já há uma recuperação" in ma.recuperar(pedido, pasta, lambda *_: 0, em_segundo_plano=False)
    finally:
        ma._rodando.release()
    assert ma.recuperar("mail_dias x y", pasta, lambda *_: 0).startswith("não fiz")


def test_o_comando_executado_e_so_o_robo_do_mail_analytics_sem_shell(tmp_path, monkeypatch):
    visto = {}

    def falso_run(args, **kw):
        visto.update(args=args, **kw)

        class R:
            returncode = 0
        return R()
    monkeypatch.setattr(ma.subprocess, "run", falso_run)
    assert ma._executar(instalado(tmp_path), datetime.date(2026, 11, 26)) == 0
    assert visto["args"][1:] == ["robo.py", "--data=2026-11-26"] and visto["args"][0].endswith("python.exe") and not visto.get("shell")


def _linha(quando, id_c, para, resposta="", comando="mail_dias 2026-12-04 2026-12-04"):
    return [quando, id_c, para, comando, "João (PC)", resposta]


def test_controle_mostra_a_situacao_de_cada_pedido_e_deixa_o_so_painel_de_fora():
    agora = datetime.datetime(2026, 12, 5, 10, 0)
    cab = ["Quando", "ID", "Para", "Comando", "Por", "Resposta"]
    linhas = [cab,
              _linha("2026-12-05T09:50:00", "A", "PC-A"), _linha("2026-12-05T09:51:00", "A", "PC-A", "comecei a recuperar 1 dia(s)"),
              _linha("2026-12-05T09:58:00", "A", "PC-A", "Mail Analytics: 1 de 1 dia(s) rodado(s)"),
              _linha("2026-12-05T09:59:00", "B", "PC-B"),
              _linha("2026-12-05T07:00:00", "C", "PC-C"),
              _linha("2026-12-05T09:00:00", "D", "PC-D"), _linha("2026-12-05T09:01:00", "D", "PC-D", "comando desconhecido"),
              _linha("2026-12-05T09:00:00", "E", "PC-A", comando="atualizar")]
    pcs = [{"pc": f"PC-{x}", "agente": f"Agente {x}", "papel": "conferente", "online": x != "C"} for x in "ABCD"]
    pcs.append({"pc": "NOTE", "agente": "Servidor", "papel": "so_painel", "online": True})
    r = ma.controle(linhas, pcs, 30, agora)
    assert list(r["agentes"]) == ["Agente A", "Agente B", "Agente C", "Agente D"]
    assert [r["agentes"][f"Agente {x}"]["pedido"]["situacao"] for x in "ABCD"] == ["feito", "esperando", "sem_resposta", "falhou"]
    assert "atualizado" in r["agentes"]["Agente D"]["pedido"]["texto"] and len(r["pedidos"]) == 4


def test_pedido_que_comecou_e_nao_avisou_o_fim_nao_trava_o_botao():
    linhas = [[], _linha("2026-12-05T08:00:00", "A", "PC-A"), _linha("2026-12-05T08:01:00", "A", "PC-A", "comecei a recuperar 1 dia(s)")]
    assert ma.pedidos(linhas, 30, datetime.datetime(2026, 12, 5, 8, 20))[0]["situacao"] == "rodando"
    assert ma.pedidos(linhas, 30, datetime.datetime(2026, 12, 5, 9, 0))[0]["situacao"] == "sem_resposta"


def test_pedido_a_varios_agentes_so_vai_para_pc_ligado():
    from painel import rotas_api
    pedidos = []

    class Estado:
        def pcs(self):
            return [{"pc": "PC-A", "agente": "A", "papel": "conferente", "online": True},
                    {"pc": "PC-B", "agente": "B", "papel": "conferente", "online": False},
                    {"pc": "NOTE", "agente": "S", "papel": "so_painel", "online": True}]

        def pedir_comando(self, para, comando, por):
            pedidos.append(para)

    class Contexto:
        estado, pc = Estado(), "PC-A"

        def e_admin(self):
            return True

        def agente(self):
            return "João"
    r = rotas_api._mail_recuperar(Contexto(), {"agentes": ["A", "B", "S"], "de": ontem(), "ate": ontem()})
    assert pedidos == ["PC-A"] and r["enviados"] == ["A"] and [f["agente"] for f in r["falhas"]] == ["B", "S"]


# ---- atualizar o código do Mail Analytics pela rede (06/12/2026) ----

class _Git:
    """Finge o git: guarda os comandos e devolve a versão antes/depois do pull."""
    def __init__(self, pull_ok=True):
        self.comandos, self.pull_ok, self.versoes = [], pull_ok, ["938fc12", "8ba7129"]

    def __call__(self, cmd, **kw):
        import types
        self.comandos.append(cmd[1:])
        if cmd[-1] == "HEAD":
            return types.SimpleNamespace(returncode=0, stdout=self.versoes.pop(0) + "\n", stderr="")
        if self.pull_ok:
            return types.SimpleNamespace(returncode=0, stdout="Fast-forward\n 9 files changed\n", stderr="")
        return types.SimpleNamespace(returncode=1, stdout="", stderr="fatal: Not possible to fast-forward, aborting.")


def test_atualizar_roda_so_o_pull_fixo_na_pasta_do_mail_analytics(tmp_path):
    (tmp_path / ".git").mkdir()
    git = _Git()
    r = ma.atualizar_aqui(tmp_path, rodar=git)
    assert r["antes"] == "938fc12" and r["depois"] == "8ba7129" and "erro" not in r
    assert git.comandos == [["-C", str(tmp_path), "rev-parse", "--short", "HEAD"], ["-C", str(tmp_path), "pull", "--ff-only"],
                            ["-C", str(tmp_path), "rev-parse", "--short", "HEAD"]]


def test_atualizar_com_alteracao_local_nao_atropela_e_avisa(tmp_path):
    (tmp_path / ".git").mkdir()
    r = ma.atualizar_aqui(tmp_path, rodar=_Git(pull_ok=False))
    assert "fast-forward" in r["erro"]


def test_atualizar_sem_copia_do_github_nao_roda_nada(tmp_path):
    git = _Git()
    r = ma.atualizar_aqui(tmp_path, rodar=git)
    assert "sem .git" in r["erro"] and git.comandos == []


def test_atualizar_acha_o_mail_analytics_na_area_de_trabalho(tmp_path, monkeypatch):
    pasta = tmp_path / "Desktop" / "Mail Analitycs"
    (pasta / ".git").mkdir(parents=True)
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    monkeypatch.setattr(ma, "PASTA", tmp_path / "nao_existe")
    assert ma.atualizar_aqui(rodar=_Git())["pasta"] == str(pasta)


def test_frase_da_atualizacao():
    assert "8ba7129" in ma.frase_da_atualizacao({"antes": "938fc12", "depois": "8ba7129"})
    assert "já estava" in ma.frase_da_atualizacao({"antes": "8ba7129", "depois": "8ba7129"})
    assert "não atualizou" in ma.frase_da_atualizacao({"erro": "sem .git"})


def test_mail_atualizar_e_um_comando_aceito_pela_comandos_pc():
    from rede import rede_pcs
    assert ma.COMANDO_ATUALIZAR in rede_pcs.COMANDOS


def test_recuperar_acha_o_mail_analytics_na_area_de_trabalho(tmp_path, monkeypatch):
    # 06/12/2026: no PC da Clara ele não está em C:\MailAnalytics
    pasta = instalado(tmp_path / "Desktop" / "Mail Analitycs")
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    monkeypatch.setattr(ma, "PASTA", tmp_path / "nao_existe")
    rodados = []
    texto = ma.recuperar(f"mail_dias {ontem()} {ontem()}", executar=lambda p, d: rodados.append(p) or 0, em_segundo_plano=False)
    assert texto.startswith("comecei") and rodados == [pasta]


# ---- converter um Mail Analytics solto (sem .git) em cópia do GitHub (06/12/2026, PC da Camila) ----

def _git_real(*args, cwd=None):
    import subprocess
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True).stdout.strip()


def test_converter_com_git_de_verdade_mantem_config_local_e_faz_copia(tmp_path, monkeypatch):
    import shutil
    if not shutil.which("git"):
        pytest.skip("sem git neste PC")
    origem = tmp_path / "origem"
    origem.mkdir()
    _git_real("init", "-q", "-b", "master", cwd=origem)
    (origem / "robo.py").write_text("versao nova\n")
    (origem / "requirements.txt").write_text("")
    _git_real("add", ".", cwd=origem)
    _git_real("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "v2", cwd=origem)
    monkeypatch.setattr(ma, "REPOSITORIO", str(origem))

    solto = tmp_path / "MailAnalytics"
    (solto / "config").mkdir(parents=True)
    (solto / "robo.py").write_text("versao velha\n")
    (solto / "config" / "maquina.json").write_text('{"operador": "Camila"}')   # do PC, o git não guarda

    ok, texto = ma.converter_para_git(solto, hoje=datetime.date(2026, 12, 6))

    assert ok, texto
    assert (solto / "robo.py").read_text() == "versao nova\n"
    assert (solto / "config" / "maquina.json").read_text() == '{"operador": "Camila"}'
    assert (tmp_path / "MailAnalytics_antes_do_git_20261206" / "robo.py").read_text() == "versao velha\n"
    assert _git_real("status", "-sb", cwd=solto).startswith("## master...origin/master")


def test_converter_recusa_pasta_que_ja_e_do_github(tmp_path):
    (tmp_path / "robo.py").write_text("")
    (tmp_path / ".git").mkdir()
    ok, texto = ma.converter_para_git(tmp_path, rodar=lambda *a, **k: (_ for _ in ()).throw(AssertionError("rodou")))
    assert not ok and "já é cópia" in texto


def test_converter_sem_copia_de_seguranca_nao_mexe_em_nada(tmp_path):
    import types
    (tmp_path / "robo.py").write_text("")
    chamados = []

    def rodar(cmd, **k):
        chamados.append(cmd[0])
        return types.SimpleNamespace(returncode=16, stdout="", stderr="acesso negado")
    ok, texto = ma.converter_para_git(tmp_path, rodar=rodar)
    assert not ok and "cópia de segurança falhou" in texto and chamados == ["robocopy"]


def test_converter_e_comando_aceito():
    from rede import rede_pcs
    assert ma.COMANDO_CONVERTER in rede_pcs.COMANDOS


_PASTAS_DAS_TAREFAS = ma._pastas_das_tarefas
_TEXTO_DAS_TAREFAS = ma._texto_das_tarefas


def test_pastas_das_tarefas_le_o_caminho_dos_argumentos(monkeypatch):
    monkeypatch.setattr(ma, "_texto_das_tarefas", _TEXTO_DAS_TAREFAS)
    import types
    saida = (r'wscript.exe //B "D:\Robos\Mail Analytics\.Bat\_rodar_oculto.vbs" "D:\Robos\Mail Analytics\.Bat\executar_robo_agendado.bat" '
             "\n"
             r'wscript.exe //B "D:\Robos\Mail Analytics\.Bat\_rodar_oculto.vbs" "D:\Robos\Mail Analytics\.Bat\escutar_comando.bat" '
             "\n")
    achadas = _PASTAS_DAS_TAREFAS(lambda *a, **k: types.SimpleNamespace(stdout=saida, returncode=0))
    assert [str(p) for p in achadas] == [r"D:\Robos\Mail Analytics"]


def test_pastas_das_tarefas_le_a_pasta_de_inicio_quando_chama_o_python_direto(monkeypatch):
    monkeypatch.setattr(ma, "_texto_das_tarefas", _TEXTO_DAS_TAREFAS)
    import types
    saida = r"C:\Python314\python.exe robo.py|C:\Users\camila\Documents\MA" + "\n"
    achadas = _PASTAS_DAS_TAREFAS(lambda *a, **k: types.SimpleNamespace(stdout=saida, returncode=0))
    assert [str(p) for p in achadas] == [r"C:\Users\camila\Documents\MA"]


def test_nao_achei_mostra_o_que_as_tarefas_dizem(monkeypatch):
    monkeypatch.setattr(ma, "_texto_das_tarefas", lambda *a, **k: r"wscript.exe x.vbs|E:\Coisa" + "\n")
    assert r"tarefas: wscript.exe x.vbs|E:\Coisa" in ma._nao_achei()


def test_acha_a_pasta_mails_analytcs_do_pc_da_camila(tmp_path, monkeypatch):
    pasta = instalado(tmp_path / "Desktop" / "Mails Analytcs")
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    monkeypatch.setattr(ma, "PASTA", tmp_path / "nao_existe")
    assert pasta in ma._pastas_possiveis()


# ---- simular a coleta (06/12/2026) ----

def test_data_da_simulacao():
    hoje = datetime.date(2026, 12, 6)
    assert ma.data_da_simulacao("mail_simular", hoje) == datetime.date(2026, 12, 5)
    assert ma.data_da_simulacao("mail_simular 2026-12-04", hoje) == datetime.date(2026, 12, 4)
    for ruim in ("mail_simular 2026-12-06", "mail_simular 2026-10-01", "mail_simular amanha", "mail_simular 2026-02-30"):
        with pytest.raises(ValueError):
            ma.data_da_simulacao(ruim, hoje)


def test_simular_roda_o_simulador_do_mail_analytics_e_devolve_o_resumo(tmp_path, monkeypatch):
    pasta = instalado(tmp_path / "Desktop" / "Mail Analitycs")
    (pasta / "src").mkdir()
    (pasta / "src" / "simular_coleta.py").write_text("")
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    monkeypatch.setattr(ma, "PASTA", tmp_path / "nao_existe")
    fim = []
    texto = ma.simular("mail_simular", ao_terminar=fim.append, rodar=lambda p, d: f"SIMULAÇÃO OK em {p.name}", em_segundo_plano=False)
    assert texto.startswith("comecei a simular") and fim == ["Mail Analytics: SIMULAÇÃO OK em Mail Analitycs"]


def test_simular_sem_o_simulador_pede_para_atualizar(tmp_path, monkeypatch):
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    monkeypatch.setattr(ma, "PASTA", tmp_path / "nao_existe")
    assert "mail_atualizar" in ma.simular("mail_simular", em_segundo_plano=False)


def test_simular_e_comando_aceito():
    from rede import rede_pcs
    assert ma.COMANDO_SIMULAR in rede_pcs.COMANDOS
