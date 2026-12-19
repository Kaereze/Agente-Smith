"""Tela de conferência e emissão da nota (localhost), ligada ao robô do Cecomtur. NÃO fala com o Painel Fiscal.

    python -m nfse.tela                                   (só confere; abre http://127.0.0.1:8780 no navegador)
    python -m nfse.tela --pfx "C:\\caminho\\HOTEL.pfx"     (confere E emite: pede a senha uma vez, escondida, no terminal)
    python -m nfse.tela --pfx "...\\CECOMTUR.pfx" --pfx "...\\BAHIA.pfx"   (um certificado por hotel)
    python -m nfse.tela --porta 8771 --sem-abrir

Vários hotéis (14/12/2026): a página manda "hotel" (só os de cadastro.py) e a tela usa o arquivo daquele hotel. O certificado
é escolhido pelo CNPJ que vem DENTRO dele, nunca pelo nome do arquivo: sem certificado daquele CNPJ, não emite.

Botão "Emitir agora" (ADR-15, 10/12/2026, pedido do João): só existe quando a tela foi aberta com --pfx. A senha é
pedida pelo mesmo código do terminal (`primeiro_teste.ler_senha`, único lugar que lê a senha), fica só na memória e some
quando ele fecha. Cada nota pede o clique e a confirmação na janela de resumo (valor, hóspede, descrição): essa é a
decisão humana. A emissão usa o MESMO caminho do terminal (`primeiro_teste.emitir_dados`): trava, CNPJ liberado,
endereço confirmado, XSD, assinatura, consulta antes de enviar, PDF e registro em saida_nfse_real/notas_emitidas.csv.

O que faz:
- Formulário com os campos que vão na nota (hóspede, endereço, check-in/out, diária, consumo).
- CEP preenche o endereço sozinho (ViaCEP, chamado pelo navegador).
- Ctrl+V cola a imagem (print da reserva, documento) e o OCR roda NO NAVEGADOR (a imagem não sai do PC).
- Aba "Conferente": cola o print da reserva (Nota de Hospedagem), o OCR lê e `nfse/reserva.py` tira referência
  (NOME - ESTADA), CPF, check-in, check-out (última diária + 1 dia), diárias, valor da diária e consumo, com avisos.
- "Conferir" monta o DPS com os dados do hotel de `nfse/nota.json` + o formulário, mostra problemas, valor, descrição,
  o XML e o resultado do XSD oficial. Nada é enviado.
- "Preparar para emitir" (só com a conferência sem erro) grava a nota em saida_nfse_real/proxima_nota.json (ou
  saida_nfse_teste/ no perfil de teste), fora do GitHub, e mostra o comando. A emissão continua sendo decisão humana:
  o João roda o comando no PowerShell dele e digita a frase (ADR-14).

Segurança: só escuta em 127.0.0.1; recusa pedido com Host/Origin de fora (proteção contra site malicioso no navegador);
a emissão exige também um código secreto que só a própria página recebe; não registra dados do hóspede em log;
a senha nunca vai para a página nem para arquivo.

Histórico (13/12/2026, pedido do João): GET /api/historico devolve as notas reais de saida_nfse_real/notas_emitidas.csv para a
aba Notas fiscais do Painel. Só leitura, com os mesmos travamentos e o código secreto da página (só existe com o certificado).
"""
import argparse
import contextlib
import csv
import hmac
import io
import json
import os
import re
import secrets
import sys
import threading
import time
import webbrowser
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import cadastro, certificado, cliente, dps, primeiro_teste, registro, reserva, trava, validacao
from .cadastro import PADRAO

RAIZ = Path(__file__).resolve().parent.parent
PAGINA = Path(__file__).resolve().parent / "tela" / "index.html"
ARQ_MUNICIPIOS = Path(__file__).resolve().parent / "municipios_ibge.json"
PORTA_PADRAO = 8780      # a 8770 é do servidor central do Painel (12/12/2026)
LIMITE_CORPO = 64 * 1024
LIMITE_PROCURA = 60          # quantos XMLs, dos mais novos, olhar atrás dos dados do hotel

