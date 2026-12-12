"""Processo contínuo de cada PC.

Todos: acompanham Itens Enviados e o Dropbox e atualizam selo/tags dos e-mails de solicitação.
Só o principal: atende os comandos do menu da planilha e publica sinal de vida e cota de envio.
"""
import datetime
import logging
import msvcrt
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sistema.console_utf8 import garantir_utf8

garantir_utf8()

from sistema import armazem
from config import PASTA_ESTADO, ErroDeConfig, carregar_config, e_principal, sem_outlook
from notas.controle_nf import (CORES_CATEGORIAS, MINIMO_TEXTO_LEGIVEL, abrir_registro, assunto_com_contador, e_email_do_robo,
                         ler_assunto_nf, categorias_atualizadas, nfs_sem_prova, paragrafo_status, reconferir, resumo_email,
                         trocar_paragrafo_status)
from sistema.log_util import configurar_logging
from painel import desempenho
from emails import cortesia, outlook_vivo
import ajustes

logger = configurar_logging("conferente")

CAMINHO_REGISTRO = armazem.caminho("controle_nf.json")
CLASSE_EMAIL = 43
MAX_ITENS_POR_CONTA = ajustes.valor("outlook.max_itens_por_conta")
SOBREPOSICAO = datetime.timedelta(minutes=5)   # relê um pouco pra trás; aplicar é idempotente


def _data_outlook(valor):
    # Contas POP: SentOn/ReceivedTime vêm com a hora local marcada como UTC
    return valor.replace(tzinfo=None) if getattr(valor, "tzinfo", None) else valor


def _enderecos(item):
    enderecos = set()
    try:
        for r in item.Recipients:
            endereco = (r.Address or "").strip().lower()
            if "@" not in endereco:
                try:
                    endereco = r.AddressEntry.GetExchangeUser().PrimarySmtpAddress.lower()
                except Exception:
                    continue
            enderecos.add(endereco)
    except Exception:
        pass
    return enderecos


SCRIPT_OCR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Automacoes", "ler_pdf_ocr.ps1")
_textos_lidos = {}   # EntryID -> texto


def _texto_pdf(caminho):
    try:
        from pypdf import PdfReader
        return "\n".join((p.extract_text() or "") for p in PdfReader(caminho).pages[:5])
    except Exception:
        return ""


def _texto_ocr(caminho):
    """OCR nativo do Windows via Automacoes/ler_pdf_ocr.ps1, para PDF que é imagem."""
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", SCRIPT_OCR, caminho],
                           capture_output=True, timeout=120, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return r.stdout.decode("utf-8", errors="replace")
    except Exception as e:
        logger.debug(f"OCR falhou ({e})")
        return ""


def texto_da_nota(item):
    """Texto de todos os anexos PDF/XML do e-mail, em cache por EntryID."""
    chave = item.EntryID
    if chave in _textos_lidos:
        return _textos_lidos[chave]
    pasta = tempfile.mkdtemp(prefix="nf_")
    partes = []
    try:
        for i, anexo in enumerate(item.Attachments):
            nome = (anexo.FileName or "").lower()
            if not nome.endswith((".pdf", ".xml")):
                continue
            caminho = os.path.join(pasta, f"anexo{i}{os.path.splitext(nome)[1]}")
            anexo.SaveAsFile(caminho)
            partes.append(_ler_arquivo_de_nota(caminho))
    except Exception as e:
        logger.warning(f"⚠️ Não consegui abrir o anexo de \"{item.Subject}\" ({e}).")
    finally:
        shutil.rmtree(pasta, ignore_errors=True)
    _textos_lidos[chave] = "\n".join(partes)
    return _textos_lidos[chave]


def _ler_arquivo_de_nota(caminho):
    if caminho.lower().endswith(".xml"):
        with open(caminho, "r", encoding="utf-8", errors="replace") as f:
            return f.read()
    texto = _texto_pdf(caminho)
    if len(texto.strip()) < MINIMO_TEXTO_LEGIVEL:
        texto = _texto_ocr(caminho) or texto
    return texto


def texto_de_arquivo_dropbox(caminho_original):
    """Lê uma cópia temporária: o arquivo original do Dropbox nunca é aberto nem tocado."""
    pasta = tempfile.mkdtemp(prefix="nf_dropbox_")
    try:
        copia = os.path.join(pasta, "nota" + os.path.splitext(caminho_original)[1].lower())
        shutil.copyfile(caminho_original, copia)
        return _ler_arquivo_de_nota(copia)
    except Exception as e:
        logger.debug(f"Não consegui ler {caminho_original} ({e})")
        return ""
    finally:
        shutil.rmtree(pasta, ignore_errors=True)


MAX_NOTAS_DROPBOX_POR_VOLTA = ajustes.valor("outlook.max_notas_dropbox_por_volta")
_proxima_dropbox = 0.0


def _nome_da_fonte(pasta):
    """'...\\PC 2 - CLARA\\Notas Fiscais Hóspedes\\2026 - CLARA' -> 'PC 2 - CLARA'"""
    return next((p for p in pasta.replace("/", "\\").split("\\") if p.upper().startswith("PC ")), os.path.basename(pasta))


