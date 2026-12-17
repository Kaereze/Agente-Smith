"""Regras de nova tentativa do robô de envio: dono desligado volta a cada rodada, erro definitivo pára, passageiro espera cada vez mais."""
import datetime
from types import SimpleNamespace

from emails import retentativa
from emails.envio_pc_dono import NaoEnviado
from emails.retentativa import DEFINITIVO, DONO_DESLIGADO, PASSAGEIRO, Retentativas

T0 = datetime.datetime(2026, 12, 17, 10, 0, 0)


def _r(tmp_path):
    return Retentativas(str(tmp_path / "retentativas.json"))


def test_classificacao_pelo_que_o_erro_diz():
    assert retentativa.classificar(NaoEnviado("o PC dono da caixa x (PC1) está desligado (ou com o Painel fechado)")) == DONO_DESLIGADO
    assert retentativa.classificar(NaoEnviado("o PC dono (PC1) não mandou (HTTP 403)")) == DEFINITIVO
    assert retentativa.classificar(NaoEnviado("o PC dono (PC1) não mandou (HTTP 413)")) == DEFINITIVO
    assert retentativa.classificar(NaoEnviado("não consegui ler a aba PCs (timeout)")) == PASSAGEIRO
    assert retentativa.classificar(NaoEnviado("o PC dono (PC1) não mandou (HTTP 404: ainda sem a versão nova do Painel)")) == PASSAGEIRO


def test_dono_desligado_nao_conta_nem_espera(tmp_path):
    r = _r(tmp_path)
    for i in range(10):
        r.falhou("k", NaoEnviado("o PC dono está desligado"), T0 + datetime.timedelta(minutes=i))
    assert r.pode_enviar("k", T0 + datetime.timedelta(minutes=11)) == (True, "")


def test_passageiro_espera_5_30_60_240_e_na_quinta_para(tmp_path):
    r = _r(tmp_path)
    agora = T0
    for espera in (5, 30, 60, 240):
        _, frase = r.falhou("k", NaoEnviado("rede caiu"), agora)
        assert f"{espera} min" in frase
        antes = agora + datetime.timedelta(minutes=espera - 1)
        assert r.pode_enviar("k", antes)[0] is False                      # ainda esperando
        agora = agora + datetime.timedelta(minutes=espera)
        assert r.pode_enviar("k", agora) == (True, "")                     # prazo vencido: tenta
    _, frase = r.falhou("k", NaoEnviado("rede caiu"), agora)                # 5ª falha
    assert "Parei de tentar" in frase
    assert r.pode_enviar("k", agora + datetime.timedelta(hours=3))[0] is False


def test_definitivo_para_na_hora_e_a_marca_vence_em_24h(tmp_path):
    r = _r(tmp_path)
    _, frase = r.falhou("k", NaoEnviado("o PC dono não mandou (HTTP 403)"), T0)
    assert "Parei de tentar" in frase and r.pode_enviar("k", T0 + datetime.timedelta(hours=5))[0] is False
    r.falhou("outra", NaoEnviado("rede"), T0 + datetime.timedelta(hours=25))   # gravar limpa o que passou de 24 h
    assert r.pode_enviar("k", T0 + datetime.timedelta(hours=25)) == (True, "")


def test_deu_certo_apaga_a_marca(tmp_path):
    r = _r(tmp_path)
    r.falhou("k", NaoEnviado("rede"), T0)
    assert r.pode_enviar("k", T0)[0] is False
    r.deu_certo("k")
    assert r.pode_enviar("k", T0) == (True, "")


def test_a_chave_vem_das_solicitacoes_e_nao_do_codigo():
    def sol(c):
        return SimpleNamespace(chave=("planilha", "aba", c, "h@x.com", "ass"))
    a = SimpleNamespace(codigo="NF-1", solicitacoes=[sol("1"), sol("2")])
    b = SimpleNamespace(codigo="NF-2", solicitacoes=[sol("2"), sol("1")])
    c = SimpleNamespace(codigo="NF-1", solicitacoes=[sol("3")])
    assert retentativa.chave_do_email(a) == retentativa.chave_do_email(b) != retentativa.chave_do_email(c)


def test_arquivo_ilegivel_nao_derruba_nada(tmp_path):
    (tmp_path / "retentativas.json").write_text("{quebrado", encoding="utf-8")
    assert _r(tmp_path).pode_enviar("k", T0) == (True, "")