# Só estes campos vêm do formulário; o resto (hotel, tributos, perfil) vem de nota.json e não pode ser trocado pela tela.
CAMPOS_FORMULARIO = (
    "tomador_doc", "tomador_nome", "tomador_cep", "tomador_cmun", "tomador_logradouro", "tomador_numero",
    "tomador_complemento", "tomador_bairro", "checkin", "checkout", "diarias", "valor_diaria", "valor_consumo",
    "valor_estacionamento", "valor_despesas", "apartamentos", "valor_total_diarias", "descricao_manual",
)


def _municipio(codigo):
    try:
        nome, uf = json.loads(ARQ_MUNICIPIOS.read_text(encoding="utf-8")).get(str(codigo), ("", ""))
        return f"{nome} / {uf}" if nome else str(codigo)
    except (OSError, ValueError):
        return str(codigo)


def base(caminho=None):
    """Dados do hotel que a tela mostra (do arquivo dele). Sem nada do hóspede."""
    d = cadastro.ficha(caminho or cadastro.arquivos()[PADRAO])
    return {
        "perfil": d.get("perfil", dps.PERFIL_TESTE), "prestador_cnpj": d.get("prestador_cnpj", ""),
        "prestador_fone": d.get("prestador_fone", ""), "municipio": _municipio(d.get("cod_municipio", "")),
        "serie": str(d.get("serie", "1")), "cod_trib_nac": d.get("cod_trib_nac", ""), "nbs": d.get("nbs", ""),
        "p_tot_trib": [d.get("p_tot_trib_fed"), d.get("p_tot_trib_est"), d.get("p_tot_trib_mun")],
        "p_tot_trib_sn": d.get("p_tot_trib_sn"),
        "email": str(d.get("email_envio", "")).strip().lower(),    # de qual caixa o Painel envia a nota deste hotel
        "descricao_estilo": str(d.get("descricao_estilo", "") or ""),    # formato próprio da descrição (a prévia da tela segue)
    }


def hotel_da_ultima_nota(pasta, cnpj):
    """Os dados do hotel como o governo os escreveu na NFS-e mais recente deste CNPJ guardada na pasta. None se não houver
    nenhuma (ou sem as bibliotecas do PDF): a pré-visualização então diz que o campo é preenchido na emissão."""
    try:
        from . import danfse
        arquivos = sorted(Path(pasta).glob("*.xml"), key=lambda a: a.stat().st_mtime, reverse=True)
    except (ImportError, OSError):
        return None
    for arquivo in arquivos[:LIMITE_PROCURA]:
        try:
            hotel = danfse.dados_do_hotel(arquivo)          # a DPS enviada também é .xml: não é NFS-e e é pulada
        except (OSError, ValueError, SyntaxError):          # SyntaxError cobre o XML quebrado (ParseError)
            continue
        if hotel["cnpj"] == re.sub(r"\W", "", str(cnpj)):
            return hotel
    return None


def arquivo_do_hotel(servidor, hotel):
    """Arquivo da nota do hotel pedido (vazio = Cecomtur). None = hotel que não está na lista."""
    return servidor.arquivos.get(str(hotel or PADRAO))


def _com_ultima_nota(servidor, b):
    """Acrescenta os dados do hotel como o governo os escreveu na última nota dele (para a pré-visualização)."""
    pasta = registro.pasta_do_perfil(b["perfil"])
    if servidor.raiz:
        pasta = Path(servidor.raiz) / pasta
    b["ultima_nota"] = hotel_da_ultima_nota(pasta, b["prestador_cnpj"])
    return b


def _validade(cert):
    """Até quando vale o certificado ligado (para o Painel avisar com 30 dias de folga). Sem certificado, nada."""
    ate = getattr(cert, "valido_ate", None)
    if ate is None:
        return {"certificado_vence_em": "", "certificado_dias": None}
    return {"certificado_vence_em": f"{ate:%Y-%m-%d}", "certificado_dias": (ate - datetime.now(timezone.utc)).days}