def varrer_dropbox(registro, cfg, agora):
    """Somente leitura. -> quantas solicitações ganharam ✅"""
    global _proxima_dropbox
    conf = cfg.get("dropbox_notas") or {}
    if not conf.get("ativo") or time.monotonic() < _proxima_dropbox:
        return 0
    mais_antiga = registro.data_mais_antiga_aberta()
    if not mais_antiga:
        return 0
    limite = max(datetime.datetime.fromisoformat(mais_antiga) - datetime.timedelta(days=1),
                 agora - datetime.timedelta(days=int(cfg["conferencia"]["dias_maximos"])))

    novos = []
    for pasta in conf.get("pastas", []):
        fonte = _nome_da_fonte(pasta)
        try:
            with os.scandir(pasta) as entradas:   # sem recursão, de propósito
                for e in entradas:
                    if not e.is_file() or not e.name.lower().endswith((".pdf", ".xml")):
                        continue
                    modificado = datetime.datetime.fromtimestamp(e.stat().st_mtime)
                    if modificado < limite:
                        continue
                    marca = modificado.isoformat(timespec="seconds")
                    if registro.dropbox.get(e.path) == marca:
                        continue
                    nf = ler_assunto_nf(os.path.splitext(e.name)[0])
                    if not nf:
                        registro.dropbox[e.path] = marca
                        continue
                    novos.append((modificado, e.path, nf, fonte, marca))
        except OSError as e:
            logger.warning(f"⚠️ Não consegui olhar a pasta do Dropbox {pasta} ({e}).")

    novos.sort(reverse=True)
    mudancas = 0
    for modificado, caminho, nf, fonte, marca in novos[:MAX_NOTAS_DROPBOX_POR_VOLTA]:
        ref = registro.aplicar_nota_dropbox(caminho, nf, modificado,
                                            lambda c=caminho: texto_de_arquivo_dropbox(c), fonte)
        registro.dropbox[caminho] = marca
        if ref:
            sol = registro.solicitacoes[ref]
            logger.info(f"✅ NF {nf[0]} (Dropbox, {fonte}) · {sol['hotel']} · {sol['nome']} — "
                        f"{sol['nfs'][nf[0]]['prova']}")
            mudancas += 1
    faltam = len(novos) - MAX_NOTAS_DROPBOX_POR_VOLTA
    if faltam > 0:
        logger.info(f"📂 Dropbox: faltam {faltam} nota(s) pra ler — continuo na próxima volta.")
    else:
        _proxima_dropbox = time.monotonic() + 60 * int(conf.get("intervalo_minutos", 5))
    corte = limite.isoformat(timespec="seconds")
    for caminho in [c for c, m in registro.dropbox.items() if m < corte]:
        del registro.dropbox[caminho]
    return mudancas


def _anexos(item):
    try:
        return [a.FileName for a in item.Attachments]
    except Exception:
        return []


def varrer_enviados(namespace, registro, cfg, agora):
    """Aplica os enviados novos de todas as contas. -> quantos mudaram alguma solicitação"""
    mais_antiga = registro.data_mais_antiga_aberta()
    if not mais_antiga:
        return 0
    conf = cfg["conferencia"]
    limite = max(datetime.datetime.fromisoformat(mais_antiga) - datetime.timedelta(days=1),
                 agora - datetime.timedelta(days=int(conf["dias_maximos"])))
    extensoes = conf["extensoes_anexo_nf"]
    mudancas = 0

    for conta in namespace.Accounts:
        cortesia.respirar()
        smtp = (conta.SmtpAddress or "").strip().lower()
        try:
            pasta = conta.DeliveryStore.GetDefaultFolder(5)   # olFolderSentMail
            itens = pasta.Items
            itens.Sort("[SentOn]", True)
        except Exception as e:
            logger.warning(f"⚠️ Não consegui abrir Itens Enviados de {smtp}: {e}")
            continue

        marca = registro.varredura.get(smtp)
        corte = max(limite, datetime.datetime.fromisoformat(marca) - SOBREPOSICAO) if marca else limite
        mais_novo = datetime.datetime.fromisoformat(marca) if marca else None
        for i, item in enumerate(itens):
            if i >= MAX_ITENS_POR_CONTA:
                break
            try:
                if getattr(item, "Class", CLASSE_EMAIL) != CLASSE_EMAIL:
                    continue
                enviado_em = _data_outlook(item.SentOn)
                if enviado_em < corte:
                    break
                if mais_novo is None or enviado_em > mais_novo:
                    mais_novo = enviado_em
                if registro.ja_processado(item.EntryID):
                    continue
                resultado = registro.aplicar_envio({
                    "entry_id": item.EntryID, "conta": smtp, "destinatarios": _enderecos(item),
                    "assunto": item.Subject or "", "data": enviado_em, "anexos": _anexos(item),
                }, extensoes, ler_texto=lambda item=item: texto_da_nota(item))
            except Exception as e:
                logger.debug(f"Item ilegível em {smtp}: {e}")
                continue
            if resultado:
                ref, tipo = resultado
                sol = registro.solicitacoes[ref]
                prova = ""
                if tipo == "nf":
                    nf = next((d for d in sol["nfs"].values() if d["entry_id"] == item.EntryID), {})
                    prova = f" — {'confira: ' if nf.get('conferir') else ''}{nf.get('prova', '')}"
                logger.info(f"{'✅ NF' if tipo == 'nf' else '💬 Tratativa'} · {sol['hotel']} · {sol['nome']} "
                            f"· \"{item.Subject}\" ({ref}){prova}")
                mudancas += 1
        if mais_novo:
            registro.varredura[smtp] = mais_novo.isoformat(timespec="seconds")
    return mudancas


def reconferir_antigas(namespace, registro):
    """Relê notas marcadas antes da conferência por conteúdo existir; desfaz o ✅ se não baterem."""
    mudancas = 0
    for ref, numero, entry_id in nfs_sem_prova(registro):
        try:
            texto = texto_da_nota(namespace.GetItemFromID(entry_id))
        except Exception as e:
            logger.debug(f"Não achei o e-mail da NF {numero} pra reconferir ({e})")
            continue
        resultado, prova = reconferir(registro, ref, numero, texto)
        sol = registro.solicitacoes[ref]
        if resultado == "nao_confere":
            logger.warning(f"↩️ NF {numero} NÃO é de {sol['nome']} ({sol['hotel']}) — desfiz o ✅. ({prova})")
        else:
            logger.info(f"🔎 NF {numero} reconferida pra {sol['nome']}: {resultado} — {prova}")
        mudancas += 1
    return mudancas


