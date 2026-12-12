"""Robô "educado" (12/12/2026, João: "o robô não atrapalhe o funcionamento do e-mail, sem perder os dados que chegam").

O Outlook atende a tela e o robô pela mesma fila. Nas leituras de fundo o robô:
- adia o COMEÇO de uma passada enquanto a pessoa está usando o Outlook, no máximo por um tempo (nada fica parado);
- faz uma pausa curta entre uma caixa e outra, para o Outlook atender a tela.
Nada é pulado: só é lido um pouco depois. O que a pessoa pede (enviar, responder, pesquisar) não passa por aqui.
"""
import ctypes
import os
import time
from ctypes import wintypes

import ajustes

ESPERA_MAX = ajustes.valor("outlook.cortesia_espera_max_segundos")
PARADO = ajustes.valor("outlook.cortesia_parado_segundos")
PAUSA = ajustes.valor("outlook.cortesia_pausa_caixa_segundos")
CLASSE_DO_OUTLOOK = "rctrl_renwnd32"   # janela principal e janelas de e-mail do Outlook clássico


class _UltimaEntrada(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]


def usando_outlook(parado=PARADO):
    """A janela da frente é do Outlook e houve mouse ou teclado há menos de `parado` segundos. Na dúvida, False."""
    if os.environ.get("PYTEST_CURRENT_TEST"):   # teste nunca depende da tela de quem está rodando
        return False
    try:
        user32 = ctypes.windll.user32
        janela = user32.GetForegroundWindow()
        if not janela:
            return False
        classe = ctypes.create_unicode_buffer(64)
        user32.GetClassNameW(janela, classe, 64)
        if classe.value != CLASSE_DO_OUTLOOK:
            return False
        ultima = _UltimaEntrada()
        ultima.cbSize = ctypes.sizeof(ultima)
        if not user32.GetLastInputInfo(ctypes.byref(ultima)):
            return False
        return ((ctypes.windll.kernel32.GetTickCount() - ultima.dwTime) & 0xFFFFFFFF) < parado * 1000
    except Exception:
        return False


class Adiamento:
    """adiar(nome) -> True enquanto vale esperar a pessoa terminar; depois de `espera_max` segundos, False (roda assim mesmo)."""

    def __init__(self, espera_max=ESPERA_MAX, usando=usando_outlook, relogio=time.monotonic):
        self.espera_max, self.usando, self.relogio = espera_max, usando, relogio
        self.desde = {}

    def adiar(self, nome):
        if not self.usando():
            self.desde.pop(nome, None)
            return False
        agora = self.relogio()
        if agora - self.desde.setdefault(nome, agora) >= self.espera_max:
            self.desde.pop(nome, None)
            return False
        return True


def respirar(dormir=time.sleep):
    """Entre uma caixa e outra: dá ao Outlook a vez de atender a tela."""
    if PAUSA:
        dormir(PAUSA)