def base_completa(servidor):
    """O hotel padrão (como sempre foi) e a lista de hotéis, cada um dizendo se dá para emitir."""
    b = _com_ultima_nota(servidor, base(servidor.arquivos[PADRAO]))
    hoteis = []
    for id_, arquivo in servidor.arquivos.items():
        if not Path(arquivo).is_file():
            continue
        h = {"id": id_, "nome": cadastro.nome_do_hotel(id_, arquivo), **_com_ultima_nota(servidor, base(arquivo))}
        cert = servidor.certs.get(cadastro.cnpj_e_perfil(arquivo)[0])
        h.update(emissao=cert is not None, certificado=cert.nome if cert else "",
                 motivo="" if cert else servidor.motivos.get(id_, "a tela foi aberta sem o certificado"),
                 **_validade(cert))
        hoteis.append(h)
        if id_ == PADRAO and cert is not None:
            b.update(emissao=True, certificado=cert.nome)
    b["hoteis"] = hoteis
    if servidor.certs:
        b["token"] = servidor.token         # só a própria página consegue ler isto (Host/CORS)
    return b


def ligar_emissao(servidor, cert):
    """Confere tudo o que barraria a nota ANTES de ligar o botão: certificado dentro da validade, CNPJ de um dos hotéis,
    CNPJ liberado e endereço do Sefin confirmado (nota real). Levanta trava.AmbienteProibido com o motivo."""
    hoteis = {}
    for id_, arquivo in servidor.arquivos.items():
        if Path(arquivo).is_file():
            cnpj, perfil = cadastro.cnpj_e_perfil(arquivo)
            hoteis[cnpj] = (id_, perfil)
    if cert.cnpj not in hoteis:
        raise trava.AmbienteProibido(f"o certificado é do CNPJ {cert.cnpj}, que não é de nenhum hotel da tela")
    if cert.valido_ate and cert.valido_ate < datetime.now(timezone.utc):
        raise trava.AmbienteProibido(f"o certificado de {cert.nome} venceu em {cert.valido_ate:%d/%m/%Y}")
    id_, perfil = hoteis[cert.cnpj]
    if perfil == dps.PERFIL_PRODUCAO:
        trava.exigir_cnpj_liberado(cert.cnpj)
        cliente.sefin(trava.AMBIENTE_PRODUCAO)
    servidor.certs[cert.cnpj] = cert
    return id_


def _achar_certificado(pasta, nome):
    """O arquivo que a ficha do hotel nomeia, na pasta do certificado principal. Se não existir com esse nome exato, aceita o mesmo
    nome com a outra extensão (.pfx ou .p12) e letras maiúsculas/minúsculas diferentes (15/12/2026: RONDONOPOLIS.p12 x .pfx)."""
    alvo = Path(pasta) / Path(nome).name
    if alvo.is_file():
        return alvo
    try:
        for f in sorted(Path(pasta).iterdir()):
            if f.is_file() and f.stem.lower() == alvo.stem.lower() and f.suffix.lower() in (".pfx", ".p12"):
                return f
    except OSError:
        pass
    return alvo


def ligar_outros(servidor, pfx_principal, senhas):
    """Liga os hotéis que dizem o nome do seu certificado ("certificado" no arquivo da nota), procurando na pasta do
    certificado principal e com as mesmas senhas: assim o Painel e o atalho continuam apontando para um arquivo só. O nome
    serve só para achar o arquivo; quem decide o hotel continua sendo o CNPJ de dentro dele. Falha não derruba os outros."""
    ligados = []
    for id_, arquivo in servidor.arquivos.items():
        if not Path(arquivo).is_file():
            continue
        nome = json.loads(Path(arquivo).read_text(encoding="utf-8")).get("certificado")
        if not nome or cadastro.cnpj_e_perfil(arquivo)[0] in servidor.certs:
            continue
        caminho = _achar_certificado(Path(pfx_principal).parent, nome)
        for senha in senhas:
            try:
                cert = certificado.carregar(str(caminho), senha)
                ligar_emissao(servidor, cert)
                servidor.motivos.pop(id_, None)
                ligados.append((id_, cert))
                break
            except (certificado.CertificadoInvalido, trava.AmbienteProibido, OSError) as erro:
                servidor.motivos[id_] = f"{caminho.name}: {erro}"
            except Exception as erro:       # noqa: BLE001 (só o tipo do erro, nunca o conteúdo)
                servidor.motivos[id_] = f"{caminho.name}: não consegui abrir ({type(erro).__name__})"
    return ligados


