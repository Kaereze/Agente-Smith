"""Primeiro teste real com a PRODUÇÃO RESTRITA (ambiente de teste do governo). Roda no PC da empresa, na mão.

Uso (dentro da pasta do repositório):
    python -m nfse.primeiro_teste certificado --pfx C:\\caminho\\HOTEL.pfx --cnpj-hotel 00000000000000
    python -m nfse.primeiro_teste assinatura  --pfx C:\\caminho\\HOTEL.pfx
    python -m nfse.primeiro_teste conexao     --pfx C:\\caminho\\HOTEL.pfx
    python -m nfse.primeiro_teste emitir      --pfx ... --dados nfse\\dados_teste.json --algoritmo sha256 \\
                                              --xsd referencias\\oficiais\\xsd_prod_restrita\\DPS_v1.01.xsd
    python -m nfse.primeiro_teste consultar   --pfx ... --dps-id DPS...   (ou --chave 50 dígitos)
    python -m nfse.primeiro_teste cancelar    --pfx ... --chave ... --motivo "texto de 15 a 255 letras" \\
                                              --xsd referencias\\oficiais\\xsd_prod_restrita\\pedRegEvento_v1.01.xsd

A SENHA do certificado nunca vai na linha de comando: o programa lê da variável de ambiente NFSE_CERT_SENHA ou pergunta
no terminal (sem mostrar). Nunca escreva a senha em arquivo, chat ou commit.

Trava: por padrão só fala com a produção restrita (nfse/trava.py). Emitir e cancelar exigem você digitar a confirmação.

NOTA REAL (ADR-14, 10/12/2026), sempre nesta ordem e só no PC liberado:
    python -m nfse.primeiro_teste conexao  --producao --pfx ...      (só consulta; confirma o endereço do Sefin)
    python -m nfse.primeiro_teste emitir   --pfx ... --dados <arquivo com "perfil": "producao">   (frase: EMITIR NOTA REAL)
    python -m nfse.primeiro_teste consultar --producao --pfx ... --chave <50 dígitos>
    python -m nfse.primeiro_teste cancelar --producao --pfx ... --chave ... --motivo "..."          (frase: CANCELAR NOTA REAL)
Tudo da nota real fica em saida_nfse_real/ (fora do GitHub): XML enviado, resposta, NFS-e, PDF e a lista notas_emitidas.csv.
"""
import copy
import argparse
import getpass
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from . import assinatura, certificado, cliente, dps, registro, trava, validacao

_OFICIAIS = Path(__file__).resolve().parent.parent / "referencias" / "oficiais"
XSD_DPS = {trava.AMBIENTE_TESTE: str(_OFICIAIS / "xsd_prod_restrita" / "DPS_v1.01.xsd"),
           trava.AMBIENTE_PRODUCAO: str(_OFICIAIS / "xsd_producao_1.02" / "DPS_v1.02.xsd")}
XSD_EVENTO = {trava.AMBIENTE_TESTE: str(_OFICIAIS / "xsd_prod_restrita" / "pedRegEvento_v1.01.xsd"),
              trava.AMBIENTE_PRODUCAO: str(_OFICIAIS / "xsd_producao_1.02" / "pedRegEvento_v1.02.xsd")}
FRASE_EMITIR = {trava.AMBIENTE_TESTE: "EMITIR TESTE", trava.AMBIENTE_PRODUCAO: "EMITIR NOTA REAL"}
FRASE_CANCELAR = {trava.AMBIENTE_TESTE: "CANCELAR TESTE", trava.AMBIENTE_PRODUCAO: "CANCELAR NOTA REAL"}
CODIGO_RECIFE = "2611606"
DPS_INEXISTENTE = "DPS" + CODIGO_RECIFE + "2" + "11222333000181" + "00001" + "000000000000001"   # só para testar a conexão

TABELA_ERROS = {
    200: "Deu certo.",
    201: "Nota criada (no ambiente de teste).",
    400: "O governo recusou os DADOS ou o XML. Leia a lista de erros (código, descrição) logo abaixo e corrija o dado, não o programa.",
    401: "Não autenticado. Confira se o certificado foi apresentado (finalidade 'Autenticação do Cliente').",
    403: "Certificado recusado: vencido, revogado, sem a finalidade certa, cadeia incompleta ou CNPJ sem cadastro no Emissor Nacional.",
    404: "Não existe (para consulta, isso é resposta normal e significa que ainda não foi emitido).",
    500: "Erro do lado do governo. NÃO repita o envio: consulte pelo Id da DPS antes de decidir.",
    501: "Endereço antigo, foi movido para o ADN.",
}
FALHAS_DE_CONEXAO = (
    "Falhou ANTES de chegar na API (handshake/TLS). Causas comuns: certificado sem 'Autenticação do Cliente', cadeia ICP-Brasil "
    "não instalada neste PC, relógio do PC errado, proxy/antivírus da empresa interceptando HTTPS, PC sem internet."
)


def _dizer(texto=""):
    print(texto)


def ler_senha(do_ambiente=True):
    senha = os.environ.get("NFSE_CERT_SENHA") if do_ambiente else None
    return senha if senha else getpass.getpass("Senha do certificado (não aparece na tela): ")


