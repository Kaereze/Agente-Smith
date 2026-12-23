"""Regras de nova tentativa do robô de envio (ideia da API da Spedy: erro definitivo não repete; erro passageiro espera cada vez mais).

Quando um e-mail do robô não sai, as linhas ficam sem TRUE e voltam na rodada seguinte. Antes, toda falha voltava a cada rodada, do mesmo
jeito. Agora cada falha é de um tipo:

- **dono_desligado**: o PC dono da caixa do hotel está desligado ou com o Painel fechado. Não adianta esperar mais nem contar tentativa:
  tenta de novo a cada rodada, e sai assim que o PC liga (é o que já acontecia; o robô só para de tratar isso como "erro repetido").
- **definitivo**: o PC dono recusou (HTTP 403 ou 413). Repetir não muda nada: pára de tentar até alguém olhar (a marca vence em 24 h).
- **passageiro**: rede, tempo esgotado, Outlook... Espera 5 min, 30 min, 1 h, 4 h e 16 h entre as tentativas; na 5ª falha pára e avisa.

A chave é a das solicitações do e-mail (o código do e-mail muda a cada rodada, as solicitações não). Só se acrescenta ou se apaga a
própria marca; nada aqui envia e-mail nem mexe em planilha.
"""
import datetime
import hashlib
import json
import logging
import os

logger = logging.getLogger("nf")

DONO_DESLIGADO, DEFINITIVO, PASSAGEIRO = "dono_desligado", "definitivo", "passageiro"
ESPERAS_MIN = (5, 30, 60, 240, 960)          # entre a 1ª e a 2ª tentativa, e assim por diante
MAX_TENTATIVAS = len(ESPERAS_MIN)             # na falha de número 5 pára
VALE_HORAS = 24                               # marca de "parei de tentar" ou "esperando" some depois disto


def classificar(erro):
    """O tipo da falha de envio (não olha a classe, só o que o erro diz: assim vale para qualquer elo da cadeia)."""
    texto = str(erro).lower()
    if "http 403" in texto or "http 413" in texto:
        return DEFINITIVO
    if "desligado" in texto:
        return DONO_DESLIGADO
    return PASSAGEIRO


def chave_do_email(email):
    """Identifica o e-mail pelas solicitações dele (o código muda a cada rodada)."""
    partes = sorted("|".join(str(x) for x in s.chave) for s in email.solicitacoes)
    return hashlib.sha1("\n".join(partes).encode("utf-8"), usedforsecurity=False).hexdigest()[:20]


class Retentativas:
    def __init__(self, caminho):
        self.caminho = caminho

    def _ler(self):
        try:
            with open(self.caminho, encoding="utf-8") as f:
                dados = json.load(f)
            return dados if isinstance(dados, dict) else {}
        except (OSError, ValueError):
            return {}

    def _gravar(self, dados):
        try:
            os.makedirs(os.path.dirname(self.caminho) or ".", exist_ok=True)
            with open(self.caminho, "w", encoding="utf-8") as f:
                json.dump(dados, f, ensure_ascii=False, indent=1)
        except OSError:
            logger.debug("não consegui gravar as retentativas", exc_info=True)

    def pode_enviar(self, chave, agora):
        """-> (True, "") ou (False, "motivo em português simples"). Sem marca = pode."""
        e = self._ler().get(chave)
        if not e:
            return True, ""
        if e.get("tipo") == DEFINITIVO or e.get("parou"):
            return False, e.get("motivo", "o robô parou de tentar este e-mail")
        proxima = datetime.datetime.fromisoformat(e["proxima"]) if e.get("proxima") else None
        if proxima and agora < proxima:
            return False, f"nova tentativa só depois das {proxima.strftime('%H:%M')} (falhou {e.get('tentativas', 1)}x: {e.get('ultimo', '')})"
        return True, ""

    def falhou(self, chave, erro, agora):
        """Anota a falha e devolve (tipo, frase para o log do robô)."""
        tipo = classificar(erro)
        dados = self._limpar(self._ler(), agora)
        e = dados.get(chave, {"tentativas": 0})
        detalhe = str(erro)[:160]
        if tipo == DONO_DESLIGADO:               # não conta, não espera: volta na rodada seguinte
            dados.pop(chave, None)
            self._gravar(dados)
            return tipo, "O PC dono da caixa está desligado: o e-mail sai assim que ele ligar."
        e.update(em=agora.isoformat(timespec="seconds"), tipo=tipo, ultimo=detalhe)
        if tipo == DEFINITIVO:
            e.update(parou=True, motivo=f"o PC dono recusou ({detalhe}): repetir não adianta, vale olhar")
            frase = "Parei de tentar: " + e["motivo"] + "."
        else:
            e["tentativas"] = int(e.get("tentativas", 0)) + 1
            if e["tentativas"] >= MAX_TENTATIVAS:
                e.update(parou=True, motivo=f"falhou {e['tentativas']} vezes ({detalhe}): vale olhar")
                frase = "Parei de tentar: " + e["motivo"] + "."
            else:
                espera = ESPERAS_MIN[e["tentativas"] - 1]
                e["proxima"] = (agora + datetime.timedelta(minutes=espera)).isoformat(timespec="seconds")
                frase = f"Tento de novo em {espera} min (falha {e['tentativas']} de {MAX_TENTATIVAS})."
        dados[chave] = e
        self._gravar(dados)
        return tipo, frase

    def deu_certo(self, chave):
        dados = self._ler()
        if dados.pop(chave, None) is not None:
            self._gravar(dados)

    @staticmethod
    def _limpar(dados, agora):
        corte = agora - datetime.timedelta(hours=VALE_HORAS)
        return {k: v for k, v in dados.items() if v.get("em") and datetime.datetime.fromisoformat(v["em"]) >= corte}