TENTATIVAS_DE_SENHA = 5          # senhas erradas por minuto, no total (a tela só atende o Painel, mas ninguém precisa ficar tentando)


def ligar_hotel(formulario, servidor):
    """Liga o certificado de UM hotel com a senha digitada na hora de emitir (17/12/2026, Braz: certificado com outra senha).
    Procura o arquivo na pasta do certificado principal, como `ligar_outros`. A senha não é gravada nem repetida em mensagem.
    -> {"ok", "motivo"}."""
    hotel = str(formulario.get("hotel") or "")
    senha = str(formulario.get("senha") or "")
    arquivo = servidor.arquivos.get(hotel)
    if arquivo is None or not Path(arquivo).is_file():
        return {"ok": False, "motivo": "Hotel desconhecido."}
    if not senha or "\n" in senha or "\r" in senha:
        return {"ok": False, "motivo": "Digite a senha do certificado deste hotel."}
    if cadastro.cnpj_e_perfil(arquivo)[0] in servidor.certs:
        return {"ok": True, "motivo": ""}
    pfx = getattr(servidor, "pfx_principal", None)
    nome = json.loads(Path(arquivo).read_text(encoding="utf-8")).get("certificado")
    if not pfx or not nome:
        return {"ok": False, "motivo": "Este hotel não diz qual é o certificado dele, ou a tela não foi ligada pelo Painel."}
    agora = time.monotonic()
    erros = [t for t in getattr(servidor, "senhas_erradas", []) if agora - t < 60]
    if len(erros) >= TENTATIVAS_DE_SENHA:
        servidor.senhas_erradas = erros
        return {"ok": False, "motivo": "Muitas senhas erradas seguidas. Espere 1 minuto e tente de novo."}
    caminho = _achar_certificado(Path(pfx).parent, nome)
    try:
        cert = certificado.carregar(str(caminho), senha)
        ligar_emissao(servidor, cert)
    except (certificado.CertificadoInvalido, trava.AmbienteProibido, OSError) as erro:
        servidor.senhas_erradas = [*erros, agora]
        servidor.motivos[hotel] = f"{caminho.name}: {erro}"
        return {"ok": False, "motivo": f"{caminho.name}: {erro}"}
    except Exception as erro:       # noqa: BLE001 (só o tipo do erro, nunca o conteúdo)
        servidor.senhas_erradas = [*erros, agora]
        return {"ok": False, "motivo": f"{caminho.name}: não consegui abrir ({type(erro).__name__})"}
    servidor.motivos.pop(hotel, None)
    return {"ok": True, "motivo": ""}


def emitir(formulario, servidor):
    """Emite UMA nota com o que está na tela (o clique de confirmação já foi dado na página). Devolve o resultado e o
    relatório (o mesmo texto que sairia no terminal)."""
    hotel = str(formulario.get("hotel") or PADRAO)
    arquivo = arquivo_do_hotel(servidor, hotel)
    if arquivo is None:
        return {"ok": False, "emitida": False, "relatorio": "Não enviei: hotel desconhecido."}
    r = conferir(formulario, arquivo)
    if not r.get("ok"):
        return {**r, "emitida": False, "relatorio": "Não enviei: a conferência tem problemas."}
    if not servidor.certs:
        return {"ok": False, "emitida": False, "relatorio": "Emissão desligada: abra a tela com --pfx."}
    pedido_id = registro.id_de_pedido_valido(formulario.get("pedido_id"))
    pasta_real = Path(servidor.raiz) / registro.PASTA_REAL if servidor.raiz else registro.PASTA_REAL
    ja = registro.pedido_ja_emitido(pedido_id, pasta_real) if pedido_id else None
    if ja:
        return {"ok": False, "emitida": False, "ja_emitida": True, "chave": ja,
                "relatorio": f"Não enviei: este pedido já virou a nota {ja}. Para emitir de novo, cancele essa nota primeiro."}
    if not servidor.trava_emissao.acquire(blocking=False):
        return {"ok": False, "emitida": False, "relatorio": "Já há uma emissão em andamento. Espere terminar."}
    try:
        dados = dps.de_dict(_juntar(formulario, arquivo))
        cert = servidor.certs.get(re.sub(r"\D", "", dados.prestador_cnpj))
        if cert is None:
            return {"ok": False, "emitida": False,
                    "relatorio": f"Não enviei: a tela foi aberta sem o certificado de {cadastro.nome_do_hotel(hotel, arquivo)}."}
        resultado, saida = {}, io.StringIO()
        with contextlib.redirect_stdout(saida):
            codigo = primeiro_teste.emitir_dados(dados, lambda: cert, confirmar=lambda frase: True, resultado=resultado)
        chave = resultado.get("chave") or ""
        if chave and pedido_id and dados.perfil == dps.PERFIL_PRODUCAO:
            registro.registrar_pedido(pedido_id, resultado.get("id", ""), chave, pasta_real)
        return {"ok": codigo == 0, "emitida": codigo == 0 and bool(chave), "chave": chave, "n_dps": dados.n_dps,
                "valor": str(dados.valor), "pdf": f"nota/{chave}.pdf" if resultado.get("pdf") else "",
                "relatorio": saida.getvalue().strip()}
    finally:
        servidor.trava_emissao.release()