def _abrir_certificado(args):
    try:
        return certificado.carregar(args.pfx, ler_senha())
    except certificado.CertificadoInvalido as erro:
        _dizer(f"ERRO: {erro}")
        sys.exit(2)


def _guardar(nome, conteudo, pasta=None):
    pasta = pasta or registro.PASTA_SAIDA
    pasta.mkdir(exist_ok=True)
    caminho = pasta / nome
    caminho.write_text(conteudo, encoding="utf-8")
    return caminho


def _mostrar_resposta(r):
    _dizer(f"  HTTP {r.status}: {TABELA_ERROS.get(r.status, 'código fora da tabela')}")
    corpo = r.json if isinstance(r.json, dict) else {}
    def campo(item, nome):      # o Sefin escreve Codigo/Descricao com maiúscula na emissão e minúscula na consulta
        return item.get(nome) or item.get(nome.capitalize())

    for lista in ("erros", "alertas"):
        for item in corpo.get(lista) or corpo.get(lista.capitalize()) or []:
            _dizer(f"  - {lista[:-1]} {campo(item, 'codigo')}: {campo(item, 'descricao')} {campo(item, 'complemento') or ''}".rstrip())
    if isinstance(corpo.get("erro"), dict):
        e = corpo["erro"]
        _dizer(f"  - erro {campo(e, 'codigo')}: {campo(e, 'descricao')} {campo(e, 'complemento') or ''}".rstrip())
    if not corpo and r.texto.strip():
        _dizer(f"  (corpo não é JSON, {len(r.texto)} letras; salvo em {_guardar('ultima_resposta.txt', r.texto)})")


def _confirmar(frase):
    _dizer(f"\nPara continuar digite exatamente:  {frase}")
    return input("> ").strip() == frase


def cmd_certificado(args):
    cert = _abrir_certificado(args)
    _dizer(f"Certificado de: {cert.nome}")
    erros = 0
    for item in certificado.diagnostico(cert, cnpj_esperado=args.cnpj_hotel):
        _dizer(f"  [{item.nivel.upper():5}] {item.texto}")
        erros += item.nivel == "erro"
    _dizer("\nRESULTADO: " + ("há ERRO acima, resolva antes de seguir." if erros else "pode seguir para a etapa 'assinatura'."))
    return 1 if erros else 0


def _dados_de_exemplo():
    return dps.DadosDPS(
        prestador_cnpj="11222333000181", cod_municipio=CODIGO_RECIFE, serie="1", n_dps=1,
        dh_emi=datetime.now(timezone.utc).astimezone().replace(microsecond=0), competencia=datetime.now().date(),
        tomador_doc="11144477735", tomador_nome="MARCOS EXEMPLO", valor=dps.validacao.dinheiro("100.00"),
        descricao="TESTE DE ASSINATURA - HOSPEDAGEM 1 DIARIA, VALOR DA DIARIA: R$ 100,00", cod_trib_mun="501",
    )


def cmd_assinatura(args):
    """Offline: assina um DPS inventado com SHA-256 e com SHA-1 e confere as duas. Não manda nada para a internet."""
    cert = _abrir_certificado(args)
    xml = dps.montar_dps(_dados_de_exemplo())
    id_ = dps.id_da_dps(_dados_de_exemplo())
    for algoritmo in ("sha256", "sha1"):
        assinado = assinatura.assinar(xml, id_, cert, algoritmo)
        ok, motivo = assinatura.verificar(assinado)
        caminho = _guardar(f"dps_exemplo_{algoritmo}.xml", assinado)
        _dizer(f"  {algoritmo.upper():7} {'OK ' if ok else 'ERRO'} {motivo}  -> {caminho}")
    _dizer("\nIsto só prova que a conta de assinar está certa neste PC. Qual algoritmo o governo aceita (P-19) só o 'emitir' mostra.")
    return 0


def _codigos_de_erro(r):
    """Códigos (E2404, E2400...) de uma resposta JSON do Sefin, venham em 'erro', 'erros' ou soltos."""
    import re
    return set(re.findall(r"E\d{4}", r.texto or "")) if isinstance(r.json, (dict, list)) else set()


def cmd_conexao_producao(args):
    """PRODUÇÃO, só leitura: confirma o Sefin v1.02 e o formato do Id da consulta (sem isso não há emissão real)."""
    cert = _abrir_certificado(args)
    try:
        trava.exigir_cnpj_liberado(cert.cnpj)
    except trava.AmbienteProibido as erro:
        _dizer(f"RECUSADO: {erro}")
        return 1
    cli = cliente.Cliente(cert, ambiente=trava.AMBIENTE_PRODUCAO)
    numeros = "4205407" + "2" + cert.cnpj.rjust(14, "0") + "00001" + "999999999999999"     # 42 números; DPS que não existe
    _dizer(f"PRODUÇÃO v1.02 (só consulta, nada é gravado no governo). Certificado: {cert.nome}")
    for base in cliente.SEFIN_PRODUCAO_CANDIDATOS:
        for formato, id_ in (("com_prefixo", "DPS" + numeros), ("sem_prefixo", numeros)):
            url = f"{base}/dps/{id_}"
            _dizer(f"\n  GET {url}")
            try:
                r = cli.consultar("GET", url)
            except cliente.ErroRede as erro:
                _dizer(f"  {erro}\n  {FALHAS_DE_CONEXAO}")
                return 1
            except trava.AmbienteProibido as erro:
                _dizer(f"  TRAVA: {erro}")
                return 1
            _mostrar_resposta(r)
            codigos = _codigos_de_erro(r)
            if r.status in (401, 403):
                _dizer("  Certificado recusado na produção: confira se é o A1 do hotel certo.")
                return 1
            if r.status == 404 and (codigos == {"E2404"} or (isinstance(r.json, dict) and not codigos)):
                cliente.confirmar_sefin(base, formato)
                _dizer(f"\nCONFIRMADO: Sefin de produção v1.02 em {base}; consulta com o Id "
                       f"{'com' if formato == 'com_prefixo' else 'sem'} o \"DPS\" na frente (guardado em {cliente.ARQ_SEFIN_CONFIRMADO}).")
                _dizer("Pode seguir para 'emitir' com o arquivo da nota real.")
                return 0
            if "E2400" not in codigos:
                break                                  # resposta inesperada: não tenta adivinhar mais
    _dizer("\nNão consegui confirmar o Sefin de produção v1.02. Nada foi confirmado; a emissão real continua bloqueada. "
           "Mande esta saída ao Claude.")
    return 1


