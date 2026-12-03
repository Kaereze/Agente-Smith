"""Recuperar dias do Mail Analytics pelo Painel: só datas válidas, um programa fixo, um pedido por vez. Nada de verdade é executado."""
import datetime

import pytest

from painel import mail_analytics_pc as ma

HOJE = datetime.date(2026, 12, 3)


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