def resolver_duvida(formulario, servidor):
    """O João consultou uma nota que ficou sem resposta do governo e decidiu (saiu ou não saiu): fecha a dúvida dessa nota
    (hotel + CPF/CNPJ + valor) e libera uma nova emissão. Só mexe no arquivo de dúvidas resolvidas; nada vai ao governo."""
    arquivo = arquivo_do_hotel(servidor, str(formulario.get("hotel") or PADRAO))
    if arquivo is None:
        return {"ok": False, "erro": "hotel desconhecido"}
    cnpj = cadastro.cnpj_e_perfil(arquivo)[0]
    pasta = Path(servidor.raiz) / registro.PASTA_REAL if servidor.raiz else registro.PASTA_REAL
    fechadas = registro.resolver_duvidas(cnpj, formulario.get("documento"), formulario.get("valor"), pasta)
    return {"ok": True, "fechadas": fechadas}


def _juntar(formulario, caminho=None):
    d = cadastro.ficha(caminho or cadastro.arquivos()[PADRAO])
    for campo in CAMPOS_FORMULARIO:
        if campo in formulario:
            d[campo] = str(formulario[campo] or "").strip()
    return d


def _avisos(d):
    """Pontos para o João olhar antes de emitir (não impedem a nota)."""
    avisos = []
    if str(d.get("valor_estacionamento") or "").strip() not in ("", "0", "0.00", "0,00"):
        avisos.append("Estacionamento cobrado à parte pode ser outro serviço (lista da LC 116, item 11.01) e não hospedagem "
                      "(09.01). A nota sai com o código de hospedagem: confirme com o contador.")
    return avisos


# Empresa (CNPJ) sai sempre com o endereço (pedido do João, 13/12/2026); para pessoa (CPF) ele é opcional. O leiaute do governo
# não exige: é regra da casa, por isso fica aqui (vale para toda emissão pela tela) e não no montador do XML.
ENDERECO_DE_CNPJ = "tomador com CNPJ: o endereço é obrigatório (CEP, rua, número e bairro)"


def conferir(formulario, caminho=None):
    """Junta o formulário aos dados do hotel, confere e monta o DPS. Devolve um dicionário para a tela. Não grava nada."""
    d = _juntar(formulario, caminho)
    try:
        dados = dps.de_dict(d)
    except (KeyError, ValueError, ArithmeticError) as erro:
        return {"ok": False, "problemas": [f"dado inválido: {erro}"]}
    resumo = {"perfil": dados.perfil, "valor": str(dados.valor), "descricao": dados.descricao, "n_dps": dados.n_dps,
              "avisos": _avisos(d)}
    achados = dps.problemas(dados)
    if len(validacao.so_alfanum(dados.tomador_doc)) == 14 and not dados.tomador_cep:
        achados.append(ENDERECO_DE_CNPJ)
    if achados:
        return {"ok": False, "problemas": achados, **resumo}
    xml = dps.montar_dps(dados)
    xsd = Path(primeiro_teste.XSD_DPS[dados.perfil])
    erros_xsd = dps.validar_xsd(xml, xsd)
    return {"ok": not erros_xsd, "problemas": [], "xsd": xsd.name, "erros_xsd": erros_xsd, "id": dps.id_da_dps(dados),
            "xml": xml, **resumo}