def _contas_por_smtp(namespace):
    """{endereço: conta} das contas deste Outlook, perguntando UMA vez. Cada pergunta é uma ida ao Outlook, que responde
    pela mesma fila da tela: perguntar de novo a cada pendente (1.640 pedidos x 19 contas no PC do João, 12/12/2026)
    deixava o Outlook ocupado ~65 s por volta e travando para quem estava usando."""
    contas = {}
    for conta in namespace.Accounts:
        contas.setdefault((conta.SmtpAddress or "").strip().lower(), conta)
    return contas


# Procura do e-mail de solicitação (02/12/2026, Outlook travando no PC do João: 2.748 de 2.781 linhas do dia eram
# "Ainda não achei o consolidado"). Antes: uma procura inteira POR PEDIDO, abrindo o texto de até 300 e-mails por pasta,
# repetida em toda volta e para sempre. Agora: uma passada por caixa procurando todos juntos, cada e-mail aberto uma vez,
# com tempo limite por volta e, não achando, espera crescente antes de procurar de novo.
CODIGO_CONSOLIDADO = re.compile(r"NF-[0-9A-F]{10}")
ESPERAS_PROCURA = (10 * 60, 60 * 60, 24 * 60 * 60)   # não achou: tenta em 10 min, depois 1 h, depois 1 vez por dia
ORCAMENTO_PROCURA_S = 8.0                             # no máximo isto de procura por volta; o resto fica para a próxima
PAUSA_A_CADA, PAUSA_S = 25, 0.2                       # respiro para o Outlook atender quem está usando
MAX_ITENS_POR_PASTA, MAX_LEMBRADOS = 300, 20000
_codigos_do_item = {}                                 # EntryID -> códigos que o texto tem (para não abrir de novo)


def _procurar_consolidados(pasta, codigos, ate, achados, contagem, profundidade=0):
    """Procura vários códigos numa passada (com subpastas: a equipe move os e-mails). Preenche `achados` {código: item}.
    -> False se parou por falta de tempo (a próxima volta continua; o que já foi aberto não é aberto de novo)."""
    try:
        itens = pasta.Items
        itens.Sort("[ReceivedTime]", True)
        for i, item in enumerate(itens):
            if i >= MAX_ITENS_POR_PASTA or all(c in achados for c in codigos):
                break
            try:
                entry = item.EntryID
                lembrados = _codigos_do_item.get(entry)
                if lembrados is not None and not any(c in lembrados and c not in achados for c in codigos):
                    continue
                if time.monotonic() >= ate:
                    return False
                corpo = item.Body or ""
                contagem[0] += 1
                if contagem[0] % PAUSA_A_CADA == 0:
                    time.sleep(PAUSA_S)
                if len(_codigos_do_item) >= MAX_LEMBRADOS:
                    _codigos_do_item.clear()
                _codigos_do_item[entry] = frozenset(CODIGO_CONSOLIDADO.findall(corpo))
                for codigo in codigos:
                    if codigo not in achados and codigo in corpo and e_email_do_robo(item.Subject, corpo, codigo):
                        achados[codigo] = item
            except Exception:
                continue
    except Exception:
        pass
    if profundidade < 2 and not all(c in achados for c in codigos):
        try:
            for sub in pasta.Folders:
                if not _procurar_consolidados(sub, codigos, ate, achados, contagem, profundidade + 1):
                    return False
        except Exception:
            pass
    return True


def _achar_pendentes(namespace, registro, agora):
    """-> {código: item} dos e-mails de solicitação que precisam do selo. Pelo endereço guardado quando vale; os outros numa
    passada por caixa. Quem não aparece numa passada completa só é procurado de novo depois da espera."""
    achados, por_caixa, contas = {}, {}, None
    for codigo, dados in registro.emails.items():
        if not dados.get("precisa_atualizar"):
            continue
        if contas is None:
            contas = _contas_por_smtp(namespace)
        conta = contas.get(dados["destinatario"])
        if conta is None:
            if not dados.get("avisado_fora"):
                logger.warning(f"⚠️ {codigo} foi pra {dados['destinatario']}, que não está neste Outlook — "
                               f"o selo ✅ só aparece se o conferente rodar na máquina dessa caixa.")
                dados["avisado_fora"] = True
            continue
        if dados.get("entry_id_recebido"):
            try:
                item = namespace.GetItemFromID(dados["entry_id_recebido"], conta.DeliveryStore.StoreID)
                if codigo in (item.Body or "") and e_email_do_robo(item.Subject, item.Body, codigo):
                    achados[codigo] = item
                    continue
            except Exception:
                pass
        if str(dados.get("procurar_depois", "")) > agora.isoformat(timespec="seconds"):
            continue
        por_caixa.setdefault(dados["destinatario"], (conta, []))[1].append(codigo)

    if not por_caixa:
        return achados
    inicio = time.monotonic()
    contagem, faltaram, completas = [0], 0, True
    for destinatario, (conta, codigos) in por_caixa.items():
        try:
            entrada = conta.DeliveryStore.GetDefaultFolder(6)   # olFolderInbox
        except Exception as e:
            logger.debug(f"caixa de entrada de {destinatario}: {e}")
            continue
        completa = _procurar_consolidados(entrada, codigos, inicio + ORCAMENTO_PROCURA_S, achados, contagem)
        completas = completas and completa
        for codigo in codigos:
            if codigo in achados:
                continue
            faltaram += 1
            if completa:
                dados = registro.emails[codigo]
                vezes = int(dados.get("tentativas", 0))
                espera = ESPERAS_PROCURA[min(vezes, len(ESPERAS_PROCURA) - 1)]
                dados["tentativas"] = vezes + 1
                dados["procurar_depois"] = (agora + datetime.timedelta(seconds=espera)).isoformat(timespec="seconds")
                logger.info(f"ℹ️ Ainda não achei o consolidado {codigo} na caixa de {destinatario} "
                            f"(pode não ter chegado) — procuro de novo em {espera // 60} min.")
    logger.info(f"🔎 Procura de consolidados: {sum(len(c) for _, c in por_caixa.values())} pendente(s), "
                f"{contagem[0]} e-mail(s) aberto(s), {faltaram} sem achar, {time.monotonic() - inicio:.1f} s"
                f"{'' if completas else ' (continua na próxima volta)'}")
    return achados


