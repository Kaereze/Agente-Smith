"""Trava no servidor: nota enviada sem resposta (em dúvida) não é emitida de novo até o João resolver. Nada sai pela rede. Dados inventados."""
# ruff: noqa: F811
import json
from types import SimpleNamespace

import apoio_nfse  # noqa: F401
from test_nfse_nota_real import CHAVE, CNPJ, NOTA, Duble, _confirmar_sefin, _liberar, pc  # noqa: F401  (a fixture pc vem de lá)

from nfse import cliente, primeiro_teste, registro, tela

DOC = NOTA["tomador_doc"]


def _emitir_caindo(pc, monkeypatch):
    class Cai(Duble):
        def enviar(self, url, corpo):
            Duble.feitos.append(("POST", url))
            raise cliente.ErroRede("conexão caiu")
    Duble.feitos = []
    monkeypatch.setattr(cliente, "Cliente", Cai)
    monkeypatch.setattr("builtins.input", lambda *_: "EMITIR NOTA REAL")
    return primeiro_teste.main(["emitir", "--pfx", str(pc / "hotel.pfx"), "--dados", str(pc / "nota.json")])


def _emitir_normal(pc, monkeypatch):
    Duble.feitos = []
    monkeypatch.setattr(cliente, "Cliente", Duble)
    monkeypatch.setattr("builtins.input", lambda *_: "EMITIR NOTA REAL")
    return primeiro_teste.main(["emitir", "--pfx", str(pc / "hotel.pfx"), "--dados", str(pc / "nota.json")])


def test_nota_sem_resposta_bloqueia_a_mesma_nota_e_nao_envia_nada(pc, monkeypatch, capsys):
    _liberar(pc)
    _confirmar_sefin()
    assert _emitir_caindo(pc, monkeypatch) == 1
    assert len(registro.duvidas_abertas()) == 1
    capsys.readouterr()
    assert _emitir_normal(pc, monkeypatch) == 1
    saida = capsys.readouterr().out
    assert "RECUSADO" in saida and "em dúvida" in saida
    assert [m for m, _ in Duble.feitos] == ["GET"]  # só consultou o governo (404, recente: "espere"); não enviou nada
    assert "espere uns minutos" in saida
    assert "NÃO sei se a nota" not in saida         # o Painel não pode tomar a recusa por nova dúvida


def test_resolvida_pelo_joao_libera_e_a_nota_sai(pc, monkeypatch, capsys):
    _liberar(pc)
    _confirmar_sefin()
    _emitir_caindo(pc, monkeypatch)
    assert registro.resolver_duvidas(CNPJ, DOC, "143.05") == 1
    assert registro.duvidas_abertas() == []
    assert _emitir_normal(pc, monkeypatch) == 0     # saiu (o dublê responde 201)
    assert [m for m, _ in Duble.feitos].count("POST") == 1


def test_valor_ou_documento_ou_hotel_diferentes_nao_sao_bloqueados(pc, monkeypatch):
    _liberar(pc)
    _confirmar_sefin()
    _emitir_caindo(pc, monkeypatch)
    assert registro.duvida_para(CNPJ, DOC, "143,05")
    assert registro.duvida_para(CNPJ, DOC, "143.06") is None
    assert registro.duvida_para(CNPJ, "11222333000181", "143.05") is None
    assert registro.duvida_para("44555666000100", DOC, "143.05") is None


def test_resolver_duas_vezes_e_inofensivo_e_o_arquivo_so_cresce(pc, monkeypatch):
    _liberar(pc)
    _confirmar_sefin()
    _emitir_caindo(pc, monkeypatch)
    assert registro.resolver_duvidas(CNPJ, DOC, "143.05") == 1
    assert registro.resolver_duvidas(CNPJ, DOC, "143.05") == 0
    assert (registro.PASTA_REAL / registro.ARQ_RESOLVIDAS).read_text(encoding="utf-8").count("DPS") == 1


def test_rota_de_resolver_do_servidor_usa_o_cnpj_do_hotel(pc, monkeypatch):
    _liberar(pc)
    _confirmar_sefin()
    _emitir_caindo(pc, monkeypatch)
    servidor = SimpleNamespace(arquivos={"cecomtur": pc / "nota.json"}, raiz=None)
    assert tela.resolver_duvida({"hotel": "cecomtur", "documento": "111.444.777-35", "valor": "143,05"}, servidor) == {"ok": True, "fechadas": 1}
    assert tela.resolver_duvida({"hotel": "nao-existe", "documento": DOC, "valor": "1"}, servidor)["ok"] is False


def _com_consulta(monkeypatch, status, corpo):
    class Consulta(Duble):
        def consultar(self, metodo, url):
            Duble.feitos.append((metodo, url))
            return cliente.Resposta(status, json.dumps(corpo) if corpo is not None else "", corpo)
    Duble.feitos = []
    monkeypatch.setattr(cliente, "Cliente", Consulta)
    monkeypatch.setattr("builtins.input", lambda *_: "EMITIR NOTA REAL")


def _de_novo(pc):
    return primeiro_teste.main(["emitir", "--pfx", str(pc / "hotel.pfx"), "--dados", str(pc / "nota.json")])


def test_governo_diz_que_a_nota_saiu_guarda_a_chave_e_nao_emite_de_novo(pc, monkeypatch, capsys):
    _liberar(pc)
    _confirmar_sefin()
    _emitir_caindo(pc, monkeypatch)
    _com_consulta(monkeypatch, 200, {"chaveAcesso": CHAVE})
    capsys.readouterr()
    assert _de_novo(pc) == 1
    assert "JÁ SAIU" in capsys.readouterr().out
    assert [m for m, _ in Duble.feitos] == ["GET"]
    assert registro.duvidas_abertas() == []                                    # dúvida fechada
    assert any(n["chave"] == CHAVE for n in registro.historico())               # e a nota entrou no histórico


def test_governo_nao_conhece_a_dps_depois_do_prazo_libera_e_a_nota_sai(pc, monkeypatch):
    _liberar(pc)
    _confirmar_sefin()
    _emitir_caindo(pc, monkeypatch)
    monkeypatch.setattr(registro, "minutos_da_duvida", lambda d, agora=None: registro.ESPERA_DUVIDA_MIN + 1)
    Duble.feitos = []
    monkeypatch.setattr(cliente, "Cliente", Duble)                              # o dublê padrão responde 404 E2404 e 201 no envio
    assert _de_novo(pc) == 0
    assert registro.duvidas_abertas() == []
    assert [m for m, _ in Duble.feitos].count("POST") == 1


def test_resposta_estranha_do_governo_mantem_a_recusa(pc, monkeypatch, capsys):
    _liberar(pc)
    _confirmar_sefin()
    _emitir_caindo(pc, monkeypatch)
    _com_consulta(monkeypatch, 500, None)
    capsys.readouterr()
    assert _de_novo(pc) == 1
    assert "RECUSADO" in capsys.readouterr().out
    assert [m for m, _ in Duble.feitos] == ["GET"] and len(registro.duvidas_abertas()) == 1
