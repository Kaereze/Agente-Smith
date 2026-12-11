"""Cliente HTTP com autenticação mútua (certificado A1) para a NFS-e Nacional: produção restrita (teste) ou produção (ADR-14).

Regras (RN-80 a RN-83):
- POST (emissão e evento) NUNCA é repetido sozinho: se der erro de rede no meio, a nota pode ter sido criada. Quem chama
  consulta pelo Id da DPS antes de decidir qualquer coisa.
- Consulta (GET/HEAD) pode repetir no máximo 2 vezes, só em falha de rede ou erro 5xx. 404 é resposta, não falha:
  significa "não existe".
- Não segue redirecionamento (poderia levar para fora da produção restrita).
- Toda URL passa por `trava.validar_url`; toda resposta com tipoAmbiente passa por `trava.validar_resposta`.
- A chave privada vai para um arquivo temporário protegido por senha aleatória só o tempo de abrir a conexão, e o arquivo
  é apagado logo depois. Nada de certificado ou senha em log.
"""
import base64
import gzip
import json
import os
import secrets
import ssl
import tempfile
import time
import urllib.error
import urllib.request
from dataclasses import dataclass

from cryptography.hazmat.primitives import serialization

from . import trava

SEFIN = "https://sefin.producaorestrita.nfse.gov.br/SefinNacional"
ADN_PARAMETROS = "https://adn.producaorestrita.nfse.gov.br/parametrizacao"
ADN_CONTRIBUINTE = "https://adn.producaorestrita.nfse.gov.br/contribuintes"

# PRODUÇÃO (ADR-14). A página oficial "APIs - Prod. Restrita e Produção" (vista em 10/12/2026) lista dois ambientes:
# "Ambiente 1 – v1.01" em sefin.nfse.gov.br/SefinNacional e "Ambiente 2 – v1.02" em sefin.nfse.gov.br/v2.
# O DPS do robô é 1.02 (igual ao da nota real do portal), então a nota real vai SÓ para o /v2.
# Teste de 10/12/2026 no PC do João: /v2 respondeu como API (JSON, E2400 "O ID da DPS deve conter 42 números" para o Id
# com "DPS" na frente); /SefinNacional (1.01) respondeu E2404. Por isso `conexao --producao` descobre o formato do Id
# da consulta (com ou sem "DPS") e guarda em ARQ_SEFIN_CONFIRMADO junto com o endereço. Sem isso, a emissão real não sai.
SEFIN_PRODUCAO = "https://sefin.nfse.gov.br/v2"
SEFIN_PRODUCAO_CANDIDATOS = (SEFIN_PRODUCAO,)
FORMATOS_ID = ("com_prefixo", "sem_prefixo")
ADN_PARAMETROS_PRODUCAO = "https://adn.nfse.gov.br/parametrizacao"
ARQ_SEFIN_CONFIRMADO = os.path.join("saida_nfse_real", "sefin_confirmado.txt")


def _confirmado():
    try:
        with open(ARQ_SEFIN_CONFIRMADO, encoding="utf-8") as f:
            linhas = [x.strip() for x in f.read().splitlines() if x.strip()]
    except OSError:
        return "", ""
    url = linhas[0] if linhas else ""
    formato = linhas[1] if len(linhas) > 1 else "com_prefixo"
    return url, formato


def sefin(ambiente=trava.AMBIENTE_TESTE):
    """Endereço do Sefin do modo. Em produção, só o que `conexao --producao` confirmou neste PC (senão levanta)."""
    if ambiente == trava.AMBIENTE_TESTE:
        return SEFIN
    url, formato = _confirmado()
    if url not in SEFIN_PRODUCAO_CANDIDATOS or formato not in FORMATOS_ID:
        raise trava.AmbienteProibido("o endereço do Sefin de produção (v1.02) ainda não foi confirmado neste PC: rode antes "
                                     "'python -m nfse.primeiro_teste conexao --producao --pfx ...' (não grava nada)")
    return trava.validar_url(url, trava.AMBIENTE_PRODUCAO)


def id_para_consulta(id_dps, ambiente=trava.AMBIENTE_TESTE):
    """Id da DPS no formato que a consulta do ambiente aceita (em produção, o que `conexao --producao` descobriu)."""
    if ambiente == trava.AMBIENTE_PRODUCAO and _confirmado()[1] == "sem_prefixo":
        return id_dps[3:] if id_dps.startswith("DPS") else id_dps
    return id_dps


def confirmar_sefin(url, formato="com_prefixo"):
    trava.validar_url(url, trava.AMBIENTE_PRODUCAO)
    if url not in SEFIN_PRODUCAO_CANDIDATOS:
        raise trava.AmbienteProibido(f"endereço fora da lista conhecida: {url}")
    if formato not in FORMATOS_ID:
        raise ValueError(f"formato de Id desconhecido: {formato}")
    os.makedirs(os.path.dirname(ARQ_SEFIN_CONFIRMADO), exist_ok=True)
    with open(ARQ_SEFIN_CONFIRMADO, "w", encoding="utf-8") as f:
        f.write(url + "\n" + formato + "\n")


TEMPO_LIMITE = 30
TENTATIVAS_CONSULTA = 3          # 1 + até 2 repetições


