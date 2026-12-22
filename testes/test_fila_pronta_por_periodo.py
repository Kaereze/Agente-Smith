"""A lista de pedidos pronta guarda um resultado por período (dias): a volta e a tela não se atropelam (21/12/2026).

Antes só cabia um período: a volta preparava 60 dias, a tela pedia 30 e cada pedido refazia o cálculo (cerca de 165 pedidos lentos por hora medidos no Servidor RA).
"""
import app_servidor
from config import carregar_config
from painel import demo


def _estado():
    cfg = demo.configurar_cfg(carregar_config(exigir_chave=False))
    backend = demo.BackendDemo()
    estado = app_servidor.Estado(backend, cfg)
    demo.preparar(estado, backend)
    estado.demo = True
    estado.atualizar()
    return estado


def test_pedir_outro_periodo_nao_apaga_a_lista_pronta_do_primeiro():
    e = _estado()
    trinta = e.fila_da_tela(30)
    sessenta = e.fila_da_tela(60)
    assert e.fila_da_tela(30) is trinta
    assert e.fila_da_tela(60) is sessenta


def test_dado_novo_invalida_as_listas_prontas():
    e = _estado()
    antes = e.fila_da_tela(30)
    e.versao_dados = getattr(e, "versao_dados", 0) + 1
    assert e.fila_da_tela(30) is not antes


def test_guarda_no_maximo_quatro_periodos():
    e = _estado()
    for dias in (10, 20, 30, 40, 50, 60):
        e.fila_da_tela(dias)
    assert len(e._filas_prontas) <= 4
