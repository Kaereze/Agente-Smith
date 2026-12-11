"""Tela de conferência e emissão da nota (localhost), ligada ao robô do Cecomtur. NÃO fala com o Painel Fiscal.

    python -m nfse.tela                                   (só confere; abre http://127.0.0.1:8770 no navegador)
    python -m nfse.tela --pfx "C:\\caminho\\HOTEL.pfx"     (confere E emite: pede a senha uma vez, escondida, no terminal)
    python -m nfse.tela --porta 8771 --sem-abrir

Botão "Emitir agora" (ADR-15, 10/12/2026, pedido do João): só existe quando a tela foi aberta com --pfx. A senha é
pedida pelo mesmo código do terminal (`primeiro_teste._senha`, único lugar que lê a senha), fica só na memória e some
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
"""
import argparse
import contextlib
import hmac
import io
import json
import os
import re
import secrets
import threading
from datetime import datetime
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import certificado, cliente, dps, primeiro_teste, reserva, trava

RAIZ = Path(__file__).resolve().parent.parent
PAGINA = Path(__file__).resolve().parent / "tela" / "index.html"
ARQ_BASE = RAIZ / "nfse" / "nota.json"
XSD_TESTE = RAIZ / "referencias" / "oficiais" / "xsd_prod_restrita" / "DPS_v1.01.xsd"
XSD_PRODUCAO = RAIZ / "referencias" / "oficiais" / "xsd_producao_1.02" / "DPS_v1.02.xsd"
ARQ_MUNICIPIOS = Path(__file__).resolve().parent / "municipios_ibge.json"
PORTA_PADRAO = 8770
LIMITE_CORPO = 64 * 1024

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
    """Dados do hotel que a tela mostra (de nota.json). Sem nada do hóspede."""
    d = json.loads(Path(caminho or ARQ_BASE).read_text(encoding="utf-8"))
    return {
        "perfil": d.get("perfil", dps.PERFIL_TESTE), "prestador_cnpj": d.get("prestador_cnpj", ""),
        "prestador_fone": d.get("prestador_fone", ""), "municipio": _municipio(d.get("cod_municipio", "")),
        "serie": str(d.get("serie", "1")), "cod_trib_nac": d.get("cod_trib_nac", ""), "nbs": d.get("nbs", ""),
        "p_tot_trib": [d.get("p_tot_trib_fed"), d.get("p_tot_trib_est"), d.get("p_tot_trib_mun")],
    }


def ligar_emissao(servidor, cert):
    """Confere tudo o que barraria a nota ANTES de ligar o botão: CNPJ do certificado = prestador, CNPJ liberado e
    endereço do Sefin confirmado (nota real). Levanta trava.AmbienteProibido com o motivo."""
    d = json.loads(Path(servidor.arquivo_base or ARQ_BASE).read_text(encoding="utf-8"))
    prestador = re.sub(r"\D", "", str(d.get("prestador_cnpj", "")))
    if cert.cnpj != prestador:
        raise trava.AmbienteProibido(f"o certificado é do CNPJ {cert.cnpj}, mas o hotel de nota.json é {prestador}")
    if str(d.get("perfil", "")).strip().lower() == dps.PERFIL_PRODUCAO:
        trava.exigir_cnpj_liberado(prestador)
        cliente.sefin(trava.AMBIENTE_PRODUCAO)
    servidor.cert = cert


def emitir(formulario, servidor):
    """Emite UMA nota com o que está na tela (o clique de confirmação já foi dado na página). Devolve o resultado e o
    relatório (o mesmo texto que sairia no terminal)."""
    r = conferir(formulario, servidor.arquivo_base)
    if not r.get("ok"):
        return {**r, "emitida": False, "relatorio": "Não enviei: a conferência tem problemas."}
    cert = getattr(servidor, "cert", None)
    if cert is None:
        return {"ok": False, "emitida": False, "relatorio": "Emissão desligada: abra a tela com --pfx."}
    if not servidor.trava_emissao.acquire(blocking=False):
        return {"ok": False, "emitida": False, "relatorio": "Já há uma emissão em andamento. Espere terminar."}
    try:
        dados = dps.de_dict(_juntar(formulario, servidor.arquivo_base))
        resultado, saida = {}, io.StringIO()
        with contextlib.redirect_stdout(saida):
            codigo = primeiro_teste.emitir_dados(dados, lambda: cert, confirmar=lambda frase: True, resultado=resultado)
        chave = resultado.get("chave") or ""
        return {"ok": codigo == 0, "emitida": codigo == 0 and bool(chave), "chave": chave, "n_dps": dados.n_dps,
                "valor": str(dados.valor), "pdf": f"/nota/{chave}.pdf" if resultado.get("pdf") else "",
                "relatorio": saida.getvalue().strip()}
    finally:
        servidor.trava_emissao.release()