def preparar(formulario, caminho=None, raiz=None):
    """Confere de novo e, se estiver tudo certo, grava a nota pronta para o comando 'emitir'. Não envia nada.

    Número da DPS, data/hora e competência ficam "auto": são decididos na hora de emitir (cada tentativa tem número novo).
    """
    r = conferir(formulario, caminho)
    if not r.get("ok"):
        return {**r, "preparado": False}
    d = _juntar(formulario, caminho)
    d.update(n_dps="auto", dh_emi="auto", competencia="auto",
             _aviso=f"Preparada pela tela em {datetime.now():%d/%m/%Y %H:%M}. Tem dados do hóspede: não compartilhe.")
    if formulario.get("referencia"):
        d["_referencia"] = str(formulario["referencia"]).strip()[:120]
    pasta = registro.pasta_do_perfil(r["perfil"]).name
    destino = Path(raiz or RAIZ) / pasta / "proxima_nota.json"
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
    relativo = f"{pasta}\\proxima_nota.json"
    comando = f'python -m nfse.primeiro_teste emitir --pfx "CAMINHO\\DO\\CERTIFICADO.pfx" --dados {relativo}'
    return {**r, "preparado": True, "arquivo": relativo, "comando": comando,
            "frase": "EMITIR NOTA REAL" if r["perfil"] == dps.PERFIL_PRODUCAO else "EMITIR TESTE"}