DOCS_PRODUCAO = (            # páginas de documentação das APIs (Swagger) da produção; só abrem com certificado
    ("sefin_v2_1.02", "https://sefin.nfse.gov.br/v2/docs/index"),
    ("sefin_v1_1.01", "https://sefin.nfse.gov.br/SefinNacional/docs/index"),
    ("adn_v2_1.02", "https://adn.nfse.gov.br/v2/docs/index.html"),
    ("adn_contribuintes_1.01", "https://adn.nfse.gov.br/contribuintes/docs/index.html"),
    ("adn_parametrizacao", "https://adn.nfse.gov.br/parametrizacao/docs/index.html"),
)
PASTA_APIS = Path("referencias/oficiais/apis_producao")
SWAGGER_PADRAO = ("swagger.json", "v1/swagger.json", "swagger/v1/swagger.json", "../swagger/v1/swagger.json",
                  "../swagger.json", "openapi.json")


def _achar_swagger(cli, url_pagina, html):
    """Procura o endereço do JSON do Swagger na página e nos scripts dela; tenta também os nomes comuns."""
    import re
    from urllib.parse import urljoin
    textos, vistos = [html], set()
    for js in re.findall(r"""<script[^>]+src=["']([^"']+\.js)["']""", html)[:6]:
        u = urljoin(url_pagina, js)
        try:
            r = cli.consultar("GET", u)
            if r.status == 200:
                textos.append(r.texto)
        except (cliente.ErroRede, trava.AmbienteProibido):
            pass
    candidatos = []
    for t in textos:
        candidatos += re.findall(r"""["']([^"'\s]+?\.json)["']""", t)
        candidatos += [c for c in re.findall(r"""["']([^"'\s]*swagger[^"'\s]*)["']""", t, re.I)    # ex.: .../swagger/docs/v1
                       if not c.lower().endswith((".js", ".css", ".html"))]
    candidatos += list(SWAGGER_PADRAO)
    for c in candidatos:
        u = urljoin(url_pagina, c)
        if u in vistos or "package.json" in u:
            continue
        vistos.add(u)
        try:
            r = cli.consultar("GET", u)
        except (cliente.ErroRede, trava.AmbienteProibido):
            continue
        if r.status == 200 and isinstance(r.json, dict) and ("paths" in r.json or "swagger" in r.json or "openapi" in r.json):
            return u, r.json
    return None, None


def _resumo_swagger(nome, url, spec):
    linhas = [f"## {nome}", f"Fonte: {url}", f"Título: {spec.get('info', {}).get('title', '-')} · versão {spec.get('info', {}).get('version', '-')}", ""]
    servidores = [s.get("url") for s in spec.get("servers", []) if isinstance(s, dict)]
    if servidores or spec.get("basePath"):
        linhas.append(f"Base: {', '.join(servidores) or spec.get('basePath')}\n")
    for caminho, metodos in sorted((spec.get("paths") or {}).items()):
        for metodo, op in (metodos or {}).items():
            if isinstance(op, dict):
                linhas.append(f"- `{metodo.upper()} {caminho}`: {(op.get('summary') or op.get('description') or '').strip()[:160]}")
    return "\n".join(linhas) + "\n"


