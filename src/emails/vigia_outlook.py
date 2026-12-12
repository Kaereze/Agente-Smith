"""Vigia do Outlook: a cada 20 s só OLHA as caixas deste PC (pedido do usuário, 07/10/2026).

Não grava nada, nem na planilha nem no Outlook. Se chegou ou saiu e-mail novo desde a última olhada, avisa
o conferente, e ele roda na hora a conferência completa (confirmar_nfs + espelho de e-mails), que relê a
Central e grava. Sem novidade, a conferência segue no ritmo normal (a cada 2 min).
"""
import datetime

from emails import cortesia
from sistema.log_util import configurar_logging
import ajustes

logger = configurar_logging(__name__)

PASTAS = {5: "enviado", 6: "recebido"}   # olFolderSentMail, olFolderInbox
FOLGA_MINUTOS = ajustes.valor("email.vigia_folga_minutos")   # olha um pouco antes da última vez (relógio do servidor, e-mail que demora a cair)
MAX_VISTOS = ajustes.valor("email.vigia_vistos_maximo")
COMPLETA_SEGUNDOS = ajustes.valor("email.vigia_passada_completa_segundos")


class Vigia:
    """12/12/2026: procurar nas 19 caixas a cada 10 s custava ~1 s de Outlook. Agora cada olhada só CONTA os e-mails de cada
    pasta e procura onde a contagem mudou; a cada COMPLETA_SEGUNDOS procura em todas (pega o caso de um entrar e outro sair
    entre duas olhadas). Não depende do aviso de e-mail novo do Outlook, que falha quando chegam muitos de uma vez."""

    def __init__(self, relogio=datetime.datetime.now):
        self.relogio = relogio
        self.ultima_completa = None
        self.vistos = {}   # EntryID -> quando foi visto (só pra não avisar duas vezes)
        self.tamanhos = {}  # (caixa, pasta) -> quantos itens (na entrada, diminuiu = excluiu/moveu no Outlook)

    def novidades(self, namespace):
        """-> {"enviado": n, "recebido": n, "saiu": n} desde a última olhada. A 1ª olhada só memoriza o que já está lá
        (o conferente acabou de ligar e vai conferir tudo de qualquer jeito)."""
        agora = self.relogio()
        primeira = self.ultima_completa is None
        completa = primeira or (agora - self.ultima_completa).total_seconds() >= COMPLETA_SEGUNDOS
        # o que chegou numa pasta que a olhada parcial pulou é pego desde a última passada completa
        desde = (agora if primeira else self.ultima_completa) - datetime.timedelta(minutes=FOLGA_MINUTOS)
        novos = {"enviado": 0, "recebido": 0, "saiu": 0}
        for conta in namespace.Accounts:
            cortesia.respirar()
            caixa = str(conta.SmtpAddress or "").lower()
            for pasta, tipo in PASTAS.items():
                campo = "SentOn" if pasta == 5 else "ReceivedTime"
                try:
                    todos = conta.DeliveryStore.GetDefaultFolder(pasta).Items
                except Exception as e:
                    logger.debug(f"vigia: pasta {pasta} de {caixa or '?'}: {e}")
                    continue
                try:
                    quantos = todos.Count
                except Exception:
                    quantos = None   # sem contagem: procura sempre
                antes = self.tamanhos.get((caixa, pasta))
                if quantos is not None:
                    if pasta == 6 and antes is not None and quantos < antes:
                        novos["saiu"] += antes - quantos
                    self.tamanhos[(caixa, pasta)] = quantos
                    if not completa and quantos == antes:
                        continue
                try:
                    itens = todos.Restrict(f"[{campo}] >= '{desde:%d/%m/%Y %H:%M}'")
                except Exception as e:
                    logger.debug(f"vigia: pasta {pasta} de {caixa or '?'}: {e}")
                    continue
                for item in itens:
                    try:
                        if getattr(item, "Class", 43) != 43:
                            continue
                        entry = item.EntryID
                    except Exception:
                        continue
                    if entry in self.vistos:
                        continue
                    self.vistos[entry] = agora
                    if not primeira:
                        novos[tipo] += 1
        if completa:
            self.ultima_completa = agora
        if len(self.vistos) > MAX_VISTOS:   # esquece os mais antigos
            for entry, _ in sorted(self.vistos.items(), key=lambda x: x[1])[:len(self.vistos) - MAX_VISTOS]:
                del self.vistos[entry]
        return novos
