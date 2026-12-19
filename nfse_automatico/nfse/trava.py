"""Trava de ambiente da NFS-e Nacional: teste (produção restrita) ou produção de verdade, nunca misturados.

Modos ("ambiente"):
- "teste" (padrão de tudo): só os hosts da PRODUÇÃO RESTRITA, XML com tpAmb = 2, resposta com tipoAmbiente = 2.
- "producao" (ADR-14, João, 10/12/2026): só os hosts da PRODUÇÃO (sefin.nfse.gov.br, adn.nfse.gov.br), XML com tpAmb = 1,
  resposta com tipoAmbiente = 1, e SÓ para CNPJ liberado no arquivo local `nfse/producao_liberada.json` (fora do GitHub).

Em qualquer modo:
1. Endereço: só https, porta padrão, sem usuário na URL, e só os hosts DAQUELE modo (um host de teste em produção, ou o
   contrário, é barrado).
2. XML: tpAmb tem de ser o do modo.
3. Resposta: tipoAmbiente tem de ser o do modo (exceção ADR-13: 0 em erro 4xx).

Não existe variável de ambiente nem opção que troque o modo sozinha: quem chama escolhe "producao" de propósito, o arquivo
local precisa listar o CNPJ e a pessoa digita a frase de confirmação da nota real.
"""
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

AMBIENTE_TESTE = "teste"
AMBIENTE_PRODUCAO = "producao"

HOSTS = {
    AMBIENTE_TESTE: frozenset({"sefin.producaorestrita.nfse.gov.br", "adn.producaorestrita.nfse.gov.br"}),
    AMBIENTE_PRODUCAO: frozenset({"sefin.nfse.gov.br", "adn.nfse.gov.br"}),
}
TP_AMB = {AMBIENTE_TESTE: 2, AMBIENTE_PRODUCAO: 1}      # 1 = produção, 2 = homologação (produção restrita), Swagger oficial

ARQ_LIBERACAO = Path(__file__).resolve().parent / "producao_liberada.json"   # no .gitignore
ARQ_LIBERACAO_REPO = Path(__file__).resolve().parent / "producao_hoteis.json"   # vai pelo GitHub para os PCs (ADR-16)


class AmbienteProibido(Exception):
    """Algo tentou sair do ambiente escolhido (ou produção sem liberação)."""


def _modo(ambiente):
    if ambiente not in HOSTS:
        raise AmbienteProibido(f"ambiente desconhecido: {ambiente!r} (use '{AMBIENTE_TESTE}' ou '{AMBIENTE_PRODUCAO}')")
    return ambiente


def validar_url(url, ambiente=AMBIENTE_TESTE):
    """Aceita só https://<host do modo>/... . Devolve a própria URL se estiver tudo certo."""
    _modo(ambiente)
    partes = urlsplit(url)
    if partes.scheme != "https":
        raise AmbienteProibido(f"só https é permitido (veio '{partes.scheme}')")
    if partes.username or partes.password:
        raise AmbienteProibido("usuário/senha dentro da URL não é permitido")
    if partes.port not in (None, 443):
        raise AmbienteProibido(f"porta {partes.port} não é permitida")
    host = (partes.hostname or "").lower()
    if host not in HOSTS[ambiente]:
        raise AmbienteProibido(f"endereço '{host}' não é do ambiente '{ambiente}'; permitidos: {sorted(HOSTS[ambiente])}")
    return url


def tp_amb_do_xml(xml):
    """Lê o <tpAmb> do XML (DPS ou pedido de evento). None se não achar."""
    achou = re.search(r"<tpAmb>\s*(\d)\s*</tpAmb>", xml)
    return int(achou.group(1)) if achou else None


def validar_xml(xml, ambiente=AMBIENTE_TESTE):
    """Barra DPS/evento cujo tpAmb não seja o do modo (ou ausente)."""
    esperado = TP_AMB[_modo(ambiente)]
    tp = tp_amb_do_xml(xml)
    if tp != esperado:
        raise AmbienteProibido(f"tpAmb do XML é {tp!r}; no ambiente '{ambiente}' só {esperado} pode ser enviado")
    return xml


def validar_xml_de_teste(xml):
    return validar_xml(xml, AMBIENTE_TESTE)


def validar_resposta(resposta_json, status=None, ambiente=AMBIENTE_TESTE):
    """Se a resposta do governo trouxer tipoAmbiente, ele tem de ser o do modo. Sem o campo, não há o que conferir.

    Exceção (ADR-13, 09/11/2026): em resposta de ERRO 4xx o governo manda tipoAmbiente=0 ("não informado"). Só esse caso
    (valor 0 com status 400 a 499) passa, nos dois modos.
    """
    esperado = TP_AMB[_modo(ambiente)]
    if isinstance(resposta_json, dict) and "tipoAmbiente" in resposta_json:
        valor = resposta_json["tipoAmbiente"]
        if valor == 0 and type(valor) is int and isinstance(status, int) and 400 <= status <= 499:
            return resposta_json
        if valor != esperado or type(valor) is not int:
            raise AmbienteProibido(f"o governo respondeu tipoAmbiente={valor!r} (esperado {esperado} no ambiente '{ambiente}'); "
                                   "parando por segurança")
    return resposta_json


def cnpjs_liberados(arquivo=None):
    """CNPJs liberados para emitir nota REAL neste PC (arquivo local, fora do GitHub). Vazio = nenhum."""
    caminho = Path(arquivo) if arquivo else ARQ_LIBERACAO
    try:
        dados = json.loads(caminho.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return frozenset()
    return frozenset(re.sub(r"\W", "", str(c)) for c in dados.get("cnpjs", []) if str(c).strip())


def exigir_cnpj_liberado(cnpj, arquivo=None):
    """Produção só para CNPJ listado em nfse/producao_liberada.json. Levanta AmbienteProibido se não estiver."""
    limpo = re.sub(r"\W", "", str(cnpj or ""))
    liberados = cnpjs_liberados(arquivo)
    if arquivo is None:
        liberados = liberados | cnpjs_liberados(ARQ_LIBERACAO_REPO)
    if limpo not in liberados:
        raise AmbienteProibido(f"CNPJ {limpo or '(vazio)'} não está liberado para nota REAL neste PC. Liberar é decisão do João: "
                               "ponha o CNPJ em nfse/producao_liberada.json (ver ADR-14).")
    return limpo