@dataclass
class Resposta:
    status: int
    texto: str
    json: object = None


class ErroRede(Exception):
    pass


DECLARACAO_XML = '<?xml version="1.0" encoding="UTF-8"?>'


def com_declaracao(xml):
    """Põe a declaração UTF-8 na frente do XML já assinado (o Sefin recusa sem ela: E1229).

    A declaração fica fora da assinatura (que cobre só o infDPS/infPedReg), então pode entrar depois de assinar.
    """
    return xml if xml.lstrip().startswith("<?xml") else DECLARACAO_XML + xml


def compactar(xml):
    """XML (str) -> gzip -> base64 (str), como a API pede."""
    return base64.b64encode(gzip.compress(xml.encode("utf-8"))).decode("ascii")


def descompactar(b64):
    """base64 -> gzip -> XML (str)."""
    return gzip.decompress(base64.b64decode(b64)).decode("utf-8")


class _SemRedirecionamento(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ErroRede(f"o servidor mandou redirecionar (HTTP {code}); por segurança não sigo")


def contexto_ssl(certificado):
    """Contexto TLS 1.2+ com o certificado do hotel. Usa arquivos temporários que somem logo em seguida."""
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    ctx.load_default_certs()
    # Cadeia pública do Sefin (GlobalSign R46 + SERPRO): PCs com Windows desatualizado não têm a raiz.
    cadeia_extra = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                "referencias", "cadeia_tls", "globalsign_r46_serpro_ar46.pem")
    if os.path.isfile(cadeia_extra):
        ctx.load_verify_locations(cadeia_extra)
    senha_temp = secrets.token_hex(16).encode()
    pem_cert = certificado.certificado.public_bytes(serialization.Encoding.PEM)
    for extra in certificado.cadeia:
        pem_cert += extra.public_bytes(serialization.Encoding.PEM)
    pem_chave = certificado.chave_privada.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                                        serialization.BestAvailableEncryption(senha_temp))
    with tempfile.TemporaryDirectory(prefix="nfse_") as pasta:
        arq_cert, arq_chave = os.path.join(pasta, "c.pem"), os.path.join(pasta, "k.pem")
        for caminho, dados in ((arq_cert, pem_cert), (arq_chave, pem_chave)):
            with open(caminho, "wb") as f:
                f.write(dados)
        ctx.load_cert_chain(arq_cert, arq_chave, password=senha_temp)
    return ctx


class Cliente:
    def __init__(self, certificado=None, contexto=None, abrir=None, ambiente=trava.AMBIENTE_TESTE):
        """`abrir` existe só para os testes trocarem a rede por um dublê. `ambiente`: 'teste' (padrão) ou 'producao'."""
        self.ambiente = trava._modo(ambiente)
        self._abrir = abrir
        if abrir is None:
            ctx = contexto or contexto_ssl(certificado)
            self._abrir = urllib.request.build_opener(urllib.request.HTTPSHandler(context=ctx), _SemRedirecionamento()).open

    def _uma_vez(self, metodo, url, corpo):
        trava.validar_url(url, self.ambiente)
        dados = json.dumps(corpo).encode("utf-8") if corpo is not None else None
        req = urllib.request.Request(url, data=dados, method=metodo,
                                     headers={"Accept": "application/json", "Content-Type": "application/json"})
        try:
            with self._abrir(req, timeout=TEMPO_LIMITE) as r:
                status, texto = r.status, r.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as erro:      # 4xx/5xx também trazem corpo com a explicação do governo
            status, texto = erro.code, erro.read().decode("utf-8", errors="replace")
        except (urllib.error.URLError, TimeoutError, ssl.SSLError, ConnectionError, OSError) as erro:
            raise ErroRede(f"falha de rede ({erro.__class__.__name__}): {getattr(erro, 'reason', erro)}") from None
        try:
            corpo_json = json.loads(texto) if texto.strip() else None
        except ValueError:
            corpo_json = None
        try:
            trava.validar_resposta(corpo_json, status, self.ambiente)
        except trava.AmbienteProibido as erro:
            # A trava continua igual; só mostramos o que o governo disse para a gente poder decidir com fatos.
            raise trava.AmbienteProibido(f"{erro}. HTTP {status}, corpo da resposta: {texto[:600]}") from None
        return Resposta(status, texto, corpo_json)

    def consultar(self, metodo, url):
        """GET ou HEAD. Repete até 2 vezes em falha de rede ou 5xx."""
        if metodo not in ("GET", "HEAD"):
            raise ValueError("consultar() é só para GET/HEAD")
        ultimo = None
        for tentativa in range(TENTATIVAS_CONSULTA):
            try:
                r = self._uma_vez(metodo, url, None)
                if r.status < 500:
                    return r
                ultimo = r
            except ErroRede as erro:
                ultimo = erro
            if tentativa < TENTATIVAS_CONSULTA - 1:
                time.sleep(2 * (tentativa + 1))
        if isinstance(ultimo, Resposta):
            return ultimo
        raise ultimo

    def enviar(self, url, corpo):
        """POST. Uma única tentativa, sempre."""
        return self._uma_vez("POST", url, corpo)