def _esta_aberto(outlook, item):
    try:
        for janela in outlook.Inspectors:
            if janela.CurrentItem.EntryID == item.EntryID:
                return True
    except Exception:
        pass
    return False


def atualizar_consolidados(outlook, namespace, registro, agora=None):
    """Reescreve selo, contador do assunto e categorias dos e-mails recebidos marcados pra atualizar."""
    atualizados = 0
    achados = _achar_pendentes(namespace, registro, agora or datetime.datetime.now())
    for codigo, item in achados.items():
        dados = registro.emails[codigo]
        dados["entry_id_recebido"] = item.EntryID
        dados.pop("tentativas", None)
        dados.pop("procurar_depois", None)

        if _esta_aberto(outlook, item):   # salvar com o inspector aberto gera conflito de versão
            logger.info(f"ℹ️ {codigo} está aberto numa janela — atualizo quando fechar.")
            continue

        solicitacoes = [registro.solicitacoes[r] for r in dados["refs"] if r in registro.solicitacoes]
        corpo = item.HTMLBody
        sem_marcador = 0
        for ref in dados["refs"]:
            if ref not in registro.solicitacoes:
                continue
            corpo, achou = trocar_paragrafo_status(corpo, ref, paragrafo_status(ref, registro.solicitacoes[ref]))
            sem_marcador += 0 if achou else 1
        feitas, total, tem_tratativa = resumo_email(solicitacoes)
        item.HTMLBody = corpo
        item.Subject = assunto_com_contador(item.Subject, feitas, total)
        item.Categories = categorias_atualizadas(item.Categories, feitas, total, tem_tratativa)
        item.Save()
        dados["precisa_atualizar"] = False
        atualizados += 1
        aviso = f" ({sem_marcador} bloco(s) sem marcador — e-mail antigo?)" if sem_marcador else ""
        logger.info(f"📝 {codigo} atualizado: {feitas}/{total} ✅{aviso}")
    return atualizados


def garantir_categorias(namespace):
    try:
        existentes = {c.Name for c in namespace.Categories}
        for nome, cor in CORES_CATEGORIAS.items():
            if nome not in existentes:
                namespace.Categories.Add(nome, cor)
    except Exception as e:
        logger.debug(f"Não consegui criar as categorias coloridas ({e}) — o texto aparece do mesmo jeito.")


NOTAS_DIVIDIDAS_SEGUNDOS = ajustes.valor("outlook.notas_divididas_segundos")
ESPELHO_EMAILS_SEGUNDOS = ajustes.valor("outlook.espelho_emails_segundos")   # aba E-mails do Painel: pendentes das caixas deste PC
CONFIRMAR_NFS_SEGUNDOS = ajustes.valor("outlook.confirmar_nfs_segundos")   # NF enviada / tratativa / e-mail do hóspede chegam na fila de todos em ~2 min
VIGIA_SEGUNDOS = ajustes.valor("outlook.vigia_segundos")   # vigia_outlook: só olha; e-mail novo antecipa a conferência e o espelho (era 20 s)
MIN_ENTRE_CONFERENCIAS = ajustes.valor("outlook.min_entre_conferencias_segundos")   # conferência completa leva ~15 s: no máximo uma a cada 30 s por PC
_ja_olhados = set()


def _e_email_de_solicitacao(item, remetente_antigo):
    try:
        corpo = item.Body or ""
        return ("Código de envio: NF-" in corpo) or str(item.SenderEmailAddress or "").lower() == remetente_antigo
    except Exception:
        return False


def marcar_notas_divididas(namespace, cfg, dias=45, so_conta=None):
    """Categoria "Nota dividida" nos e-mails de solicitação (dos dois robôs) que pedem mais de uma nota."""
    from notas.controle_nf import CATEGORIA_DIVIDIDA, pede_nota_dividida
    remetente_antigo = str(cfg.get("robo_antigo", {}).get("remetente", "redeandrade.notafiscal@gmail.com")).lower()
    desde = datetime.datetime.now() - datetime.timedelta(days=dias)
    marcados = 0
    for conta in namespace.Accounts:
        if so_conta and (conta.SmtpAddress or "").lower() != so_conta:
            continue
        cortesia.respirar()
        try:
            itens = conta.DeliveryStore.GetDefaultFolder(6).Items
            itens.Sort("[ReceivedTime]", True)
        except Exception:
            continue
        for item in itens:
            try:
                if item.ReceivedTime.replace(tzinfo=None) < desde:
                    break
                chave = item.EntryID
            except Exception:
                continue
            if chave in _ja_olhados:
                continue
            _ja_olhados.add(chave)
            if not _e_email_de_solicitacao(item, remetente_antigo):
                continue
            atuais = [c.strip() for c in re.split(r"[;,]", item.Categories or "") if c.strip()]
            if CATEGORIA_DIVIDIDA in atuais or not pede_nota_dividida(item.Body or ""):
                continue
            item.Categories = ", ".join(atuais + [CATEGORIA_DIVIDIDA])
            item.Save()
            marcados += 1
            logger.info(f"🔀 Nota dividida: '{(item.Subject or '')[:70]}' ({conta.SmtpAddress})")
    return marcados


