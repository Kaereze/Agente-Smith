"""O robô de envio com as regras de nova tentativa: PC dono que recusa (HTTP 403) pára na rodada seguinte; PC dono desligado volta sempre."""
import urllib.error

from conftest import AGORA, ARACAJU, Relogio
from main import executar
from test_envio_pc_dono import PCS, LocalFalso, RedeFalsa, epd

from sistema import armazem


def _preparar(cfg, planilha, rede, pcs=None):
    cfg["destino_envio"] = "hotel"
    for aba in list(planilha.planilhas["PLANILHA_CENTRAL"]):
        if aba.endswith("(respostas)") and aba != ARACAJU:
            del planilha.planilhas["PLANILHA_CENTRAL"][aba]
    return epd.OutlookComPcDono(LocalFalso(), lambda: pcs or PCS, b"s", este_pc="PC-JOAO", perguntar=rede)


def _rodar(cfg, planilha, o, quando):
    relogio = Relogio()
    return executar(cfg, planilha, o, esperar=relogio.esperar, agora=quando, relogio=relogio.agora)


def test_pc_dono_que_recusa_para_de_ser_tentado_na_rodada_seguinte(cfg, planilha):
    rede = RedeFalsa()
    rede.erro = urllib.error.HTTPError("http://x/rede/enviar", 403, "proibido", {}, None)
    o = _preparar(cfg, planilha, rede)
    assert _rodar(cfg, planilha, o, AGORA) == 1
    feitos = len([p for p in rede.pedidos if p[1] == "enviar"])
    assert feitos == 1
    _rodar(cfg, planilha, o, AGORA.replace(minute=AGORA.minute % 50 + 5))        # alguns minutos depois
    assert len([p for p in rede.pedidos if p[1] == "enviar"]) == feitos           # não tentou de novo
    assert armazem.caminho("retentativas_envio.json").exists()


def test_pc_dono_desligado_continua_tentando_a_cada_rodada(cfg, planilha):
    pcs = [{**PCS[1], "online": False}]
    o = _preparar(cfg, planilha, RedeFalsa(), pcs)
    assert _rodar(cfg, planilha, o, AGORA) == 1
    assert _rodar(cfg, planilha, o, AGORA.replace(minute=AGORA.minute % 50 + 5)) == 1   # tentou de novo (e falhou de novo, sem "parar")
    from emails.retentativa import Retentativas
    pode, _ = Retentativas(str(armazem.caminho("retentativas_envio.json"))).pode_enviar("qualquer", AGORA)
    assert pode