def cmd_apis(args):
    """PRODUÇÃO, só leitura: baixa a documentação (Swagger) das APIs do governo com o certificado. Não emite nada."""
    import json as _json
    cert = _abrir_certificado(args)
    cli = cliente.Cliente(cert, ambiente=trava.AMBIENTE_PRODUCAO)
    PASTA_APIS.mkdir(parents=True, exist_ok=True)
    resumo, ok = [f"# APIs da NFS-e Nacional (produção), baixadas em {datetime.now():%d/%m/%Y %H:%M}\n"], 0
    _dizer(f"Baixando a documentação das APIs de produção (só leitura). Certificado: {cert.nome}")
    for nome, url in DOCS_PRODUCAO:
        _dizer(f"\n  {nome}: GET {url}")
        try:
            r = cli.consultar("GET", url)
        except (cliente.ErroRede, trava.AmbienteProibido) as erro:
            _dizer(f"  falhou: {erro}")
            continue
        _dizer(f"  HTTP {r.status}")
        if r.status != 200:
            continue
        (PASTA_APIS / f"{nome}_pagina.html").write_text(r.texto, encoding="utf-8")
        url_json, spec = _achar_swagger(cli, url, r.texto)
        if not spec:
            _dizer("  página salva, mas não achei o JSON do Swagger dentro dela (mande a saída ao Claude)")
            continue
        (PASTA_APIS / f"{nome}.json").write_text(_json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")
        resumo.append(_resumo_swagger(nome, url_json, spec))
        ok += 1
        _dizer(f"  OK: {url_json} → {PASTA_APIS / (nome + '.json')} ({len(spec.get('paths') or {})} caminhos)")
    (PASTA_APIS / "RESUMO.md").write_text("\n".join(resumo), encoding="utf-8")
    _dizer(f"\n{ok} de {len(DOCS_PRODUCAO)} APIs baixadas. Resumo em {PASTA_APIS / 'RESUMO.md'}.")
    return 0 if ok else 1


def cmd_conexao(args):
    """Duas consultas que não gravam nada: convênio do município (ADN) e DPS que não existe (Sefin)."""
    if getattr(args, "producao", False):
        return cmd_conexao_producao(args)
    cli = cliente.Cliente(_abrir_certificado(args))
    pedidos = (("ADN: município aderiu ao Emissor Nacional?", f"{cliente.ADN_PARAMETROS}/{CODIGO_RECIFE}/convenio", "GET"),
               ("Sefin: consulta de DPS que não existe (404 = conexão OK)", f"{cliente.SEFIN}/dps/{DPS_INEXISTENTE}", "GET"))
    falhas = 0
    for titulo, url, metodo in pedidos:
        _dizer(f"\n{titulo}\n  {metodo} {url}")
        try:
            r = cli.consultar(metodo, url)
        except cliente.ErroRede as erro:
            _dizer(f"  {erro}\n  {FALHAS_DE_CONEXAO}")
            falhas += 1
            continue
        _mostrar_resposta(r)
        if r.texto.strip():
            _dizer(f"  resposta guardada em {_guardar('conexao_' + str(len(url)) + '.json', r.texto)}")
        falhas += r.status in (401, 403)
    return 1 if falhas else 0


def _checar_antes_de_enviar(xml_assinado, cert, cnpj_prestador, ambiente=trava.AMBIENTE_TESTE):
    trava.validar_xml(xml_assinado, ambiente)
    prestador = dps.validacao.so_alfanum(cnpj_prestador)
    if not cert.cnpj or cert.cnpj != prestador:
        _dizer(f"RECUSADO: CNPJ do certificado ({cert.cnpj or 'não achei'}) é diferente do prestador ({prestador}).")
        return False
    ok, motivo = assinatura.verificar(xml_assinado)
    if not ok:
        _dizer(f"RECUSADO: {motivo}")
    return ok


def _mostrar_nota_existente(cli, base, ja, pasta):
    """Quando o número já virou nota: busca essa nota e mostra quem emitiu, quando, para quem e de quanto."""
    chave = (ja.json or {}).get("chaveAcesso") if isinstance(ja.json, dict) else None
    if not chave:
        return None
    _dizer(f"  Chave da nota que já existe: {chave}")
    try:
        r = cli.consultar("GET", f"{base}/nfse/{chave}")
    except cliente.ErroRede as erro:
        _dizer(f"  (não consegui buscar a nota: {erro})")
        return None
    if r.status != 200 or not isinstance(r.json, dict) or not r.json.get("nfseXmlGZipB64"):
        _dizer(f"  (a busca da nota respondeu HTTP {r.status})")
        return None
    caminho = _guardar(f"ja_existente_NFSe_{chave}.xml", cliente.descompactar(r.json["nfseXmlGZipB64"]), pasta)
    import re
    texto = Path(caminho).read_text(encoding="utf-8", errors="replace")

    def campo(padrao):
        m = re.search(padrao, texto, re.S)
        return m.group(1).strip() if m else "-"
    _dizer(f"  Nota nº {campo(r'<nNFSe>([^<]*)<')} · gerada em {campo(r'<dhProc>([^<]*)<')} · série {campo(r'<serie>([^<]*)<')}"
           f" nº DPS {campo(r'<nDPS>([^<]*)<')}"
           f"\n  Programa que emitiu: {_ver_aplic(caminho)}"
           f"\n  Tomador: {campo(r'<toma>.*?<xNome>([^<]*)<')} · Valor: R$ {campo(r'<vServ>([^<]*)<')}"
           f"\n  Descrição: {campo(r'<xDescServ>([^<]*)<')[:200]}"
           f"\n  Guardada em {caminho}")
    doc = re.search(r"<toma>.*?<(?:CPF|CNPJ)>([^<]*)<", texto, re.S)
    return {"doc": doc.group(1) if doc else "", "valor": campo(r"<vServ>([^<]*)<")}


_MOTIVO_DUVIDA = {"espere": "Consultei o governo agora e ele ainda não conhece essa DPS, mas ela foi enviada há pouco: espere uns minutos e tente de novo. ",
                  "incerto": "Tentei consultar o governo e não consegui uma resposta clara. "}


def _consultar_duvida(cli, base, ambiente, duvida):
    """Pergunta ao governo pelo número da DPS da nota em dúvida e decide, SEM enviar nada:
    "existe" (200: a nota saiu; guarda a chave e fecha a dúvida), "nao_existe" (404 de DPS inexistente e já passaram
    ESPERA_DUVIDA_MIN minutos; fecha a dúvida), "espere" (404 mas recente) ou "incerto" (rede, 5xx, resposta estranha)."""
    try:
        r = cli.consultar("GET", f"{base}/dps/{cliente.id_para_consulta(duvida['id_dps'], ambiente)}")
    except (cliente.ErroRede, trava.AmbienteProibido):
        return "incerto"
    if r.status == 200 and isinstance(r.json, dict) and r.json.get("chaveAcesso"):
        chave = str(r.json["chaveAcesso"])
        registro.registrar_chave_da_duvida(duvida, chave)
        _dizer(f"A nota em dúvida (DPS nº {duvida['n_dps']}) JÁ SAIU no governo (chave {chave}). Não emito de novo; ela entra no histórico. Nada foi enviado.")
        return "existe"
    if r.status == 404 and _codigos_de_erro(r) == {"E2404"}:
        minutos = registro.minutos_da_duvida(duvida)
        if minutos is None or minutos < registro.ESPERA_DUVIDA_MIN:
            return "espere"
        registro.fechar_duvida(duvida["id_dps"])
        _dizer(f"O governo confirmou que a DPS nº {duvida['n_dps']} não virou nota. Dúvida fechada; sigo com a emissão.")
        return "nao_existe"
    return "incerto"



def _pode_ser_a_mesma(existente, dados):
    """A nota que já usa o número pode ser ESTA mesma (envio repetido)? Na dúvida (não deu para ler a nota), sim."""
    if not existente:
        return True
    try:
        mesmo_valor = validacao.dinheiro(existente["valor"]) == validacao.dinheiro(dados.valor)
    except (ArithmeticError, ValueError):
        return True
    return mesmo_valor and validacao.so_alfanum(existente["doc"]) == validacao.so_alfanum(dados.tomador_doc or "")


PULOS_MAX = 300     # números já usados por OUTRAS notas que o robô pula sozinho antes de desistir (só consultas, nada é enviado; o Rondonópolis já tinha notas até o nº 140+ da série 1)


def _achar_livre(cli, base, ambiente, dados):
    """O primeiro número de DPS está ocupado por outra nota: acha um livre andando em saltos que dobram e depois fechando no meio
    (uns 15 consultas para 100 números, em vez de uma por número). Só consulta, não envia nada. None se não achar em PULOS_MAX."""
    def livre(n):
        d = copy.copy(dados)
        d.n_dps = n
        return cli.consultar("GET", f"{base}/dps/{cliente.id_para_consulta(dps.id_da_dps(d), ambiente)}").status != 200
    baixo, passo = dados.n_dps, 1
    while True:
        alvo = baixo + passo
        if alvo - dados.n_dps > PULOS_MAX:
            return None
        if livre(alvo):
            alto = alvo
            break
        baixo, passo = alvo, passo * 2
    while alto - baixo > 1:
        meio = (baixo + alto) // 2
        if livre(meio):
            alto = meio
        else:
            baixo = meio
    return alto



def _ver_aplic(caminho_xml):
    import re
    texto = Path(caminho_xml).read_text(encoding="utf-8", errors="replace")
    achados = re.findall(r"<verAplic>([^<]*)</verAplic>", texto)
    return " / ".join(dict.fromkeys(achados)) or "-"


def cmd_emitir(args):
    return emitir_dados(dps.de_json(args.dados), lambda: _abrir_certificado(args), args.algoritmo, args.xsd)


def emitir_dados(dados, abrir_cert, algoritmo="sha256", xsd=None, confirmar=None, resultado=None):
    """O caminho único de emissão (terminal e tela usam o mesmo): travas, XSD, assinatura, conferência, confirmação humana,
    consulta antes de enviar, envio, arquivos e registro. `confirmar(frase)` é a decisão humana: no terminal, digitar a
    frase; na tela, o clique em "Emitir agora" depois de ver o resumo. `resultado` (dict) recebe id, chave, xml e pdf."""
    confirmar = confirmar or _confirmar
    resultado = resultado if resultado is not None else {}
    ambiente = trava.AMBIENTE_PRODUCAO if dados.perfil == dps.PERFIL_PRODUCAO else trava.AMBIENTE_TESTE
    real = ambiente == trava.AMBIENTE_PRODUCAO
    pasta = registro.PASTA_REAL if real else registro.PASTA_SAIDA
    xsd = xsd or XSD_DPS[ambiente]
    if real:                                    # tudo o que barra a nota real vem ANTES de pedir a senha
        try:
            trava.exigir_cnpj_liberado(dados.prestador_cnpj)
            base = cliente.sefin(ambiente)
        except trava.AmbienteProibido as erro:
            _dizer(f"RECUSADO: {erro}")
            return 1
    else:
        base = cliente.SEFIN
    cert = abrir_cert()
    achados = dps.problemas(dados)
    if achados:
        _dizer("DADOS COM PROBLEMA:\n  - " + "\n  - ".join(achados))
        return 1
    xml = dps.montar_dps(dados)
    erros_xsd = dps.validar_xsd(xml, xsd)
    if erros_xsd:
        _dizer("O XSD OFICIAL RECUSOU O XML (o XSD manda; ajuste nfse/dps.py e anote no cofre):\n  - " + "\n  - ".join(erros_xsd))
        return 1
    id_ = dps.id_da_dps(dados)
    assinado = assinatura.assinar(xml, id_, cert, algoritmo)
    try:
        if not _checar_antes_de_enviar(assinado, cert, dados.prestador_cnpj, ambiente):
            return 1
    except trava.AmbienteProibido as erro:
        _dizer(f"RECUSADO: {erro}")
        return 1
    prefixo = f"{dados.n_dps}_" if real else ""
    titulo = ("NOTA FISCAL REAL: VALE COMO DOCUMENTO FISCAL E GERA IMPOSTO" if real
              else "RESUMO PARA CONFERIR (produção restrita, não vale como nota)")
    _dizer(f"\n{'=' * 70}\n{titulo}\n{'=' * 70}\n  Id da DPS : {id_}\n  Nº da DPS : {dados.n_dps} (série {dados.serie})\n  Prestador : {dados.prestador_cnpj}"
           f"\n  Tomador   : {(dados.tomador_nome + ' (' + dados.tomador_doc + ')') if dados.tomador_doc else 'NÃO IDENTIFICADO (sem tomador)'}\n  Valor     : R$ {dados.valor}\n  Descrição : {dados.descricao}"
           f"\n  Assinatura: {algoritmo.upper()}\n  Endereço  : {base}\n  Guardado  : {_guardar(prefixo + 'dps_enviado.xml', assinado, pasta)}")
    resultado["id"] = id_
    if real:   # nota em dúvida (enviada sem resposta): consulta o governo antes de decidir; na dúvida, não emite a mesma outra vez
        duvida = registro.duvida_para(dados.prestador_cnpj, dados.tomador_doc, dados.valor)
        if duvida:
            veredito = _consultar_duvida(cliente.Cliente(cert, ambiente=ambiente), base, ambiente, duvida)
            if veredito == "existe":
                resultado["ja_existe"] = True
                return 1
            if veredito != "nao_existe":
                _dizer(f"RECUSADO: há uma nota em dúvida para este tomador e valor (DPS nº {duvida['n_dps']}, enviada em {duvida['emitida_em'][:16].replace('T', ' ')}) "
                       f"que o governo não confirmou. {_MOTIVO_DUVIDA.get(veredito, '')}Consulte no portal e marque como resolvida no Painel antes de emitir de novo. Nada foi enviado.")
                resultado["em_duvida"] = True
                return 1
    if not confirmar(FRASE_EMITIR[ambiente]):
        _dizer("Cancelado. Nada foi enviado.")
        return 0
    cli = cliente.Cliente(cert, ambiente=ambiente)
    pulou = False
    try:
        ja = cli.consultar("GET", f"{base}/dps/{cliente.id_para_consulta(id_, ambiente)}")
        if ja.status == 200:   # só este primeiro número ocupado é aberto (pode ser a mesma nota)
            _dizer(f"Esse número de DPS (série {dados.serie}, nº {dados.n_dps}) JÁ virou nota no governo.")
            _mostrar_resposta(ja)
            existente = _mostrar_nota_existente(cli, base, ja, pasta)
            if _pode_ser_a_mesma(existente, dados):
                _dizer("  Pode ser ESTA mesma nota (mesmo tomador e valor, ou não deu para ler): não envio de novo (evita duplicidade).")
                resultado["ja_existe"] = True
                return 1
            livre = _achar_livre(cli, base, ambiente, dados)
            if livre is None:
                _dizer(f"Não achei número livre nos {PULOS_MAX} seguintes. Nada foi enviado: confira o contador antes de tentar de novo.")
                return 1
            dps.registrar_n_dps(livre - 1, dados.perfil, dados.prestador_cnpj)   # os de antes são de outras notas
            dados.n_dps, pulou = livre, True
            id_ = dps.id_da_dps(dados)
    except cliente.ErroRede as erro:
        _dizer(f"Não consegui nem consultar antes de enviar ({erro}). Nada foi enviado.")
        return 1
    if pulou:   # achou um número livre: monta, assina e confere UMA vez só
        _dizer(f"  Números anteriores já eram de outras notas: uso o nº {dados.n_dps}.")
        assinado = assinatura.assinar(dps.montar_dps(dados), id_, cert, algoritmo)
        try:
            if not _checar_antes_de_enviar(assinado, cert, dados.prestador_cnpj, ambiente):
                return 1
        except trava.AmbienteProibido as erro:
            _dizer(f"RECUSADO: {erro}")
            return 1
        prefixo = f"{dados.n_dps}_" if real else ""
        _guardar(prefixo + "dps_enviado.xml", assinado, pasta)
        resultado["id"] = id_
    dps.registrar_n_dps(max(dados.n_dps, dps.proximo_n_dps(dados.perfil, dados.prestador_cnpj) - 1), dados.perfil, dados.prestador_cnpj)   # número usado; o próximo será outro
    try:
        r = cli.enviar(f"{base}/nfse", {"dpsXmlGZipB64": cliente.compactar(cliente.com_declaracao(assinado))})
    except cliente.ErroRede as erro:
        _dizer(f"{erro}\nNÃO sei se a nota foi criada. NÃO envie de novo: rode 'consultar{' --producao' if real else ''} --dps-id {id_}'.")
        if real:
            registro.registrar_nota_real(dados, id_, "", ["SEM RESPOSTA: CONSULTAR"])
        return 1
    _mostrar_resposta(r)
    arquivos = [_guardar(prefixo + "resposta_emissao.json", r.texto, pasta)]
    if r.status == 201 and isinstance(r.json, dict):
        chave = r.json.get("chaveAcesso")
        resultado["chave"] = chave
        _dizer(f"\nCHAVE DE ACESSO: {chave}")
        if r.json.get("nfseXmlGZipB64"):
            nome_xml = f"NFSe_{chave}.xml" if real else "nfse_emitida.xml"
            caminho_xml = _guardar(nome_xml, cliente.descompactar(r.json["nfseXmlGZipB64"]), pasta)
            arquivos.append(caminho_xml)
            resultado["xml"] = str(caminho_xml)
            _dizer(f"NFS-e (XML) guardada em {caminho_xml}")
            if real:
                try:
                    from . import danfse
                    pdf = caminho_xml.with_suffix(".pdf")
                    danfse.gerar_pdf(caminho_xml, pdf)
                    arquivos.append(pdf)
                    resultado["pdf"] = str(pdf)
                    _dizer(f"DANFSe (PDF) guardado em {pdf}")
                except Exception as erro:                       # o PDF não pode derrubar o registro da nota
                    _dizer(f"Não consegui gerar o PDF agora ({erro}); gere depois com: python -m nfse.primeiro_teste danfse --xml {caminho_xml}")
        if real:
            registro.registrar_nota_real(dados, id_, chave, arquivos)
            _dizer(f"Registrada em {registro.PASTA_REAL / registro.ARQ_NOTAS}.")
        else:
            _dizer(f"Anote no cofre: algoritmo {algoritmo.upper()} foi ACEITO (fecha P-19).")
        return 0
    _dizer("Se o erro falar de assinatura/Signature, rode de novo com --algoritmo sha1 (ou sha256) e anote o resultado (P-19).")
    return 1


def cmd_consultar(args):
    ambiente = trava.AMBIENTE_PRODUCAO if args.producao else trava.AMBIENTE_TESTE
    try:
        base = cliente.sefin(ambiente)
    except trava.AmbienteProibido as erro:
        _dizer(f"RECUSADO: {erro}")
        return 1
    cli = cliente.Cliente(_abrir_certificado(args), ambiente=ambiente)
    if args.chave:
        url = f"{base}/nfse/{args.chave}"
    elif args.dps_id:
        url = f"{base}/dps/{cliente.id_para_consulta(args.dps_id, ambiente)}"
    else:
        _dizer("Informe --chave (50 dígitos) ou --dps-id.")
        return 2
    try:
        r = cli.consultar("GET", url)
    except cliente.ErroRede as erro:
        _dizer(f"{erro}\n{FALHAS_DE_CONEXAO}")
        return 1
    _mostrar_resposta(r)
    if r.status == 200 and isinstance(r.json, dict) and r.json.get("nfseXmlGZipB64"):
        pasta = registro.PASTA_REAL if args.producao else registro.PASTA_SAIDA
        nome = f"NFSe_{args.chave}_consultada.xml" if args.producao and args.chave else "nfse_consultada.xml"
        _dizer(f"NFS-e (XML) guardada em {_guardar(nome, cliente.descompactar(r.json['nfseXmlGZipB64']), pasta)}")
    return 0 if r.status in (200, 404) else 1


def cmd_cancelar(args):
    ambiente = trava.AMBIENTE_PRODUCAO if args.producao else trava.AMBIENTE_TESTE
    real = args.producao
    try:
        base = cliente.sefin(ambiente)
    except trava.AmbienteProibido as erro:
        _dizer(f"RECUSADO: {erro}")
        return 1
    cert = _abrir_certificado(args)
    if real:
        try:
            trava.exigir_cnpj_liberado(cert.cnpj)
        except trava.AmbienteProibido as erro:
            _dizer(f"RECUSADO: {erro}")
            return 1
    agora = datetime.now(timezone.utc).astimezone()
    try:
        xml = dps.montar_pedido_cancelamento(args.chave, cert.cnpj, args.motivo_codigo, args.motivo, agora, ambiente=ambiente)
    except dps.DadosInvalidos as erro:
        _dizer("PEDIDO COM PROBLEMA:\n  - " + "\n  - ".join(erro.args[0]))
        return 1
    erros_xsd = dps.validar_xsd(xml, args.xsd or XSD_EVENTO[ambiente])
    if erros_xsd:
        _dizer("O XSD OFICIAL RECUSOU O PEDIDO:\n  - " + "\n  - ".join(erros_xsd))
        return 1
    assinado = assinatura.assinar(xml, f"PRE{args.chave}101101", cert, args.algoritmo)
    if not _checar_antes_de_enviar(assinado, cert, cert.cnpj, ambiente):
        return 1
    pasta = registro.PASTA_REAL if real else registro.PASTA_SAIDA
    prefixo = f"{args.chave}_" if real else ""
    _dizer(f"\nCANCELAR a nota {'REAL' if real else 'de teste'} {args.chave}\n  Motivo: {args.motivo}"
           f"\n  Guardado: {_guardar(prefixo + 'pedido_cancelamento.xml', assinado, pasta)}")
    if not _confirmar(FRASE_CANCELAR[ambiente]):
        _dizer("Cancelado. Nada foi enviado.")
        return 0
    try:
        r = cliente.Cliente(cert, ambiente=ambiente).enviar(f"{base}/nfse/{args.chave}/eventos",
                                         {"pedidoRegistroEventoXmlGZipB64": cliente.compactar(cliente.com_declaracao(assinado))})
    except cliente.ErroRede as erro:
        _dizer(f"{erro}\nNÃO sei se o cancelamento valeu. Rode 'consultar{' --producao' if real else ''} --chave {args.chave}' antes de tentar de novo.")
        return 1
    _mostrar_resposta(r)
    _guardar(registro.ARQ_CANCELAMENTO.format(chave=args.chave) if real else "resposta_cancelamento.json", r.texto, pasta)
    return 0 if r.status in (200, 201) else 1


def cmd_danfse(args):
    """Offline: gera o PDF do DANFSe a partir do XML da NFS-e (a API do governo foi suspensa em 03/08/2026)."""
    from . import danfse
    origem = Path(args.xml)
    if args.saida:
        destino = Path(args.saida)
    elif registro.PASTA_REAL.name in origem.parts:              # nota real: o PDF fica ao lado do XML, em saida_nfse_real/
        destino = origem.with_suffix(".pdf")
    else:
        destino = registro.PASTA_SAIDA / (origem.stem + ".pdf")
    destino.parent.mkdir(parents=True, exist_ok=True)
    d = danfse.gerar_pdf(origem, destino)
    _dizer(f"DANFSe da NFS-e nº {d['n_nfse']} (chave {d['chave']}) guardado em {destino}")
    if d["amb"] == "2":
        _dizer("Ambiente de teste: o PDF traz 'NFS-e SEM VALIDADE JURÍDICA'.")
    return 0


def montar_parser():
    p = argparse.ArgumentParser(prog="python -m nfse.primeiro_teste", description=__doc__.split("\n\n")[0])
    sub = p.add_subparsers(dest="comando", required=True)

    def com_pfx(nome, ajuda, funcao):
        s = sub.add_parser(nome, help=ajuda)
        s.add_argument("--pfx", required=True, help="caminho do certificado .pfx/.p12 (a senha é pedida à parte)")
        s.set_defaults(funcao=funcao)
        return s

    com_pfx("certificado", "confere validade, CNPJ e finalidade (offline)", cmd_certificado).add_argument("--cnpj-hotel", default=None)
    com_pfx("assinatura", "assina um DPS inventado com SHA-256 e SHA-1 (offline)", cmd_assinatura)
    com_pfx("conexao", "consultas que não gravam nada (online)", cmd_conexao).add_argument(
        "--producao", action="store_true", help="PRODUÇÃO: confirma o endereço do Sefin real (ADR-14); só consulta")
    e = com_pfx("emitir", "emite UMA nota (teste ou REAL, conforme o 'perfil' do arquivo), com confirmação digitada", cmd_emitir)
    e.add_argument("--dados", default="nfse/nota.json", help="arquivo único com os dados da nota (padrão: nfse/nota.json)")
    e.add_argument("--xsd", default=None, help="XSD oficial do DPS (padrão: 1.01 no teste, 1.02 na nota real)")
    e.add_argument("--algoritmo", choices=sorted(assinatura.ALGORITMOS), default="sha256")
    com_pfx("apis", "baixa a documentação (Swagger) das APIs de produção com o certificado; só leitura", cmd_apis)
    d = sub.add_parser("danfse", help="gera o PDF do DANFSe a partir do XML da nota (offline, sem certificado)")
    d.add_argument("--xml", default="saida_nfse_teste/nfse_emitida.xml")
    d.add_argument("--saida", default=None)
    d.set_defaults(funcao=cmd_danfse)
    c = com_pfx("consultar","consulta nota ou DPS", cmd_consultar)
    c.add_argument("--chave")
    c.add_argument("--dps-id")
    c.add_argument("--producao", action="store_true", help="consulta na PRODUÇÃO (nota real)")
    x = com_pfx("cancelar", "cancela uma nota (de teste, ou REAL com --producao), com confirmação digitada", cmd_cancelar)
    x.add_argument("--producao", action="store_true", help="cancela nota REAL (frase: CANCELAR NOTA REAL)")
    x.add_argument("--chave", required=True)
    x.add_argument("--motivo", required=True)
    x.add_argument("--motivo-codigo", default="1", help="1 = erro na emissão, 2 = serviço não prestado, 9 = outros")
    x.add_argument("--xsd", default=None, help="XSD oficial do evento (padrão: 1.01 no teste, 1.02 na nota real)")
    x.add_argument("--algoritmo", choices=sorted(assinatura.ALGORITMOS), default="sha256")
    return p


def main(argv=None):
    args = montar_parser().parse_args(argv)
    return args.funcao(args)


if __name__ == "__main__":
    sys.exit(main())