def uma_volta(outlook, namespace, cfg, agora=None):
    from notas import controle_nf
    controle_nf.VISUAL = cfg.get("visual_email", "classico")
    agora = agora or datetime.datetime.now()
    with abrir_registro(CAMINHO_REGISTRO) as registro:
        if not registro.emails:
            return 0, 0
        mudancas = varrer_enviados(namespace, registro, cfg, agora)
        mudancas += reconferir_antigas(namespace, registro)
        mudancas += varrer_dropbox(registro, cfg, agora)
        mudancas += registro.igualar_gemeas()
        atualizados = atualizar_consolidados(outlook, namespace, registro)
    return mudancas, atualizados


def _travar_instancia_unica():
    """-> arquivo travado (manter aberto enquanto o processo vive) | None se já há outro."""
    os.makedirs(PASTA_ESTADO, exist_ok=True)
    arquivo = open(armazem.caminho("_conferente.lock"), "a+b")
    try:
        msvcrt.locking(arquivo.fileno(), msvcrt.LK_NBLCK, 1)
        return arquivo
    except OSError:
        arquivo.close()
        return None


# --- Comandos do menu da planilha (aba Status) ---
TICK_SEGUNDOS = ajustes.valor("outlook.tick_segundos")
SINAL_ONLINE_SEGUNDOS = ajustes.valor("outlook.sinal_online_segundos")
PEDIDO_EXPIRA = datetime.timedelta(minutes=30)


def _agora_txt():
    return datetime.datetime.now().strftime("%d/%m %H:%M")


IDENTIDADE_SEGUNDOS = ajustes.valor("outlook.identidade_segundos")


def _identificar(cfg):
    try:
        import pythoncom
        import identidade
        from central.backend_roteado import criar_backend
        pythoncom.CoInitialize()
        ns = outlook_vivo.aplicativo().GetNamespace("MAPI")
        dados = identidade.detectar(cfg, ns, criar_backend(cfg, somente_leitura=True))
        papel = carregar_config()["papel"]
        logger.info(f"🪪 Este PC: {dados.get('agente') or '?'} → papel {papel}")
    except Exception as e:
        logger.warning(f"⚠️ Não consegui identificar este PC agora ({e}) — mantenho o que já sabia.")


class _SoConferente(Exception):
    pass


def publicar_sinal(backend, cfg):
    from central.sheets import LINHA_CONFIG, LINHA_ONLINE, config_publica, escrever_linhas_status
    escrever_linhas_status(backend, cfg, {
        LINHA_CONFIG: config_publica(cfg),
        LINHA_ONLINE: datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
    })


def publicar_cota(backend, namespace, cfg):
    if backend is None:
        return
    from emails.cota_envio import medir
    from central.sheets import LINHA_COTA, escrever_linhas_status
    escrever_linhas_status(backend, cfg, {LINHA_COTA: medir(namespace, cfg)})


def _ler_selecao_status(backend, cfg):
    from central.sheets import LINHA_SELECAO
    dados, _ = backend.ler_abas(cfg["planilha_central_id"], [cfg["aba_status"]])
    linhas = dados.get(cfg["aba_status"], [])
    return linhas[LINHA_SELECAO - 1][1] if len(linhas) >= LINHA_SELECAO and len(linhas[LINHA_SELECAO - 1]) > 1 else ""


class AndamentoNaPlanilha(logging.Handler):
    """Handler de logging que espelha o log numa célula da aba Status (o menu mostra ao vivo)."""
    INTERVALO = 4
    MAX_LINHAS = 150
    IGNORAR = ("urllib3", "google", "gspread", "requests")

    def __init__(self, backend, cfg, linha=None):
        super().__init__(logging.INFO)
        self.backend, self.cfg, self.linha = backend, cfg, linha
        self.linhas, self.ultima_gravacao, self.gravando = [], 0.0, False

    def emit(self, record):
        if record.name.startswith(self.IGNORAR) or set(record.getMessage()) <= {"="}:
            return
        self.linhas.append(f"{datetime.datetime.fromtimestamp(record.created):%H:%M:%S}  {record.getMessage()}")
        self.linhas = self.linhas[-self.MAX_LINHAS:]
        if time.monotonic() - self.ultima_gravacao >= self.INTERVALO:
            self.gravar()

    def gravar(self):
        if self.gravando:   # o retry da própria gravação loga: evita recursão
            return
        self.gravando = True
        try:
            from central.sheets import LINHA_ANDAMENTO, escrever_linhas_status
            escrever_linhas_status(self.backend, self.cfg, {self.linha or LINHA_ANDAMENTO: "\n".join(self.linhas)})
            self.ultima_gravacao = time.monotonic()
        except Exception:
            pass
        finally:
            self.gravando = False


