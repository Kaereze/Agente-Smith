"""A nota vai como resposta dentro da conversa do hóspede (aba Enviar, 14/12/2026). Dados inventados."""
import time

from emails import envio_nf as en
from painel import nfse_conversa
from test_correio_acoes import SEM_FORM, _espelho_do_dono, _servico
from test_envio_nf import CAIXA, Relogio, _ler, _prep

CEC = "notafiscal@cecomtur.com"
ANA = "ana@exemplo.com"


def _e(i, quando, assunto="Reserva 1234", de=ANA, para=CEC, caixa=CEC, pasta="entrada"):
    return {"id": i, "quando": quando, "assunto": assunto, "de": de, "para": para, "caixa": caixa, "pasta": pasta, "hotel": "", "nome": ""}


def test_sugere_o_email_mais_novo_da_conversa_do_pedido():
    pedido = _e("p", "2026-12-01T10:00:00")
    achados = [_e("r", "2026-12-02T10:00:00", "RE: Reserva 1234", de=CEC, para=ANA, pasta="enviado"),
               _e("outra", "2026-12-05T10:00:00", "Orçamento de evento")]
    r = nfse_conversa.escolher(achados, pedido, ANA)
    assert r["sugerido"] == "r"
    assert [e["id"] for e in r["lista"]] == ["outra", "r", "p"]


def test_formulario_do_emissor_prefere_a_conversa_do_hospede():
    formulario = _e("f", "2026-12-03T10:00:00", "Novo formulário", de="emissor@exemplo.com")
    r = nfse_conversa.escolher([_e("h", "2026-12-01T10:00:00")], formulario, ANA)
    assert r["sugerido"] == "h"
    assert nfse_conversa.escolher([], formulario, ANA)["sugerido"] == "f"


def test_quem_so_cita_o_hospede_outro_hotel_e_excluido_nao_sao_sugeridos():
    achados = [_e("cita", "2026-12-04T10:00:00", de="recepcao@exemplo.com"),
               _e("outro", "2026-12-05T10:00:00", caixa="notafiscal@ondina.com"),
               _e("lixo", "2026-12-06T10:00:00", pasta="excluido")]
    r = nfse_conversa.escolher(achados, None, ANA)
    assert r["sugerido"] == ""
    assert [e["id"] for e in r["lista"]] == ["cita"]


def _responder(planilha, cfg, confere, entry="ENTRY-ACHADO", id_email="fora-do-espelho"):
    feitos = []
    dono = _servico(planilha, cfg, "PC-BERNARDO", [CAIXA], feitos, Relogio())
    dono.entry_confere = confere
    dono.tick(_ler(planilha), "Bernardo")
    r = dono.pedir(SEM_FORM, ANA, "RE: Reserva", CAIXA, [], "João", mensagem="Segue", responder=id_email, entry=entry)
    for _ in range(100):
        if dono.locais.get(r["id"], {}).get("estado") in ("enviado", "falhou"):
            break
        time.sleep(0.02)
    return feitos, dono.locais[r["id"]]["estado"]


def test_resposta_a_email_achado_pela_pesquisa_usa_o_entry_conferido(cfg, planilha, tmp_path, monkeypatch):
    _espelho_do_dono(tmp_path, monkeypatch)
    _prep(planilha)
    feitos, estado = _responder(planilha, cfg, lambda i, e, c: True)
    assert estado == "enviado" and feitos[0][6]["responder_a"] == "ENTRY-ACHADO"


def test_original_sumido_nao_vira_email_novo(cfg, planilha, tmp_path, monkeypatch):
    _espelho_do_dono(tmp_path, monkeypatch)
    _prep(planilha)
    feitos, estado = _responder(planilha, cfg, lambda i, e, c: False)
    assert estado == "falhou" and feitos == []