class Tratador(BaseHTTPRequestHandler):
    server_version = "NFSeTela/1"

    def log_message(self, formato, *args):       # não registra nada (pode haver CPF no corpo; a linha do pedido não tem)
        pass

    def _host_ok(self):
        porta = self.server.server_address[1]
        chave = getattr(self.server, "chave_do_painel", "")     # ligada pelo Painel: só ele fala com ela
        if chave and not hmac.compare_digest(self.headers.get("X-Painel-Chave", "").encode(), chave.encode()):
            return False
        return self.headers.get("Host", "") in (f"127.0.0.1:{porta}", f"localhost:{porta}")

    def _origem_ok(self):
        origem = self.headers.get("Origin")
        porta = self.server.server_address[1]
        return origem is None or origem in (f"http://127.0.0.1:{porta}", f"http://localhost:{porta}")

    def _responder(self, status, corpo, tipo="application/json; charset=utf-8"):
        dados = corpo if isinstance(corpo, bytes) else json.dumps(corpo, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(dados)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        self.wfile.write(dados)

    def do_GET(self):
        if not self._host_ok():
            return self._responder(403, {"erro": "endereço não permitido"})
        if self.path in ("/", "/index.html"):
            return self._responder(200, PAGINA.read_bytes(), "text/html; charset=utf-8")
        m = re.fullmatch(r"/nota/([0-9A-Za-z]{50})\.pdf", self.path)
        if m:
            pdf = registro.PASTA_REAL / f"NFSe_{m.group(1)}.pdf"
            if not pdf.is_file():
                return self._responder(404, {"erro": "PDF não encontrado"})
            return self._responder(200, pdf.read_bytes(), "application/pdf")
        if self.path == "/api/historico":
            if not hmac.compare_digest(self.headers.get("X-Tela-Token", "").encode(), self.server.token.encode()):
                return self._responder(403, {"erro": "código da tela inválido: recarregue a página"})
            pasta = Path(self.server.raiz) / registro.PASTA_REAL if self.server.raiz else registro.PASTA_REAL
            try:
                return self._responder(200, {"notas": registro.historico(pasta)})
            except (OSError, ValueError, csv.Error) as erro:
                return self._responder(500, {"erro": f"não consegui ler a lista de notas: {erro}"})
        if self.path == "/api/base":
            try:
                return self._responder(200, base_completa(self.server))
            except (OSError, ValueError) as erro:
                return self._responder(500, {"erro": f"não consegui ler nfse/nota.json: {erro}"})
        return self._responder(404, {"erro": "não existe"})

    def do_POST(self):
        if not (self._host_ok() and self._origem_ok()):
            return self._responder(403, {"erro": "origem não permitida"})
        if self.path not in ("/api/conferir", "/api/ler_reserva", "/api/preparar", "/api/emitir", "/api/duvida/resolver", "/api/ligar_hotel"):
            return self._responder(404, {"erro": "não existe"})
        if not self.headers.get("Content-Type", "").startswith("application/json"):
            return self._responder(415, {"erro": "mande JSON"})
        tamanho = int(self.headers.get("Content-Length") or 0)
        if tamanho <= 0 or tamanho > LIMITE_CORPO:
            return self._responder(413, {"erro": "pedido vazio ou grande demais"})
        try:
            formulario = json.loads(self.rfile.read(tamanho).decode("utf-8"))
            if not isinstance(formulario, dict):
                raise ValueError("formulário deve ser um objeto")
        except (ValueError, UnicodeDecodeError) as erro:
            return self._responder(400, {"erro": f"JSON inválido: {erro}"})
        if self.path in ("/api/emitir", "/api/duvida/resolver", "/api/ligar_hotel") and not hmac.compare_digest(self.headers.get("X-Tela-Token", ""), self.server.token):
            return self._responder(403, {"erro": "código da tela inválido: recarregue a página"})
        if self.path == "/api/ler_reserva":
            return self._responder(200, reserva.ler_reserva(str(formulario.get("texto", ""))))
        try:
            if self.path == "/api/ligar_hotel":
                return self._responder(200, ligar_hotel(formulario, self.server))
            if self.path == "/api/duvida/resolver":
                return self._responder(200, resolver_duvida(formulario, self.server))
            if self.path == "/api/emitir":
                return self._responder(200, emitir(formulario, self.server))
            hotel = str(formulario.get("hotel") or PADRAO)
            arquivo = arquivo_do_hotel(self.server, hotel)
            if arquivo is None:
                return self._responder(200, {"ok": False, "problemas": ["hotel desconhecido"]})
            if self.path == "/api/preparar":
                r = preparar(formulario, arquivo, self.server.raiz)
            else:
                r = conferir(formulario, arquivo)
            return self._responder(200, {**r, "hotel": hotel})
        except (OSError, ValueError) as erro:
            return self._responder(500, {"erro": str(erro)})


def criar_servidor(porta=PORTA_PADRAO, arquivo_base=None, raiz=None, outros=None):
    """Sem `arquivo_base`, os hotéis do cadastro. Com ele (testes), só os que vierem junto: nunca mistura teste com o real."""
    servidor = ThreadingHTTPServer(("127.0.0.1", porta), Tratador)
    servidor.arquivos = {PADRAO: arquivo_base, **(outros or {})} if arquivo_base else cadastro.arquivos()
    servidor.raiz = raiz
    servidor.certs = {}
    servidor.motivos = {}                 # por que o certificado de um hotel não ligou
    servidor.token = secrets.token_urlsafe(24)
    servidor.trava_emissao = threading.Lock()
    return servidor


def servir_pelo_painel(porta, pfx, entrada, extras=0):
    """O Painel liga a tela sem janela: a 1ª linha de `entrada` é a senha do certificado, a 2ª a chave que só o Painel conhece e,
    com `extras`, as próximas linhas são senhas a mais (hotéis cujo certificado tem outra senha; 17/12/2026, Braz). Responde uma linha JSON e serve até `entrada` fechar (o Painel pediu para sair, reiniciou ou caiu). A senha não é gravada."""
    senha = entrada.readline().rstrip(b"\r\n")
    chave = entrada.readline().strip().decode("ascii", "replace")
    outras = [s for s in (entrada.readline().rstrip(b"\r\n") for _ in range(max(0, min(int(extras), 3)))) if s]
    try:
        if not (pfx and chave):
            raise ValueError("faltou o certificado ou a chave do Painel")
        servidor = criar_servidor(porta)
        servidor.pfx_principal = pfx
        cert = certificado.carregar(pfx, senha)
        ligar_emissao(servidor, cert)
        ligar_outros(servidor, pfx, [senha, *outras])
    except (certificado.CertificadoInvalido, trava.AmbienteProibido, OSError, ValueError) as erro:
        print(json.dumps({"ok": False, "erro": str(erro)}), flush=True)
        return 1
    except Exception as erro:          # noqa: BLE001
        print(json.dumps({"ok": False, "erro": f"o projeto de NFS-e falhou ao ligar ({type(erro).__name__})"}), flush=True)
        return 1
    del senha, outras
    servidor.chave_do_painel = chave
    print(json.dumps({"ok": True, "certificado": cert.nome}), flush=True)
    saida, sys.stdout = sys.stdout, open(os.devnull, "w", encoding="utf-8")   # ninguém mais lê a saída
    threading.Thread(target=lambda: (entrada.read(), servidor.shutdown()), daemon=True).start()
    try:
        servidor.serve_forever()
        with servidor.trava_emissao:        # nunca fecha no meio de uma emissão
            servidor.server_close()
    finally:
        sys.stdout.close()
        sys.stdout = saida
    return 0


def _abrir_certificado(caminho, senhas):
    """Tenta as senhas já digitadas; se nenhuma abrir, pede a deste arquivo."""
    for senha in senhas:
        try:
            return certificado.carregar(caminho, senha)
        except certificado.CertificadoInvalido:
            pass
    if senhas:
        print(f"A senha anterior não abriu {Path(caminho).name}.")
    senha = primeiro_teste.ler_senha(do_ambiente=not senhas)
    cert = certificado.carregar(caminho, senha)
    senhas.append(senha)
    return cert


def main():
    ap = argparse.ArgumentParser(description="Tela de conferência (e emissão, com --pfx) da NFS-e, só neste PC.")
    ap.add_argument("--porta", type=int, default=PORTA_PADRAO)
    ap.add_argument("--sem-abrir", action="store_true", help="não abre o navegador sozinho")
    ap.add_argument("--pfx", action="append", default=[],
                    help="certificado de um hotel (repita para cada um): liga o botão de emitir; a senha é pedida aqui, escondida")
    ap.add_argument("--senhas-extras", type=int, default=0, help="com --pelo-painel: quantas senhas a mais vêm na entrada, depois da chave")
    ap.add_argument("--pelo-painel", action="store_true", help="ligada pelo Painel, sem janela (senha pela entrada padrão)")
    args = ap.parse_args()
    os.chdir(RAIZ)                                  # saida_nfse_real/ e o contador ficam sempre na pasta do projeto
    if args.pelo_painel:
        sys.exit(servir_pelo_painel(args.porta, args.pfx[0] if args.pfx else None, sys.stdin.buffer, args.senhas_extras))
    servidor = criar_servidor(args.porta)
    endereco = f"http://127.0.0.1:{servidor.server_address[1]}"
    senhas = []                                     # só na memória: a mesma senha serve para os próximos certificados
    for caminho in args.pfx:
        try:
            cert = _abrir_certificado(caminho, senhas)
            id_ = ligar_emissao(servidor, cert)
            print(f"EMISSÃO LIGADA para {cadastro.nome_do_hotel(id_, servidor.arquivos[id_])} (certificado vale até {cert.valido_ate:%d/%m/%Y}). Cada nota pede confirmação na tela.")
        except (certificado.CertificadoInvalido, trava.AmbienteProibido) as erro:
            print(f"Emissão NÃO ligada com {Path(caminho).name}: {erro}")
    if senhas:
        for id_, cert in ligar_outros(servidor, args.pfx[0], senhas):
            print(f"EMISSÃO LIGADA para {cadastro.nome_do_hotel(id_, servidor.arquivos[id_])} (certificado vale até {cert.valido_ate:%d/%m/%Y}). Cada nota pede confirmação na tela.")
    for id_, motivo in servidor.motivos.items():
        print(f"{cadastro.nome_do_hotel(id_, servidor.arquivos[id_])} NÃO ligado: {motivo}")
    print(f"Tela em {endereco}  (só neste PC; Ctrl+C para parar)."
          + ("" if servidor.certs else " Nada é enviado ao governo."))
    if not args.sem_abrir:
        webbrowser.open(endereco)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nParado.")


if __name__ == "__main__":
    main()
