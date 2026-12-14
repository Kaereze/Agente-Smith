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


def _achados(*pares):
    return list(pares)


def test_sugere_o_email_mais_novo_da_conversa_do_pedido():
    pedido = _e("p", "2026-12-01T10:00:00")
    achados = _achados(("email", _e("r", "2026-12-02T10:00:00", "RE: Reserva 1234", de=CEC, para=ANA, pasta="enviado")),
                       ("email", _e("outra", "2026-12-05T10:00:00", "Orçamento de evento")))
    r = nfse_conversa.escolher(achados, pedido, ANA)
    assert r["sugerido"] == "r"


def test_mensagem_da_pessoa_vem_antes_do_formulario_mesmo_com_a_nota_para_a_empresa():
    formulario = _e("f", "2026-12-03T10:00:00", "Novo formulário", de="emissor@exemplo.com")
    dela = _e("h", "2026-12-01T10:00:00", "Re:", de="mariasouzalima@exemplo.com")
    dela["nome"] = "Maria Souza Lima"
    r = nfse_conversa.escolher([("documento", dela), ("documento", formulario)], formulario, "financeiro@empresa.example", "Maria de Souza")
    assert r["sugerido"] == "h"
    assert r["lista"][0]["motivo"] == "CPF/CNPJ na mensagem"
    assert nfse_conversa.escolher([], formulario, ANA)["sugerido"] == "f"


def test_so_nome_parecido_nao_escolhe_sozinho():
    parecido = _e("n", "2026-12-01T10:00:00", de="maria.souza@exemplo.com")
    r = nfse_conversa.escolher([("nome", parecido)], None, "", "Maria Souza")
    assert r["sugerido"] == "" and r["lista"][0]["motivo"] == "nome parecido"
    assert nfse_conversa.nome_bate(_e("x", "", de="maria@exemplo.com"), "Maria Souza") is False


def test_duas_pessoas_com_o_mesmo_nome_nao_escolhe():
    um = _e("1", "2026-12-01T10:00:00", de="maria.souza@exemplo.com")
    dois = _e("2", "2026-12-02T10:00:00", de="mariasouza2@exemplo.com")
    r = nfse_conversa.escolher([("documento", um), ("documento", dois)], None, "", "Maria Souza")
    assert r["sugerido"] == ""


def test_outro_hotel_e_excluido_ficam_de_fora():
    achados = _achados(("email", _e("outro", "2026-12-05T10:00:00", caixa="notafiscal@ondina.com")),
                       ("email", _e("lixo", "2026-12-06T10:00:00", pasta="excluido")))
    assert nfse_conversa.escolher(achados, None, ANA) == {"lista": [], "sugerido": ""}


def test_termos_da_pesquisa():
    t = nfse_conversa.termos(ANA, "111.444.777-35", "123456", "Maria de Souza")
    assert t == [("email", ANA), ("documento", "111.444.777-35"), ("documento", "11144477735"), ("reserva", "123456"),
                 ("nome", "maria"), ("nome", "maria souza")]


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


def test_nota_de_outro_hotel_so_procura_na_caixa_dele():
    cecomtur = {"id": "a", "pasta": "entrada", "caixa": "notafiscal@cecomtur.example", "de": "pessoa@exemplo.com", "quando": "2026-12-02"}
    outro = {**cecomtur, "id": "b", "caixa": "notafiscal@outrohotel.example"}
    achados = [("email", cecomtur), ("email", outro)]
    r = nfse_conversa.escolher(achados, para="pessoa@exemplo.com", caixa="Notafiscal@OutroHotel.example")
    assert [e["id"] for e in r["lista"]] == ["b"] and r["sugerido"] == "b"
    assert [e["id"] for e in nfse_conversa.escolher(achados, para="pessoa@exemplo.com")["lista"]] == ["a"]