def atender_conferencia(backend, cfg, quem):
    """Comando CONFERIR_COPIA."""
    from central.sheets import LINHA_COMANDO, LINHA_CONFERENCIA, LINHA_RESPOSTA, escrever_linhas_status
    import conferir_copia
    escrever_linhas_status(backend, cfg, {LINHA_COMANDO: "CONFERINDO", LINHA_CONFERENCIA: "",
                                          LINHA_RESPOSTA: f"🔍 Conferindo a cópia (pedido por {quem or '?'} · {_agora_txt()})"})
    andamento = AndamentoNaPlanilha(backend, cfg, linha=LINHA_CONFERENCIA)
    logging.getLogger().addHandler(andamento)
    try:
        _, resumo = conferir_copia.rodar_com_trava()
    except Exception as e:
        logger.error(f"❌ A conferência parou com erro: {e}")
        resumo = f"A conferência parou com erro: {e}"
    finally:
        logging.getLogger().removeHandler(andamento)
        andamento.gravar()
    escrever_linhas_status(backend, cfg, {LINHA_COMANDO: "", LINHA_RESPOSTA: f"🔍 {resumo} · terminou {_agora_txt()}"})
    return True


def atender_pedido(backend, cfg):
    """Despacha o comando da aba Status. -> True se havia um comando."""
    from notas.historico import ORIGEM_CLAUDIO, ORIGEM_SEPARADO
    from central.sheets import LINHA_COMANDO, LINHA_RESPOSTA, LINHA_SELECAO, escrever_linhas_status, ler_comando
    comando, quem, quando = ler_comando(backend, cfg)
    if comando == "CONFERIR_COPIA":
        return atender_conferencia(backend, cfg, quem)
    if comando not in ("ENVIAR", "ENVIAR_SEPARADO"):
        return False
    if quando and datetime.datetime.now(datetime.timezone.utc) - quando > PEDIDO_EXPIRA:
        escrever_linhas_status(backend, cfg, {
            LINHA_COMANDO: "",
            LINHA_RESPOSTA: f"⌛ O pedido de {quando.astimezone():%d/%m %H:%M} expirou (o robô estava desligado). "
                            f"Clique em ⚡ Ativar Claudio de novo.",
        })
        return True

    import main as robo_envio
    selecao = None
    if comando == "ENVIAR_SEPARADO":
        texto = _ler_selecao_status(backend, cfg)
        selecao = robo_envio.ler_selecao(texto)
        if selecao is None:
            escrever_linhas_status(backend, cfg, {LINHA_COMANDO: "", LINHA_SELECAO: "",
                                                  LINHA_RESPOSTA: "⚠️ Envio separado sem hotel/linhas escolhidos — nada enviado."})
            return True
    origem = ORIGEM_SEPARADO if selecao else ORIGEM_CLAUDIO
    logger.info(f"⚡ {origem} pedido por {quem or '?'}" + (f" — {selecao['aba']} linhas {sorted(selecao['linhas'])}" if selecao else ""))
    from central.sheets import LINHA_ANDAMENTO
    escrever_linhas_status(backend, cfg, {LINHA_COMANDO: "EM ANDAMENTO", LINHA_ANDAMENTO: "",
                                          LINHA_RESPOSTA: f"🚀 Enviando... (pedido por {quem or '?'} · {_agora_txt()})"})
    andamento = AndamentoNaPlanilha(backend, cfg)
    logging.getLogger().addHandler(andamento)
    logger.info(f"📨 Pedido recebido de {quem or '?'} — começando.")
    try:
        codigo = robo_envio.rodar(codigo_se_ocupado=robo_envio.OCUPADO, origem=origem, quem=quem or "?",
                                  selecao=selecao)
    except Exception as e:
        codigo, erro = 1, e
        logger.error(f"❌ O envio parou com erro: {e}")
    else:
        erro = None
    finally:
        logging.getLogger().removeHandler(andamento)
        andamento.gravar()
    if codigo == robo_envio.OCUPADO:
        resposta = "⏳ Já tinha um envio rodando nesta máquina (Agendador). Espere alguns minutos e confira de novo."
    else:
        dados, _ = backend.ler_abas(cfg["planilha_central_id"], [cfg["aba_status"]])
        linhas = dados.get(cfg["aba_status"], [])
        resumo = (linhas[2][1] if len(linhas) > 2 and len(linhas[2]) > 1 else "") or (str(erro) if erro else "")
        resposta = f"{'✅' if codigo == 0 else '⚠️'} {resumo} · terminou {_agora_txt()}"
    escrever_linhas_status(backend, cfg, {LINHA_COMANDO: "", LINHA_SELECAO: "", LINHA_RESPOSTA: resposta})
    logger.info(f"⚡ {origem} terminou: {resposta}")
    return True


def avisar_paineis(cfg, o_que):
    """Gravou e-mail/NF novo na Central: avisa o Painel deste PC (ele repassa aos outros) pra reler agora, sem esperar
    a volta de 15 s (21/10/2026). Em segundo plano e sem erro: se não chegar, a tela pega na volta normal."""
    def avisar():
        try:
            from rede import rede_local
            from config import caminho_chave_google
            segredo = rede_local.segredo_da_chave(caminho_chave_google(cfg))
            if segredo:
                rede_local.perguntar(segredo, f"127.0.0.1:{rede_local.PORTA}", "novidade", {"o_que": o_que}, tempo=5)
        except Exception as e:
            logger.debug(f"aviso de novidade ao Painel: {e}")
    t = threading.Thread(target=avisar, daemon=True)
    t.start()
    return t


def _publicado(espelho):
    """O que o espelho já gravou na Central (muda = e-mail novo, respondido, lido... na aba do PC)."""
    estado = getattr(espelho, "estado", None) or {}
    return tuple(estado.get(k, "") for k in ("publicado", "publicado_textos", "publicado_pedidos"))


