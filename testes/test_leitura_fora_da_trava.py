"""Servidor central: ler não espera quem grava, e pedido abandonado é descartado (incidente de 22/12/2026). Dados inventados."""
import json
import socket
import threading
import time
import urllib.request

import pytest

from servidor_central import armazem as arm
from servidor_central import servidor

P, TOKEN = "PLANILHA", "t" * 32


@pytest.fixture
def banco(tmp_path):
    a = arm.Armazem(str(tmp_path / "c.sqlite"))
    a.substituir_aba(P, "Aba", [["id", "nome"], ["1", "Ação \"x\""], [], ["3", "", "fim"]])
    a.substituir_aba(P, "Vazia", [])
    a.substituir_aba(P, "It's", [["a"], ["b"]])
    yield a
    a.fechar()


def _com_prazo(funcao, segundos=5):
    saida = {}
    fio = threading.Thread(target=lambda: saida.update(r=funcao()), daemon=True)
    fio.start()
    fio.join(segundos)
    assert not fio.is_alive(), "ficou esperando a trava"
    return saida["r"]


def test_ler_e_dizer_que_esta_vivo_nao_esperam_quem_grava(banco):
    banco.servidor_id()
    with banco._transacao():   # alguém gravando por muito tempo
        assert _com_prazo(lambda: banco.ler_abas(P, ["It's"])[0]["It's"]) == [["a"], ["b"]]
        assert _com_prazo(banco.planilhas) == [P]
        assert len(_com_prazo(lambda: banco.listar_abas(P))) == 3
        assert _com_prazo(banco.servidor_id)


def test_quem_le_ve_o_que_acabou_de_ser_gravado_e_so_o_que_foi_confirmado(banco):
    banco.anexar_linhas(P, "It's", [["c"]])
    assert banco.ler_abas(P, ["It's"])[0]["It's"][-1] == ["c"]
    with banco._transacao():
        banco.anexar_linhas(P, "It's", [["d"]])
        assert _com_prazo(lambda: banco.ler_abas(P, ["It's"])[0]["It's"][-1]) == ["c"]   # ainda não confirmado
    assert banco.ler_abas(P, ["It's"])[0]["It's"][-1] == ["d"]


def test_todas_as_abas_do_pedido_sao_do_mesmo_instante(banco):
    with banco._leitura() as con:
        antes = banco._ler_cruas(con, P, ["Aba"], {})
        banco.anexar_linhas(P, "Vazia", [["novo"]])
        assert banco._ler_cruas(con, P, ["Aba", "Vazia"], {})[0] == {**antes[0], "Vazia": []}
    assert banco.ler_abas(P, ["Vazia"])[0]["Vazia"] == [["novo"]]


@pytest.mark.parametrize("faixas", [{}, {"Aba": "A2:B"}, {"Aba": "A3"}, {"Aba": "A99:H"}, {"Aba": "???"}])
def test_o_texto_da_resposta_e_identico_ao_de_antes(banco, faixas):
    nomes = ["Aba", "Vazia", "Não existe", "It's", "Aba"]
    assert banco.ler_abas_json(P, nomes, faixas) == json.dumps(banco.ler_abas(P, nomes, faixas), ensure_ascii=False)
    na_memoria = arm.Armazem()
    na_memoria.substituir_aba(P, "Aba", [["x"], [], ["y", "é"]])
    assert na_memoria.ler_abas_json(P, ["Aba"]) == json.dumps(na_memoria.ler_abas(P, ["Aba"]), ensure_ascii=False)


def test_pedido_abandonado_na_fila_nao_e_lido(banco):
    ocupadas = [banco._leitores.get() for _ in range(arm.LEITORES)]
    t = time.monotonic()
    with pytest.raises(arm.PedidoAbandonado):
        banco.ler_abas_json(P, ["Aba"], desistiu=lambda: True)
    assert time.monotonic() - t < 5
    for con in ocupadas:
        banco._leitores.put(con)
    with pytest.raises(arm.PedidoAbandonado):
        banco.ler_abas_json(P, ["Aba"], desistiu=lambda: True)
    assert banco._leitores.qsize() == arm.LEITORES   # a vez volta para a fila
    assert banco.ler_abas_json(P, ["Vazia"], desistiu=lambda: False) == '[{"Vazia": []}, {}]'


def test_wal_encolhe_e_as_leituras_continuam(banco):
    for i in range(200):
        banco.anexar_linhas(P, "Vazia", [[str(i)]])
    banco.ler_abas(P, ["Vazia"])
    travado, _, _ = banco.checkpoint()
    assert travado == 0 and banco._leitores.qsize() == arm.LEITORES
    assert len(banco.ler_abas(P, ["Vazia"])[0]["Vazia"]) == 200


def test_pela_rede_quem_desistiu_nao_ocupa_o_servidor(banco, monkeypatch):
    srv = servidor.servir(banco, TOKEN, porta=0, endereco="127.0.0.1")
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    porta, lidos = srv.server_address[1], []
    original = banco._ler_cruas
    monkeypatch.setattr(banco, "_ler_cruas", lambda *a: lidos.append(1) or original(*a))
    corpo = json.dumps({"metodo": "ler_abas", "args": [P, ["Aba"], {}]}).encode()
    try:
        ocupadas = [banco._leitores.get() for _ in range(arm.LEITORES)]
        for _ in range(20):   # 20 PCs pedem e desistem enquanto o servidor está ocupado
            s = socket.create_connection(("127.0.0.1", porta), timeout=5)
            s.sendall(f"POST /v1/chamar HTTP/1.1\r\nHost: x\r\nX-Token: {TOKEN}\r\nContent-Length: {len(corpo)}\r\n\r\n".encode() + corpo)
            s.close()
        with urllib.request.urlopen(f"http://127.0.0.1:{porta}/v1/saude", timeout=5) as r:   # e ele continua dizendo que está vivo
            assert json.load(r)["ok"] is True
        time.sleep(2.5)
        for con in ocupadas:
            banco._leitores.put(con)
        pedido = urllib.request.Request(f"http://127.0.0.1:{porta}/v1/chamar", data=corpo, headers={"X-Token": TOKEN})
        with urllib.request.urlopen(pedido, timeout=5) as r:
            assert json.load(r)["resultado"][0]["Aba"][1] == ["1", "Ação \"x\""]
        assert len(lidos) == 1   # só o de quem ficou
    finally:
        srv.shutdown()
        srv.server_close()