def _juntar(formulario, caminho=None):
    d = json.loads(Path(caminho or ARQ_BASE).read_text(encoding="utf-8"))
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
    if achados:
        return {"ok": False, "problemas": achados, **resumo}
    xml = dps.montar_dps(dados)
    xsd = XSD_PRODUCAO if dados.perfil == dps.PERFIL_PRODUCAO else XSD_TESTE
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
    pasta = "saida_nfse_real" if r["perfil"] == dps.PERFIL_PRODUCAO else "saida_nfse_teste"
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
            pdf = primeiro_teste.PASTA_REAL / f"NFSe_{m.group(1)}.pdf"
            if not pdf.is_file():
                return self._responder(404, {"erro": "PDF não encontrado"})
            return self._responder(200, pdf.read_bytes(), "application/pdf")
        if self.path == "/api/base":
            try:
                b = base(self.server.arquivo_base)
                if getattr(self.server, "cert", None) is not None:      # só a própria página consegue ler isto (Host/CORS)
                    b.update(emissao=True, token=self.server.token, certificado=self.server.cert.nome)
                return self._responder(200, b)
            except (OSError, ValueError) as erro:
                return self._responder(500, {"erro": f"não consegui ler nfse/nota.json: {erro}"})
        return self._responder(404, {"erro": "não existe"})

    def do_POST(self):
        if not (self._host_ok() and self._origem_ok()):
            return self._responder(403, {"erro": "origem não permitida"})
        if self.path not in ("/api/conferir", "/api/ler_reserva", "/api/preparar", "/api/emitir"):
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
        if self.path == "/api/emitir" and not hmac.compare_digest(self.headers.get("X-Tela-Token", ""), self.server.token):
            return self._responder(403, {"erro": "código da tela inválido: recarregue a página"})
        if self.path == "/api/ler_reserva":
            return self._responder(200, reserva.ler_reserva(str(formulario.get("texto", ""))))
        try:
            if self.path == "/api/emitir":
                return self._responder(200, emitir(formulario, self.server))
            if self.path == "/api/preparar":
                return self._responder(200, preparar(formulario, self.server.arquivo_base, self.server.raiz))
            return self._responder(200, conferir(formulario, self.server.arquivo_base))
        except (OSError, ValueError) as erro:
            return self._responder(500, {"erro": str(erro)})


def criar_servidor(porta=PORTA_PADRAO, arquivo_base=None, raiz=None):
    servidor = ThreadingHTTPServer(("127.0.0.1", porta), Tratador)
    servidor.arquivo_base = arquivo_base
    servidor.raiz = raiz
    servidor.cert = None
    servidor.token = secrets.token_urlsafe(24)
    servidor.trava_emissao = threading.Lock()
    return servidor


def main():
    ap = argparse.ArgumentParser(description="Tela de conferência (e emissão, com --pfx) da NFS-e, só neste PC.")
    ap.add_argument("--porta", type=int, default=PORTA_PADRAO)
    ap.add_argument("--sem-abrir", action="store_true", help="não abre o navegador sozinho")
    ap.add_argument("--pfx", help="certificado do hotel: liga o botão 'Emitir agora' (a senha é pedida aqui, escondida)")
    args = ap.parse_args()
    os.chdir(RAIZ)                                  # saida_nfse_real/ e o contador ficam sempre na pasta do projeto
    servidor = criar_servidor(args.porta)
    endereco = f"http://127.0.0.1:{servidor.server_address[1]}"
    if args.pfx:
        try:
            ligar_emissao(servidor, certificado.carregar(args.pfx, primeiro_teste._senha()))
            print(f"EMISSÃO LIGADA com o certificado de {servidor.cert.nome}. Cada nota pede confirmação na tela.")
        except (certificado.CertificadoInvalido, trava.AmbienteProibido) as erro:
            print(f"Emissão NÃO ligada: {erro}\nA tela abre só para conferir.")
    print(f"Tela em {endereco}  (só neste PC; Ctrl+C para parar)."
          + ("" if servidor.cert else " Nada é enviado ao governo."))
    if not args.sem_abrir:
        webbrowser.open(endereco)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nParado.")


if __name__ == "__main__":
    main()