def main():
    uma_vez = "--uma-vez" in sys.argv
    try:
        cfg = carregar_config()
    except ErroDeConfig as e:
        logger.error(f"❌ {e}")
        return 1
    if sem_outlook(cfg):   # PC só com o Painel: nada de Guardião nem de volta no Outlook (ele abre o Outlook sozinho)
        logger.info("ℹ️ Este PC é só Painel (papel so_painel): o conferente não roda aqui e não abre o Outlook — sai.")
        return 0
    trava = _travar_instancia_unica()
    if trava is None:
        logger.info("ℹ️ Já tem um conferente rodando nesta máquina — este sai.")
        return 0
    from central import cota_google
    cota_google.configurar("conferente_principal" if e_principal(cfg) else "conferente")
    outlook_vivo.iniciar_guardiao()   # usuário, 13/10/2026: Outlook obrigatoriamente aberto (com janela) com o PC ligado

    import pythoncom
    from central.backend_roteado import criar_backend
    from central.sheets import garantir_rotulos_status

    intervalo = int(cfg["conferencia"]["intervalo_segundos"])
    logger.info(f"👀 Conferente de NF ligado (Itens Enviados a cada {intervalo}s; "
                f"pedidos do menu ⚡ Ativar Claudio a cada {TICK_SEGUNDOS}s).")
    categorias_ok = False
    backend = None
    proxima_conferencia = proximo_sinal = proxima_identidade = proxima_dividida = 0.0
    proxima_confirmacao = time.monotonic() + 60
    proximo_espelho, espelho, contagem, horaria = time.monotonic() + 30, None, None, None
    proximo_vigia, vigia, ultima_completa = time.monotonic() + 40, None, -1e9
    educado = cortesia.Adiamento()   # enquanto a pessoa usa o Outlook, as leituras esperam um pouco (12/12/2026)

    def adiada(nome):
        return not uma_vez and educado.adiar(nome)

    dropbox_antes = None   # marca das pastas de notas: mudou = NF nova (etiqueta "NF emitida" no e-mail do hóspede)
    proxima_faxina = time.monotonic() + 5 * 60   # faxina da Central: 1x por dia, só no principal (faxina.py)
    vigia_form = None   # cópia rápida dos formulários (23/10/2026): linha própria, só no principal
    while True:
        agora = time.monotonic()
        try:
            cfg = carregar_config()   # hot reload
        except ErroDeConfig as e:
            logger.error(f"❌ {e}")
        if sem_outlook(cfg):   # o papel mudou para só Painel com o conferente rodando: para de mexer no Outlook
            logger.info("ℹ️ O papel deste PC virou so_painel: o conferente para.")
            return 0

        if agora >= proxima_identidade:
            _identificar(cfg)
            proxima_identidade = agora + IDENTIDADE_SEGUNDOS
            cfg = carregar_config()

        try:
            if not e_principal(cfg):
                raise _SoConferente
            if backend is None:
                backend = criar_backend(cfg)
                garantir_rotulos_status(backend, cfg)
            if agora >= proximo_sinal:
                publicar_sinal(backend, cfg)
                proximo_sinal = agora + SINAL_ONLINE_SEGUNDOS
            if atender_pedido(backend, cfg):
                proxima_conferencia = 0.0
            if agora >= proxima_faxina:
                proxima_faxina = agora + 60 * 60
                try:
                    from central import faxina
                    faxina.rodar(backend, cfg)
                except Exception as e:
                    logger.warning(f"⚠️ Faxina da Central não rodou ({e}) — tento de novo em 1 h.")
        except _SoConferente:
            pass
        except Exception as e:
            logger.warning(f"⚠️ Não consegui falar com a planilha ({e}) — tento de novo em {TICK_SEGUNDOS}s.")
            backend = None

        if vigia_form is None and e_principal(cfg):
            try:
                from central import vigia_formularios
                vigia_form = vigia_formularios.iniciar(cfg, lambda: avisar_paineis(carregar_config(), "formulario")) or False
            except Exception as e:
                logger.warning(f"⚠️ Vigia dos formulários não ligou ({e}) — a cópia continua de 10 em 10 min.")
                vigia_form = False

        if agora >= proxima_conferencia and not adiada("conferencia"):
            try:
                pythoncom.CoInitialize()
                outlook = outlook_vivo.aplicativo()
                namespace = outlook.GetNamespace("MAPI")
                if not categorias_ok:
                    garantir_categorias(namespace)
                    categorias_ok = True
                with desempenho.MEDIDOR.medir("conferente.uma_volta", logger=logger):
                    uma_volta(outlook, namespace, cfg)
                if agora >= proxima_dividida:
                    marcar_notas_divididas(namespace, cfg)
                    proxima_dividida = agora + NOTAS_DIVIDIDAS_SEGUNDOS
            except outlook_vivo.SemOutlook:
                pass   # PC sem Outlook: o guardião já registrou uma vez (07/12/2026); nada a conferir aqui
            except Exception as e:
                logger.warning(f"⚠️ Volta do conferente falhou ({e}) — tento de novo em {intervalo}s.")
            try:
                if e_principal(cfg):
                    with desempenho.MEDIDOR.medir("conferente.publicar_cota", logger=logger):
                        publicar_cota(backend, namespace, cfg)
            except outlook_vivo.SemOutlook:
                pass
            except Exception as e:
                logger.warning(f"⚠️ Não consegui medir a cota de envio ({e}).")
            proxima_conferencia = time.monotonic() + intervalo

        try:   # a cada volta (10 s): aviso de certificado do Outlook (nome do servidor diferente) trava a fila de envio
            from emails import aviso_certificado
            with desempenho.MEDIDOR.medir("conferente.aviso_certificado", logger=logger):
                aviso_certificado.responder_avisos()
        except Exception as erro:
            logger.debug(f"aviso de certificado: {erro}")

        if agora >= proximo_vigia and not adiada("vigia"):
            # Vigia (20 s): só olha o Outlook. E-mail novo enviado/recebido -> conferência e espelho agora.
            try:
                pythoncom.CoInitialize()
                namespace = outlook_vivo.aplicativo().GetNamespace("MAPI")
                from emails import vigia_outlook
                vigia = vigia or vigia_outlook.Vigia()
                with desempenho.MEDIDOR.medir("conferente.vigia_outlook", logger=logger):
                    novos = vigia.novidades(namespace)
                from emails import envio_nf
                marca = envio_nf.marca_das_pastas(cfg)
                if dropbox_antes is not None and marca != dropbox_antes:
                    envio_nf.listar_notas_dropbox(cfg, forcar=True)
                    logger.info("🧾 NF nova no Dropbox — conferindo os e-mails dos hóspedes agora")
                    quando = max(agora, ultima_completa + MIN_ENTRE_CONFERENCIAS)
                    proximo_espelho = min(proximo_espelho, quando)
                    if e_principal(cfg):   # só o principal lê o Dropbox na confirmação: "NF emitida" já, não em 2 min
                        proxima_confirmacao = min(proxima_confirmacao, quando)
                dropbox_antes = marca
                if any(novos.values()):
                    logger.info(f"👁️ Outlook: {novos['enviado']} enviado(s), {novos['recebido']} recebido(s) novo(s)"
                                f"{' e ' + str(novos.get('saiu', 0)) + ' saiu(saíram) da Caixa de Entrada' if novos.get('saiu') else ''}"
                                f" — conferindo agora")
                    quando = max(agora, ultima_completa + MIN_ENTRE_CONFERENCIAS)
                    proxima_confirmacao = min(proxima_confirmacao, quando)
                    proximo_espelho = min(proximo_espelho, quando)
            except Exception as e:
                logger.debug(f"vigia do Outlook: {e}")
            proximo_vigia = time.monotonic() + VIGIA_SEGUNDOS

        if (agora >= proxima_confirmacao or agora >= proximo_espelho) and not adiada("confirmacao"):
            try:
                pythoncom.CoInitialize()
                namespace = outlook_vivo.aplicativo().GetNamespace("MAPI")
            except Exception as e:
                if not isinstance(e, outlook_vivo.SemOutlook):
                    logger.warning(f"⚠️ Outlook indisponível ({e}) — confiro de novo em 2 min.")
                namespace = None
                proxima_confirmacao = agora + CONFIRMAR_NFS_SEGUNDOS
                proximo_espelho = agora + ESPELHO_EMAILS_SEGUNDOS
            if namespace is not None and agora >= proxima_confirmacao:
                # NFs de todas as solicitações da Central -> aba Tratamento (o painel de todos os PCs vê).
                # Cada PC confere o próprio Outlook; o Dropbox é compartilhado, então só o principal lê.
                try:
                    import confirmar_nfs
                    with desempenho.MEDIDOR.medir("conferente.confirmar_nfs", logger=logger):
                        registrou_nf = confirmar_nfs.rodar(namespace, cfg, usar_dropbox=e_principal(cfg))
                    if registrou_nf:
                        avisar_paineis(cfg, "nf")   # NF registrada na Tratamento: as telas releem já
                except Exception as e:
                    logger.warning(f"⚠️ Confirmação de NFs falhou ({e}) — tento de novo em 10 min.")
                proxima_confirmacao = time.monotonic() + CONFIRMAR_NFS_SEGUNDOS
                ultima_completa = time.monotonic()
            if namespace is not None and agora >= proximo_espelho:
                # E-mails de hóspedes sem resposta das caixas daqui -> aba Emails_<PC> (o Painel de todos vê)
                try:
                    from emails import espelho_emails
                    if espelho is None:
                        espelho = espelho_emails.Espelho(criar_backend(cfg), cfg)
                    antes = _publicado(espelho)
                    with desempenho.MEDIDOR.medir("conferente.espelho_emails", logger=logger):
                        espelho.volta(namespace)
                    if _publicado(espelho) != antes:
                        avisar_paineis(cfg, "emails")   # a aba de e-mails deste PC mudou: as telas releem já
                except Exception as e:
                    logger.warning(f"⚠️ Espelho de e-mails falhou ({e}) — tento de novo em 2 min.")
                    espelho = None
                try:   # fim de semana de João e Cristian contado pelo Painel (o Mail Analytics só grava na segunda)
                    from painel import contagem_painel
                    if espelho is not None:
                        contagem = contagem or contagem_painel.Contagem()
                        contagem.talvez(namespace, espelho._caixas_do_outlook(namespace, espelho._caixas()),
                                        contagem_painel.agente_deste_pc(), espelho.backend, espelho.central)
                except Exception as e:
                    logger.warning(f"⚠️ Contagem do fim de semana falhou ({e})")
                try:   # hora a hora dos e-mails: uma vez por dia, depois das 18h (usuário, 07/12/2026); só lê o Outlook
                    from painel import contagem_horaria, contagem_painel as _cp
                    if espelho is not None:
                        horaria = horaria or contagem_horaria.Horaria()
                        horaria.talvez(namespace, lambda: espelho._caixas_do_outlook(namespace, espelho._caixas()),
                                       _cp.agente_deste_pc(), espelho.backend, espelho.central)
                except Exception as e:
                    logger.warning(f"⚠️ Contagem por hora falhou ({e})")
                proximo_espelho = time.monotonic() + ESPELHO_EMAILS_SEGUNDOS

        desempenho.MEDIDOR.talvez_resumir(logger)   # a cada 10 min, as etapas mais pesadas, no conferente.log
        if uma_vez:
            return 0
        time.sleep(TICK_SEGUNDOS)


if __name__ == "__main__":
    sys.exit(main())
