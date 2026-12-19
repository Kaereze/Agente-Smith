"""Painel Notas Fiscais: servidor HTTP só em 127.0.0.1 + janela do Edge em modo aplicativo.

    python src\\app_servidor.py --sem-janela   servidor em segundo plano (tarefa SolicitacoesNF_Painel, no logon)
    python src\\app_servidor.py                abre a janela; liga o servidor antes se ele não estiver rodando

O servidor fica no ar enquanto o PC estiver ligado e mantém os dados atualizados, então a
janela abre já carregada. O último estado também vai pro disco (painel_cache.pkl) pra
sobreviver a um reinício. Todos os PCs leem e gravam a mesma Planilha Central.
"""
import datetime
import hmac
import json
import os
import pickle
import re
import secrets
import socket
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from types import SimpleNamespace
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sistema.console_utf8 import garantir_utf8

garantir_utf8()

from painel import app_dados as dados
from privacidade import acessos
from painel import atividade
from painel import leitura_incremental
import atualizador
import avisos_windows
from notas import canceladas
from notas import hospedes
from emails import ligacoes
from central import cota_google
from emails import envio_nf
from emails import espelho_emails
from rede import rede_local
from rede import rede_pcs
from painel import contagem_horaria, contagem_painel
from painel import email_relatorio
from painel import envio_automatico
from painel import notas_dropbox
from painel import relatorio_semana
from painel import saude
from central import fiscal_intelligence
from painel import painel_metricas as metricas
from painel import agentes_smith, registros
from painel import nfse_fornecedor, nfse_pendentes, nfse_ponte, nfse_solicitacoes
from painel import rotas_api
from painel.cache_disco import ler_cache_seguro   # noqa: F401  (usado por testes)
from painel.resposta_http import VOLATEIS_JUNTO, VOLATEIS_TELA, assinatura_do_texto, assinatura_tela, comprimir_se_vale   # noqa: F401
from painel import desempenho
from sistema.arquivos import salvar_json
from central import planilha_agentes
from central.hoteis import CadastroHoteis
from painel.app_envio import Envio
from painel.estado_sistema import DROPBOX_OLHAR_SEGUNDOS, REINICIO_PENDENTE_MIN, SistemaMixin   # noqa: F401
from painel.estado_envio import EnvioMixin
from painel.estado_rede import RedeMixin, VERIFICAR_ATUALIZACAO_MINUTOS, TELAS, SEM_REDE_SEGUNDOS, JANELA_ABERTA_SEGUNDOS, ATIVIDADE_CACHE_SEGUNDOS   # noqa: F401
from painel.estado_correio import CorreioMixin, ENVIADOS_RAPIDO_SEGUNDOS, NOTAS_EMAILS_SEGUNDOS, _kw_ligacao   # noqa: F401  (nomes usados por testes e rotas)
from sistema import armazem
from config import PASTA_ESTADO, PASTA_LOGS, PASTA_PROJETO, caminho_chave_google, carregar_config, e_principal, sem_outlook
from sistema import limpeza
from sistema.log_util import configurar_logging
from central.sheets import (STATUS_ROTULO_A1, escrever_linhas_status, nome_do_hotel_pela_aba)
from central.tratamento import normalizar
import ajustes

logger = configurar_logging("app")
RELER_SE_FALTA_S = 120   # relatório da Gerência faltando um agente: relê o Mail Analytics no máximo a cada 2 min (07/12/2026)

PORTA = 8765
PASTA_UI = PASTA_PROJETO / "app_ui"
CAMINHO_PREFS = armazem.caminho("app.json")


PASTA_TELA = PASTA_UI / "v2"   # a tela em React, montada por `cd app_react; npm run build` (27/11/2026)


def _marca_pagina():
    """Marca da versão da tela (data do arquivo mais novo da tela montada): mudou = a janela aberta recarrega sozinha
    (13/10/2026: a tela foi atualizada sem reiniciar o Painel e a janela continuava com a página antiga)."""
    try:
        arquivos = [PASTA_TELA / "index.html", *(PASTA_TELA / "assets").glob("*")]
        return str(int(max(p.stat().st_mtime for p in arquivos if p.is_file())))
    except (OSError, ValueError):
        return ""


class ServidorPainel(ThreadingHTTPServer):
    """Fila de conexões maior (21/10/2026): com a fila padrão (5), o servidor ocupado (logo depois de reiniciar) fazia o
    Windows recusar parte dos arquivos da tela, a página abria pela metade e ficava a "tela verde" sem função."""
    request_queue_size = 128


def _pagina_inteira(tentativas=6):
    """index.html da tela lido inteiro: durante uma atualização o arquivo pode estar sendo regravado (lido pela metade = página quebrada).
    Sem a tela montada (pasta v2 apagada por engano): "" e o servidor responde 503 com o que fazer."""
    html = ""
    for _ in range(tentativas):
        try:
            html = (PASTA_TELA / "index.html").read_text(encoding="utf-8", errors="replace")
        except OSError:
            return ""
        if html.rstrip().endswith("</html>"):
            return html
        time.sleep(0.25)
    return html
CORPO_MAXIMO_BYTES = 64 * 1024 * 1024   # 64 MB: cabe o maior anexo (em base64) e nada além disso
CAMINHO_CACHE = armazem.caminho("painel_cache.pkl")
CAMINHO_CANCELADAS = armazem.caminho("canceladas.json")
CANCELADAS_MINUTOS = ajustes.valor("google.canceladas_minutos")
CAMINHO_VERSAO = armazem.caminho("versao_rodando.txt")
SALVAR_CACHE_SEGUNDOS = ajustes.valor("limpeza.salvar_cache_segundos")
VERSAO_CACHE = 1
ETAPAS_DA_VOLTA = ("painel.atualizar", "painel.canceladas", "painel.salvar_cache")
ACORDAR_MIN_SEGUNDOS = ajustes.valor("google.reler_no_minimo_segundos")   # novidade do robô relê na hora, mas no máximo 1 vez a cada 12 s (cota do Google: 7/min)
# Leitura leve (08/10/2026): a cada 15 s o Painel baixava ~11 MB (abas dos hotéis + Tratamento inteira). Agora:
HOTEIS_SEGUNDOS = ajustes.valor("google.reler_hoteis_segundos")   # abas dos hotéis: só mudam com a cópia de 30 em 30 min -> relidas a cada 2 min
TRATAMENTO_COMPLETO_SEGUNDOS = ajustes.valor("google.reler_tratamento_inteiro_segundos")   # Tratamento: a cada 15 s só as linhas novas; inteira a cada 10 min (garantia)
JANELA_PAINEL_DIAS = ajustes.valor("limpeza.painel_janela_dias")
MARGEM_CACHE_DIAS = 15   # o cache em disco guarda a janela da tela + esta margem (o histórico inteiro volta na 1ª leitura da Central)
RESOLVIDA_HORAS = ajustes.valor("limpeza.resolvida_horas")   # solicitação resolvida fica 24 h na lista e some (o Outlook/planilha guardam)
ESTATICOS = {   # lista fechada: nada fora daqui é servido do disco
    "/icone.png": ("icone.png", "image/png"),
    "/favicon.ico": ("icone.ico", "image/x-icon"),
}
TIPOS_V2 = {".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8", ".woff2": "font/woff2",
            ".png": "image/png", ".svg": "image/svg+xml"}
PAGINAS_DA_TELA = ("/", "/index.html", "/v2", "/v2/", "/v2/index.html")   # /v2/ fica por compatibilidade (atalhos antigos)


def arquivo_da_tela_nova(caminho):
    """Arquivo montado da tela em React (app_ui/v2/assets), só se o nome for simples e o arquivo existir lá dentro.
    Os nomes mudam a cada montagem (ex.: index-ab12.js), por isso a lista é lida na hora, e não guardada como ESTATICOS."""
    achou = re.fullmatch(r"/v2/assets/([A-Za-z0-9_.-]{1,120})", caminho or "")
    if not achou or ".." in achou.group(1):
        return None
    arquivo = PASTA_TELA / "assets" / achou.group(1)
    return arquivo if arquivo.suffix in TIPOS_V2 and arquivo.is_file() else None


EDGE = [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"]


def ler_prefs():
    """Preferências DESTE PC (estado/app.json): operador e tema da tela."""
    try:
        return json.load(open(CAMINHO_PREFS, encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return {}


def salvar_pref(chave, valor):
    salvar_json(CAMINHO_PREFS, {**ler_prefs(), chave: valor})   # junta: trocar o tema não apaga o operador


TEMAS_OK = ("", "light", "dark")


_NOME_FIXO = ["", -1e9]   # [nome, quando foi lido]


def nome_fixo_do_pc():
    """Nome do operador que a configuração fixa para ESTE PC (config.json > nomes_dos_pcs), ou "". Vale mais que a detecção pelas
    contas e que a escolha na tela (10/11/2026: o PC da Clara tem caixas de hotéis do Bernardo e era detectado como Bernardo)."""
    agora = time.monotonic()
    if agora - _NOME_FIXO[1] < 30:   # o nome é pedido a cada requisição: relê o arquivo só de 30 em 30 s
        return _NOME_FIXO[0]
    try:
        nomes = carregar_config(exigir_chave=False).get("nomes_dos_pcs") or {}
        nome = str({k.upper(): v for k, v in nomes.items()}.get(socket.gethostname().upper(), "") or "")
    except Exception:
        nome = ""
    _NOME_FIXO[:] = [nome, agora]
    return nome


def nome_do_agente():
    if fixo := nome_fixo_do_pc():
        return fixo
    try:
        nome = json.load(open(CAMINHO_PREFS, encoding="utf-8")).get("agente")
        if nome:
            return nome
    except (FileNotFoundError, ValueError):
        pass
    try:
        import identidade
        if identidade.ler().get("agente"):
            return identidade.ler()["agente"]
    except Exception:
        pass
    return os.environ.get("USERNAME", "?")


class Estado(CorreioMixin, RedeMixin, EnvioMixin, SistemaMixin):
    """Cache em memória da Central. Uma leitura (batch) por atualização, pra caber na cota da API."""

    def _caminho_versao(self):
        return CAMINHO_VERSAO

    def _agente(self):   # o correio pergunta aqui, sem importar este módulo (que roda como __main__)
        return nome_do_agente()

    def __init__(self, backend, cfg, relogio=time.monotonic, servico_envio=None):
        self.backend, self.cfg, self.relogio = backend, cfg, relogio
        self.envio_nf = servico_envio or envio_nf.ServicoEnvio(backend, cfg, socket.gethostname(), self.registrar_nf_enviada)
        self.envio_nf.segundo_plano = lambda trabalho: threading.Thread(target=trabalho, daemon=True, name="envio_nf").start()   # noqa: E731
        self.envio_nf.entry_confere = lambda i, e, c: bool(getattr(self, "indice", None) and self.indice.confere(i, e, c))   # noqa: E731
        if sem_outlook(cfg):
            self.envio_nf.ler_contas = lambda: []   # PC só com o Painel: nenhuma caixa aqui, o PC dono de cada caixa é quem envia
        self.envio_nf.avisar_dono = self._avisar_dono_envio   # envio direto pela rede (21/10/2026)
        self.central = cfg["planilha_central_id"]
        self.lock = threading.Lock()
        self._fila_status, self._lendo_fila_status = None, threading.Lock()   # leitura curta da fila de envios (estado_envio._fila_para_status)
        self.leitura_hoteis = dados.LeituraDeHoteis()   # a aba que não mudou não é reinterpretada (fluidez, 09/11/2026)
        self.abas_hotel, self.abas_lidas_em = {}, -1e9
        self.solicitacoes, self.estados, self.status = [], {}, {}
        self.atualizado_em, self.erro = None, ""
        self.cadastro = CadastroHoteis([])
        painel = cfg.get("painel", {})
        self._desde_cfg = datetime.date.fromisoformat(painel.get("desde", "2026-09-01"))
        self.fi_id, self.fi_minutos = painel.get("fiscal_intelligence_id", ""), int(painel.get("fi_minutos", 5))
        self.ignorar = list(painel.get("ignorar_hoteis", []))
        self.fi, self.fi_lido, self.fi_erro = None, -1e9, ""
        self.canceladas, self.canceladas_lidas, self.lendo_canceladas = [], -1e9, False
        self._nf_dropbox = notas_dropbox.Contagem((cfg.get("dropbox_notas") or {}).get("pastas", []))   # NF por agente e dia, contadas nas pastas
        self.cache_salvo = -1e9
        # rede de PCs: Outlook, versão, pedidos novos, comandos e atualização automática
        self.versao = envio_nf.versao_do_codigo() or atualizador.versao()   # lê o .git: nem todo PC tem git no PATH
        self.outlook, self.chaves_vistas, self.versao_registrada = None, None, False
        self.atualizacao = {"verificado_em": "", "motivo": "", "atras": 0}
        self.proxima_verificacao = time.monotonic() + 120
        self.comandos_em_execucao = set()
        self.atividade_cache = ([], -1e9)
        self.envio_nf.extras = self._extras_pc
        self.envio_nf.caixas_de_hotel = self._caixas_de_hotel   # e-mail do robô pela fila (envio_pc_dono)
        self.abas_emails, self.emails = [], []
        self.avisos = avisos_windows.Avisos()
        self.notas_emails, self.notas_emails_em = {}, -1e9   # {id do e-mail: [NF do Dropbox]} — calculado em segundo plano
        self.acordar = threading.Event()   # o robô gravou novidade na Central: o laço relê sem esperar os 15 s
        self.versao_tela = 0               # muda quando a tela tem o que buscar (a tela pergunta a cada 3 s)
        self.marca_dropbox, self.dropbox_olhado = None, -1e9
        self.trat_linhas, self.trat_lido_em, self.hoteis_lidos_em = None, -1e9, -1e9
        self.leitura_incremental = leitura_incremental.LeituraIncremental(
            relogio, ajustes.valor("google.ler_tudo_segundos"), ajustes.valor("google.reler_comandos_segundos"), rede_pcs.ABA_COMANDOS)
        self.eventos_linhas, self.eventos_pendentes = [], []   # lido/não lido: gravados juntos, 1 escrita por volta
        self.ligacoes_linhas, self.ligacoes = None, {}     # pedido por ligação (22/10/2026): aba Ligacoes e as marcadas
        self.eventos_correio, self.enviados_correio, self.convs = {}, [], []
        self.abas_textos, self.textos_cache = [], {}           # {pc: (versão, {id: (texto, citado)})}
        self.rede_ligada, self.segredo = False, b""
        self.urgencias_avisadas = None
        self.planilha_olhada_em = -1e9

    @property
    def desde(self):
        """Primeiro dia que o Painel mostra: o do config, mas no máximo 120 dias pra trás (a faxina guarda 150)."""
        return max(self._desde_cfg, datetime.date.today() - datetime.timedelta(days=JANELA_PAINEL_DIAS))

    def _planilha_de_divisao(self):
        """A planilha "divisão de hotéis" é a única fonte do agente de cada hotel (05/12/2026): o PC principal olha a cada
        poucos minutos e, quando ela muda, leva para o Cadastro_Hoteis (troca o agente e cadastra hotel novo)."""
        if (not e_principal(self.cfg) or self.central == "DEMO" or getattr(self, "demo", False) or getattr(self, "so_ver", False)
                or "PYTEST_CURRENT_TEST" in os.environ):
            return
        if self.relogio() - self.planilha_olhada_em < ajustes.valor("google.planilha_hoteis_segundos"):
            return
        self.planilha_olhada_em = self.relogio()
        aba = self.cfg["aba_cadastro_hoteis"]
        try:
            ler_cadastro = lambda: self.backend.ler_abas(self.central, [aba])[0].get(aba, [])   # noqa: E731  (só lê se a planilha mudou)
            if planilha_agentes.sincronizar(self.backend, self.central, self.cfg, ler_cadastro, aba, so_se_mudou=True):
                self.abas_lidas_em = -1e9   # relê o cadastro já nesta volta
        except Exception as e:   # a planilha nunca derruba a leitura do Painel
            logger.warning(f"⚠️ planilha de divisão de hotéis: {e}")

    def _abas(self):
        # PC sem a aba CaixaPedidos_ (ainda não atualizou): procura abas novas a cada 2 min em vez de 10
        faltam = len(getattr(self, "abas_pedidos", [])) < len(getattr(self, "abas_emails", [])) or not getattr(self, "abas_pedidos", [])
        if self.relogio() - self.abas_lidas_em > (120 if faltam else 600):
            marcador = normalizar(self.cfg.get("marcador_aba_respostas", "(respostas)"))
            ignoradas = {normalizar(a) for a in self.cfg.get("abas_ignoradas", [])}
            todas = self.backend.listar_abas(self.central)
            aba_cad = self.cfg["aba_cadastro_hoteis"]
            cad, _ = self.backend.ler_abas(self.central, [aba_cad])
            self.cadastro =CadastroHoteis(cad.get(aba_cad, []), self.cfg.get("apelidos_hoteis", {}),
                                           self.cfg.get("cadastro_colunas"))
            self.abas_hotel = {a: self.cadastro.canonico(nome_do_hotel_pela_aba(a)) or nome_do_hotel_pela_aba(a)
                               for a in todas if marcador in normalizar(a) and normalizar(a) not in ignoradas}
            self.abas_emails = [a for a in todas if a.startswith(espelho_emails.PREFIXO_ABA)]
            self.abas_textos = [a for a in todas if a.startswith(espelho_emails.PREFIXO_TEXTOS)]
            self.abas_pedidos = [a for a in todas if a.startswith(espelho_emails.PREFIXO_PEDIDOS)]
            for aba, cab in ((dados.ABA_TRATAMENTO, dados.CABECALHO_TRATAMENTO), (envio_nf.ABA_FILA, envio_nf.CAB_FILA),
                             (espelho_emails.ABA_EVENTOS, espelho_emails.CAB_EVENTOS),
                             (envio_nf.ABA_ANEXOS, envio_nf.CAB_ANEXOS), (envio_nf.ABA_PCS, envio_nf.CAB_PCS),
                             (atividade.ABA, atividade.CABECALHO), (rede_pcs.ABA_COMANDOS, rede_pcs.CAB_COMANDOS),
                             (ligacoes.ABA, ligacoes.CABECALHO)):
                if aba not in todas:
                    self.backend.criar_aba_log(self.central, aba, cab)
            if hasattr(self.backend, "garantir_colunas"):
                try:
                    self.backend.garantir_colunas(self.central, envio_nf.ABA_PCS, envio_nf.CAB_PCS)
                except Exception as e:
                    logger.warning(f"⚠️ Não consegui aumentar as colunas de {envio_nf.ABA_PCS} ({e})")
            self.abas_lidas_em = self.relogio()
        return self.abas_hotel

    def atualizar(self, completo=False):
        """1 leitura (lote) por volta. As abas dos hotéis entram a cada 2 min; a Tratamento vem só do fim (linhas
        novas): o que se baixa a cada 15 s caiu de ~11 MB pra poucos KB."""
        try:
            self._planilha_de_divisao()
            abas = self._abas()
            agora = self.relogio()
            status_aba = self.cfg["aba_status"]
            ler_hoteis = completo or not self.solicitacoes or agora - self.hoteis_lidos_em >= HOTEIS_SEGUNDOS
            trat_inteira = completo or self.trat_linhas is None or agora - self.trat_lido_em >= TRATAMENTO_COMPLETO_SEGUNDOS
            self._gravar_eventos_pendentes()
            nomes = [dados.ABA_TRATAMENTO, status_aba, envio_nf.ABA_FILA, envio_nf.ABA_PCS, rede_pcs.ABA_COMANDOS,
                     espelho_emails.ABA_EVENTOS] + self.abas_emails + list(getattr(self, "abas_pedidos", [])) + \
                (list(abas) if ler_hoteis else []) + \
                ([ligacoes.ABA] if ler_hoteis or self.ligacoes_linhas is None else [])   # muda pouco: junto com os hotéis
            # do fim conhecido em diante (a última linha de novo: confere que nada mudou por baixo, ex. faxina)
            faixas = {} if trat_inteira else {dados.ABA_TRATAMENTO: f"A{len(self.trat_linhas)}:H"}
            with desempenho.MEDIDOR.medir("painel.atualizar.ler_central", 15.0, logger):   # separa a espera do Google do cálculo (29/10/2026)
                # com o servidor central só lê o que mudou (01/12/2026); no Google puro é a leitura inteira de sempre
                lidas, erros = self.leitura_incremental.ler(self.backend, self.central, nomes, faixas, forcar=completo,
                                                            sempre_ler=(dados.ABA_TRATAMENTO,) if trat_inteira else ())
            if not lidas:
                raise RuntimeError(next(iter(erros.values()), "leitura vazia"))
            sumidas = [a for a in erros if a in self.abas_emails or a == espelho_emails.ABA_EVENTOS
                       or a in getattr(self, "abas_pedidos", [])]
            if sumidas:   # aba de passagem apagada/renomeada: some da lista e a lista é refeita na próxima volta
                self.abas_emails = [a for a in self.abas_emails if a not in sumidas]
                self.abas_pedidos = [a for a in getattr(self, "abas_pedidos", []) if a not in sumidas]
                self.abas_lidas_em = -1e9
            lidas_trat = lidas.get(dados.ABA_TRATAMENTO)
            if lidas_trat is None and not trat_inteira:
                # "exceeds grid limits": a aba ficou menor que o fim que eu conhecia (faxina) — relê inteira
                toda = self.backend.ler_abas(self.central, [dados.ABA_TRATAMENTO])[0]
                lidas_trat, trat_inteira = toda.get(dados.ABA_TRATAMENTO), dados.ABA_TRATAMENTO in toda
            trat, novas = self._juntar_tratamento(lidas_trat, trat_inteira)
            if ler_hoteis:
                solicitacoes = []
                with desempenho.MEDIDOR.medir("painel.atualizar.interpretar_hoteis", 10.0, logger):
                    for aba, hotel in abas.items():
                        solicitacoes += self.leitura_hoteis.ler(aba, hotel, lidas.get(aba, []), self.cfg)   # só reinterpreta a aba que mudou
                    self.leitura_hoteis.esquecer_menos(abas)
                self.hoteis_lidos_em = agora
            else:
                solicitacoes = self.solicitacoes
            status = {str(l[0]).strip(): (str(l[1]) if len(l) > 1 else "") for l in lidas.get(status_aba, []) if l}
            emails = [e for aba in self.abas_emails for e in espelho_emails.ler_aba(lidas.get(aba, []))]
            pedidos_caixa = {aba[len(espelho_emails.PREFIXO_PEDIDOS):]: espelho_emails.ler_pedidos(lidas.get(aba, []))
                             for aba in getattr(self, "abas_pedidos", []) if aba in lidas}
            if espelho_emails.ABA_EVENTOS in lidas:
                self.eventos_linhas = lidas[espelho_emails.ABA_EVENTOS]
            if ligacoes.ABA in lidas:
                with self.lock:
                    self.ligacoes_linhas = lidas[ligacoes.ABA]
                    self.ligacoes = ligacoes.dobrar(self.ligacoes_linhas)
            with self.lock:
                self.solicitacoes = solicitacoes
                self._aplicar_tratamento(trat, novas)
                self.emails = emails
                self.pedidos_caixa = pedidos_caixa
                self.status = status
                self.atualizado_em, self.erro = dados.agora(), ""
            with desempenho.MEDIDOR.medir("painel.atualizar.montar_correio", 10.0, logger):
                self._montar_correio()
            try:
                self._lido_no_outlook()
            except Exception:
                logger.debug("lido no Outlook", exc_info=True)
            try:   # deixa a lista da tela pronta: quem abre o Painel não espera o cálculo (usuário, 11/10/2026)
                self.fila_da_tela(60)
            except Exception:
                logger.debug("lista pronta da tela", exc_info=True)
        except Exception as e:
            logger.warning(f"⚠️ Não consegui ler a planilha ({e})")
            self.erro = str(e)[:200]
            return
        try:
            self.envio_nf.tick(lidas, nome_do_agente())
        except Exception:
            logger.exception("fila de envio de NF")
        try:
            self._rede(lidas, solicitacoes)
        except Exception:
            logger.exception("rede de PCs")
        try:
            self._ligacoes_de_envios_falhos()
        except Exception:
            logger.exception("ligações de envios que falharam")
        try:
            self._avisar_urgencias()
        except Exception:
            logger.exception("aviso de urgência")

    def _juntar_tratamento(self, lidas, inteira):
        """-> (linhas da Tratamento com cabeçalho, só as novas | None = redobrar tudo).
        Leitura que falhou NUNCA vira aba vazia: sem a Tratamento, toda NF emitida pareceria pendente."""
        if lidas is None:
            if self.trat_linhas is None:
                raise RuntimeError("não consegui ler a aba Tratamento")
            return self.trat_linhas, []   # falhou nesta volta: fica o que já tinha
        if inteira:
            self.trat_lido_em = self.relogio()
            return (lidas or [dados.CABECALHO_TRATAMENTO]), None
        ultima = [str(v) for v in self.trat_linhas[-1]] if self.trat_linhas else []
        if lidas and [str(v) for v in lidas[0]] == ultima:
            return (self.trat_linhas + lidas[1:], lidas[1:]) if len(lidas) > 1 else (self.trat_linhas, [])
        # a última linha que eu conhecia mudou de lugar (faxina apagou linhas): relê inteira agora
        logger.info("🧹 A aba Tratamento mudou (faxina) — relendo inteira.")
        toda, erros = self.backend.ler_abas(self.central, [dados.ABA_TRATAMENTO])
        if dados.ABA_TRATAMENTO not in toda:
            raise RuntimeError(f"não consegui reler a aba Tratamento ({erros})")
        self.trat_lido_em = self.relogio()
        return (toda[dados.ABA_TRATAMENTO] or [dados.CABECALHO_TRATAMENTO]), None

    def _aplicar_tratamento(self, trat, novas):
        self.versao_dados = getattr(self, "versao_dados", 0) + 1   # a lista pronta da tela (fila_da_tela) vale até aqui
        """Chamado com self.lock. novas=None: redobra tudo; [] nada mudou; [...] só dobra as novas."""
        if novas is None or not self.estados:
            self.estados = dados.dobrar_eventos(trat)
        elif novas:
            dados.dobrar_eventos([dados.CABECALHO_TRATAMENTO] + novas, self.estados)
        self.trat_linhas = trat

    def _planilhas_sem_cadastro(self):
        if not e_principal(self.cfg):
            return []
        try:
            return json.load(open(armazem.caminho("planilhas_sem_cadastro.json"), encoding="utf-8"))
        except (OSError, ValueError):
            return []

    def _por_hora(self, rel):
        """Pedidos do formulário e NF das pastas por hora do dia do relatório (só o relatório do dia). {} sem dado nenhum."""
        if rel.get("tipo") != "dia":
            return {}
        saida = {}
        with self.lock:
            carimbos = [s.get("carimbo", "") for s in self.solicitacoes if rel["ini"] <= (s.get("data") or "") <= rel["ate"]]
        pedidos = [0] * 24
        for carimbo in carimbos:
            hora = relatorio_semana.hora_do_carimbo(carimbo)
            if hora is not None:
                pedidos[hora] += 1
        if any(pedidos):
            saida["pedidos"] = pedidos
        try:
            nf = notas_dropbox.por_hora(self._nf_dropbox.horas, rel["ini"], rel["ate"])
        except Exception as e:   # sem a hora das notas o gráfico sai só com os pedidos
            logger.debug(f"NF por hora: {e}")
            nf = None
        if nf and any(nf):
            saida["nf"] = nf
        try:   # e-mails recebidos e enviados por hora: dos PCs dos agentes que trabalharam em cada dia (fim de semana: os três de sempre)
            por = {a for a, v in (rel.get("por_agente") or {}).items() if v.get("dias")}
            dia, fim, agentes_por_dia = datetime.date.fromisoformat(rel["ini"]), datetime.date.fromisoformat(rel["ate"]), {}
            while dia <= fim:
                agentes_por_dia[dia.isoformat()] = sorted(por & set(relatorio_semana.AGENTES_FIM_DE_SEMANA)) if dia.weekday() >= 5 else sorted(por)
                dia += datetime.timedelta(days=1)
            horas, faltam = contagem_horaria.serie_do_periodo(self._horaria_dos_pcs(), rel["ini"], rel["ate"], agentes_por_dia)
            for chave in ("recebidos", "enviados"):
                if horas.get(chave) and any(horas[chave]):
                    saida[chave] = horas[chave]
            rel["por_hora_sem"] = faltam if horas else []
        except Exception as e:   # sem eles o gráfico sai só com pedidos e NF
            logger.debug(f"e-mails por hora: {e}")
        return saida

    def relatorio_semana(self, deslocamento=0, tipo="semana", contra="anterior", _relido=False):
        """Relatório do dia ou da semana: Mail Analytics (só leitura) + pedidos de formulário do Painel + ligação
        marcada no Painel (09/12/2026: soma em cima da ligação demarcada no e-mail, que o Mail Analytics já conta)."""
        planilha_ma = self.cfg.get("mail_analytics_planilha", relatorio_semana.PLANILHA_MAIL_ANALYTICS)
        dados_ma = relatorio_semana.ler_sem_esperar(self.backend, planilha_ma)   # o clique não espera o Google (07/12/2026)
        lido_ha = time.monotonic() - relatorio_semana._CACHE["em"]
        with self.lock:
            pedidos = [(s["data"], self.cadastro.dados(s["hotel"]).get("agente", "")) for s in self.solicitacoes if s.get("data")]
        rel = relatorio_semana.montar(dados_ma, datetime.date.today(), deslocamento, pedidos, tipo if tipo in ("dia", "mes") else "semana",
                                      self._contagem_fim_de_semana(), "semana" if contra == "semana" else "anterior",
                                      marcadas=self.ligacoes)
        try:
            pastas = self._nf_dropbox.dados()
            rel["nf_dropbox"] = notas_dropbox.resumo(pastas, rel)
            if notas_dropbox.aplicar(rel, pastas):   # o texto para copiar sai com os mesmos números
                rel["texto"] = relatorio_semana.resumo_texto(datetime.date.fromisoformat(rel["ini"]), datetime.date.fromisoformat(rel["ate"]), rel["por_agente"],
                                                             rel["total"], rel["total_anterior"], rel["hoteis"],
                                                             "fim_de_semana" if rel.get("bloco") else "dia_semana" if rel["tipo"] == "dia" and rel["contra"] == "semana" else rel["tipo"])
        except Exception as e:   # o Dropbox fora do ar não derruba o relatório
            logger.debug(f"notas do Dropbox no relatório: {e}")
            rel["nf_dropbox"] = {"disponivel": False}
        rel["por_hora"] = self._por_hora(rel)   # o hora a hora do e-mail (pedidos e NF por hora)
        try:   # o e-mail gráfico, claro e escuro: exatamente o que sai; a tela mostra antes de enviar
            rel["html"] = {tema: email_relatorio.montar(rel, tema) for tema in ("claro", "escuro")}
            rel["sem_dados"] = email_relatorio.sem_dados(rel)
        except Exception:
            logger.exception("e-mail gráfico da Gerência: vai o texto simples")
            texto_html = relatorio_semana.html_do_relatorio(rel.get("texto", ""))
            rel["html"], rel["sem_dados"] = {"claro": texto_html, "escuro": texto_html}, []
        rel["faltam"] = relatorio_semana.agentes_faltando(rel)   # com alguém aqui, não vai aos gerentes
        if rel["faltam"] and not _relido and lido_ha > RELER_SE_FALTA_S:
            # 07/12/2026: o Cristian grava às 08:01 (uma hora depois dos outros); com a leitura guardada por 30 min, a tela do João
            # seguia "sem dados" dele. Faltando alguém, relê a planilha POR TRÁS (no máximo a cada RELER_SE_FALTA_S) e a tela
            # pede de novo em seguida ("atualizando"): o clique não espera o Google.
            if relatorio_semana.reler_por_tras(self.backend, planilha_ma):
                rel["atualizando"] = True
        rel["lido_ha_min"] = int(lido_ha // 60)
        rel["remetente"] = str((self.cfg.get("gerencia") or {}).get("conta_remetente", "") or "")
        rel["destinatarios_sugeridos"] = [str(e) for e in (self.cfg.get("gerencia") or {}).get("destinatarios", []) if "@" in str(e)]
        self._ultimo_relatorio = rel
        return rel

    def _contagem_fim_de_semana(self):
        """Abas ContagemPainel_<PC> da Central (o fim de semana de João e Cristian contado pelo Painel), 10 min."""
        guardada = getattr(self, "_contagem_fds", None)
        if guardada and time.monotonic() - guardada[0] < 600:
            return guardada[1]
        try:
            abas = [a for a in self.backend.listar_abas(self.central) if a.startswith(contagem_painel.PREFIXO_ABA)]
            lidas = self.backend.ler_abas(self.central, abas)[0] if abas else {}
            dados_fds = contagem_painel.ler_abas(lidas.values())
        except Exception as e:
            logger.debug(f"contagem do fim de semana: {e}")
            dados_fds = guardada[1] if guardada else {}
        self._contagem_fds = (time.monotonic(), dados_fds)
        return dados_fds

    def _horaria_dos_pcs(self):
        """Abas HoraAHora_<PC> da Central (os e-mails por hora, contados no fim do expediente de cada PC), 10 min."""
        guardada = getattr(self, "_horaria", None)
        if guardada and time.monotonic() - guardada[0] < 600:
            return guardada[1]
        try:
            abas = [a for a in self.backend.listar_abas(self.central) if a.startswith(contagem_horaria.PREFIXO_ABA)]
            lidas = self.backend.ler_abas(self.central, abas)[0] if abas else {}
            dados_h = contagem_horaria.ler_abas(lidas.values())
        except Exception as e:
            logger.debug(f"hora a hora dos e-mails: {e}")
            dados_h = guardada[1] if guardada else {}
        self._horaria = (time.monotonic(), dados_h)
        return dados_h

    def cadastro_faltando(self):
        with self.lock:
            emails = [self.cadastro.dados(h).get("email", "") for h in self.cadastro.nomes()]
        faltam_planilhas = sorted({x for p in self.pcs() for x in p.get("saude", {}).get("cad", [])})
        return saude.cadastro_faltando(self.pcs(), emails, faltam_planilhas)

    def adicionar_cadastro(self, corpo, quem):
        """Cadastrar com um clique (usuário, 11/10/2026): acrescenta 1 linha [hotel, e-mail, agente] na aba
        Cadastro_Hoteis da Central. Não mexe em nenhuma planilha de hotel."""
        hotel = str(corpo.get("hotel", "")).strip().upper()
        email = str(corpo.get("email", "")).strip().lower()
        agente = str(corpo.get("agente", "")).strip()
        if not hotel or not agente or (email and "@" not in email):
            raise ValueError("preencha o hotel e o agente (e o e-mail da caixa, se tiver)")
        with self.lock:
            if self.cadastro.canonico(hotel):
                raise ValueError(f"{hotel} já está no cadastro")
        self.backend.anexar_linhas(self.central, self.cfg["aba_cadastro_hoteis"], [[hotel, email, agente]])
        logger.info(f"🏨 Cadastro_Hoteis: {hotel} ({email or 'sem caixa'}) → {agente} — por {quem}")
        self.abas_lidas_em = -1e9   # relê o cadastro na próxima volta
        return {"ok": True}

    LIDO_APLICADO = armazem.caminho("lido_aplicado.json")
    LIDO_OUTLOOK_DESDE = "2026-10-11T11:55:36"   # clique de antes desta regra não vai pro Outlook (era só o lido da equipe)

    def reler_tratamento(self):
        """Depois de gravar: só o fim da aba (o que acabou de entrar)."""
        inteira = self.trat_linhas is None
        faixas = {} if inteira else {dados.ABA_TRATAMENTO: f"A{len(self.trat_linhas)}:H"}
        lidas, _ = self.backend.ler_abas(self.central, [dados.ABA_TRATAMENTO], faixas=faixas)
        trat, novas = self._juntar_tratamento(lidas.get(dados.ABA_TRATAMENTO), inteira)
        with self.lock:
            self._aplicar_tratamento(trat, novas)

    def registrar(self, agente, pc, chave_sol, acao, valor=""):
        sol = next((s for s in self.solicitacoes if s["chave"] == chave_sol), None)
        if sol is None:
            raise KeyError("solicitação não encontrada (a planilha pode ter mudado; atualize)")
        if acao == dados.ASSUMIR:
            self.reler_tratamento()
            dono = dados.quem_ganhou(self.estados, chave_sol)
            if dono and dono != agente:
                return {"ok": False, "motivo": f"Já está em tratamento por {dono}."}
        linha = dados.evento(dados.agora(), agente, pc, sol["aba"], sol["carimbo"], sol["email"], acao, valor)
        self.backend.anexar_linhas(self.central, dados.ABA_TRATAMENTO, [linha])
        self.reler_tratamento()
        if acao == dados.ASSUMIR:
            dono = dados.quem_ganhou(self.estados, chave_sol)
            if dono != agente:
                return {"ok": False, "motivo": f"{dono} assumiu um instante antes de você."}
        return {"ok": True}

    def fila(self, dias=None, desde=None):
        if dias:
            desde = (datetime.date.today() - datetime.timedelta(days=dias)).isoformat()
        try:
            controle = json.load(open(armazem.caminho("controle_nf.json"), encoding="utf-8"))
        except (FileNotFoundError, ValueError):
            controle = {}
        with self.lock:
            fila = dados.montar_fila(self.solicitacoes, self.estados, dados.nfs_do_controle(controle), desde)
        return hospedes.marcar(fila)   # hóspede único, pedido repetido e prazo (Etapa 2)

    def fila_da_tela(self, dias=None):
        """Pedidos pra tela. Notas fiscais = espelho da Caixa de Entrada (usuário, 11/10/2026): cada pedido cuja
        solicitação do robô está na Caixa de Entrada de algum PC vem com "na_caixa" (e entra mesmo se for antigo ou
        resolvido). Os outros continuam indo pra Visão geral e Gerência (resolvida some depois de 24 h)."""
        chave = (dias, getattr(self, "versao_dados", 0), id(getattr(self, "pedidos_caixa", None)),
                 datetime.datetime.now().strftime("%Y%m%d%H"))   # a hora entra: "resolvida há 24 h" muda com o relógio
        pronta = getattr(self, "_fila_pronta", None)
        if pronta and pronta[0] == chave:
            return pronta[1]
        limite = (datetime.datetime.now() - datetime.timedelta(hours=RESOLVIDA_HORAS)).isoformat(timespec="seconds")
        with self.lock:
            sols, caixas = list(self.solicitacoes), dict(getattr(self, "pedidos_caixa", {}) or {})
        na_caixa, sem_pedido = dados.ligar_caixa(sols, caixas)
        saida, vistos = [], set()
        for s in self.fila(dias):
            vistos.add(s["chave"])
            if s["chave"] in na_caixa:
                saida.append({**s, "na_caixa": na_caixa[s["chave"]]})
            elif not (s["situacao"] == dados.CONCLUIDA and not s["envio_pendente"] and dados.resolvida_em(s) < limite):
                saida.append(s)
        faltam = {k for k in na_caixa if k not in vistos}   # pedido antigo ainda na Caixa de Entrada
        if faltam:
            with self.lock:
                extra = dados.montar_fila([s for s in sols if s["chave"] in faltam], self.estados)
            saida += [{**s, "na_caixa": na_caixa[s["chave"]]} for s in hospedes.marcar(extra)]
        saida += sem_pedido
        self._fila_pronta = (chave, saida)
        return saida

    def resumo_caixa(self):
        """Que PCs já espelham as solicitações da Caixa de Entrada (versão nova) e quando atualizaram."""
        with self.lock:
            caixas = dict(getattr(self, "pedidos_caixa", {}) or {})
        saida = {}
        for p in self.pcs():
            linhas = caixas.get(p["pc"])
            saida[p["pc"]] = {"agente": p["agente"], "online": p["online"], "espelho": linhas is not None,
                              "emails": len(linhas or []), "atualizado": max((l["atualizado"] for l in linhas or []), default="")}
        return saida

    def preparar_para_a_tela(self):
        """Monta já, no ciclo de fundo, a lista de pedidos que a tela pede ao saber da novidade. Antes quem pagava a montagem
        (~0,4 s com tudo livre, vários segundos com o servidor ocupado) era a primeira consulta da tela depois de cada mudança."""
        try:
            self.fila_da_tela(getattr(self, "dias_pedidos_pela_tela", None) or 60)   # o período que a tela pediu por último (60 = o padrão dela)
        except Exception as e:
            logger.debug(f"preparar a lista para a tela: {str(e)[:100]}")

    def salvar_cache(self, forcar=False):
        """Último estado em disco: depois de reiniciar o PC a janela já abre com dados."""
        if not self.atualizado_em or (not forcar and self.relogio() - self.cache_salvo < SALVAR_CACHE_SEGUNDOS):
            return
        desde = (datetime.date.today() - datetime.timedelta(days=JANELA_PAINEL_DIAS + MARGEM_CACHE_DIAS)).isoformat()
        with self.lock:
            solicitacoes_cache, estados_cache = dados.podar_para_cache(self.solicitacoes, self.estados, desde)
            dados_cache = {"versao": VERSAO_CACHE, "solicitacoes": solicitacoes_cache, "estados": estados_cache,
                           "status": self.status, "atualizado_em": self.atualizado_em, "fi": self.fi,
                           "cadastro": self.cadastro, "abas_hotel": self.abas_hotel}
        try:
            CAMINHO_CACHE.parent.mkdir(parents=True, exist_ok=True)
            temporario = CAMINHO_CACHE.with_suffix(".tmp")
            temporario.write_bytes(pickle.dumps(dados_cache, protocol=pickle.HIGHEST_PROTOCOL))
            os.replace(temporario, CAMINHO_CACHE)
            self.cache_salvo = self.relogio()
        except OSError as e:
            logger.warning(f"⚠️ Não consegui salvar o cache do painel ({e})")

    def carregar_cache(self):
        try:
            c = ler_cache_seguro(CAMINHO_CACHE.read_bytes())
        except (FileNotFoundError, OSError, pickle.UnpicklingError, EOFError, AttributeError, ImportError, ValueError, IndexError, TypeError):
            return False
        if c.get("versao") != VERSAO_CACHE:
            return False
        self.solicitacoes, self.estados, self.status = c["solicitacoes"], c["estados"], c["status"]
        self.atualizado_em, self.fi, self.cadastro, self.abas_hotel = c["atualizado_em"], c["fi"], c["cadastro"], c["abas_hotel"]
        return True

    def atualizar_fi(self, forcar=False):
        """Fiscal Intelligence: o Mail Analytics grava 1x por dia, então reler a cada poucos minutos sobra."""
        if not self.fi_id or (not forcar and self.relogio() - self.fi_lido < self.fi_minutos * 60):
            return
        try:
            fi = fiscal_intelligence.ler(self.backend, self.fi_id, self.cadastro, self.desde, ignorar_hoteis=self.ignorar,
                                         lacunas_conhecidas=self.cfg.get("painel", {}).get("lacunas_conhecidas", {}),
                                         somam_fim_de_semana=self.cfg.get("painel", {}).get("somam_fim_de_semana"))
            with self.lock:
                self.fi, self.fi_erro = fi, ""
        except Exception as e:
            logger.warning(f"⚠️ Não consegui ler o Fiscal Intelligence ({e})")
            self.fi_erro = str(e)[:200]
        self.fi_lido = self.relogio()

    def atualizar_canceladas(self):
        """Arquivos (CANCELADA)/(SUBSTITUIDA) do Dropbox: a 1ª leitura dos PDFs leva minutos, então roda
        numa thread e as telas usam a última lista pronta."""
        if self.lendo_canceladas or self.relogio() - self.canceladas_lidas < CANCELADAS_MINUTOS * 60:
            return
        self.lendo_canceladas = True

        def ler():
            try:
                pastas = (self.cfg.get("dropbox_notas") or {}).get("pastas", [])
                cache = canceladas.ler_cache(CAMINHO_CANCELADAS)
                arquivos = canceladas.varrer(pastas, cache)
                canceladas.salvar_cache(CAMINHO_CANCELADAS, cache)
                with self.lock:
                    nomes, sols = list(self.cadastro.nomes()), list(self.solicitacoes)
                canceladas.atribuir_hoteis(arquivos, nomes, sols, self.cfg.get("apelidos_hoteis", {}),
                                           self.cfg.get("painel", {}).get("cnpj_hoteis", {}))
                with self.lock:
                    self.canceladas = arquivos
            except Exception:
                logger.exception("canceladas/substituídas do Dropbox")
            finally:
                self.canceladas_lidas, self.lendo_canceladas = self.relogio(), False

        threading.Thread(target=ler, daemon=True).start()

    def _periodo(self, ini, fim):
        hoje = datetime.date.today()
        ini = max(datetime.date.fromisoformat(ini) if ini else hoje.replace(day=1), self.desde)
        fim = min(datetime.date.fromisoformat(fim) if fim else hoje, hoje)
        return ini, max(fim, ini)

    def _ignorados(self):
        return {self.cadastro.canonico(h) or h for h in self.ignorar}

    def hoteis_por_agente(self):
        """[{hotel, agente}] do Cadastro_Hoteis (sem os ignorados): filtros de hotel e agente da caixa."""
        ign = self._ignorados()
        return [{"hotel": h, "agente": self.cadastro.dados(h).get("agente", ""),
                 "email": str(self.cadastro.dados(h).get("email", "")).strip().lower()}   # caixa do hotel (pastas dos e-mails)
                for h in self.cadastro.nomes() if h not in ign]

    def _fila_do_painel(self):
        ign = self._ignorados()
        return [s for s in self.fila(desde=self.desde.isoformat()) if s["hotel"] not in ign]

    def painel(self, ini, fim):
        ini, fim = self._periodo(ini, fim)
        hoje = datetime.date.today()
        fila = self._fila_do_painel()
        fi = self.fi or {"metricas": [], "fins_de_semana": {}, "saude": {}, "avisos": []}
        return {"ini": ini.isoformat(), "fim": fim.isoformat(), "desde": self.desde.isoformat(),
                "visao": metricas.visao_geral(fi["metricas"], fila, ini, fim, hoje, fi["fins_de_semana"], self.canceladas),
                "hoteis": metricas.tabela_hoteis(fi["metricas"], fila, ini, fim, hoje, self.cadastro, self._ignorados(),
                                                 self.canceladas),
                "saude": fi["saude"], "avisos": fi["avisos"], "fi_erro": self.fi_erro,
                "fi_lido_em": fi["lido_em"].isoformat(timespec="seconds") if fi.get("lido_em") else ""}

    def hotel(self, nome, ini, fim):
        ini, fim = self._periodo(ini, fim)
        fi = self.fi or {"metricas": [], "fins_de_semana": {}}
        return metricas.ficha_hotel(nome, fi["metricas"], self._fila_do_painel(), ini, fim,
                                    datetime.date.today(), fi["fins_de_semana"], self.cadastro, self.canceladas)

    def resumo_status(self):
        s = self.status
        return {"ligado": normalizar(s.get(STATUS_ROTULO_A1, "")) in ("true", "verdadeiro"),
                "ultima_execucao": s.get("Última execução com sucesso", ""),
                "resumo": s.get("Resumo da última execução", ""),
                "online": s.get("Robô online (último sinal)", ""),
                "comando": s.get("Comando", ""), "resposta": s.get("Resposta do robô", "")}


def admins_do_painel(cfg):
    return list((cfg.get("painel", {}) or {}).get("admins") or ["João"])


def pc_de_admin(cfg):
    """PC extra do administrador (ex.: o de casa, que não é o principal): lista `painel.pcs_admin` no config.json, pelo nome do computador.
    Só dá as abas de admin ao João ali; NÃO faz o PC copiar, enviar nem rodar o robô (isso é o papel "principal")."""
    return socket.gethostname().upper() in {str(x).upper() for x in (cfg.get("painel", {}) or {}).get("pcs_admin") or []}


def operadores_deste_pc(cfg, liberado=False):
    """Operadores que este PC pode escolher (22/10/2026): o administrador (João) só no PC dele; nos outros PCs ele não
    aparece nem é aceito. liberado: modo casa e demonstração (só leitura / dados fictícios)."""
    todos = [k for k in cfg.get("agentes", {}) if not str(k).startswith("_")]
    if liberado or e_principal(cfg) or pc_de_admin(cfg):
        return todos
    return [k for k in todos if k not in admins_do_painel(cfg)]


def e_admin_aqui(cfg, nome, liberado=False):
    """Só o João, e só no PC dele — o principal ou um PC listado em painel.pcs_admin (os outros PCs não ganham as opções de admin trocando de usuário)."""
    return bool(liberado) or (nome in admins_do_painel(cfg) and (e_principal(cfg) or pc_de_admin(cfg)))


def _cronometrado(metodo, verbo):
    """Embrulha do_GET/do_POST: registra quanto a resposta demorou (desempenho.py). Não muda nada do que o método faz."""
    def interno(self, *args, **kwargs):
        inicio = time.perf_counter()
        try:
            return metodo(self, *args, **kwargs)
        finally:
            desempenho.MEDIDOR.registrar(desempenho.rota_curta(getattr(self, "path", ""), verbo), time.perf_counter() - inicio,
                                         desempenho.LIMITE_HTTP_S, logger)
    return interno


# nosniff: o navegador não "adivinha" o tipo do arquivo · SAMEORIGIN: só o próprio Painel pode me pôr num quadro (a aba Agentes usa) ·
# no-referrer: nenhum endereço do Painel vai para fora · same-origin: outro site não consegue ler estas respostas.
# CSP ficou de fora de propósito: o visualizador de PDF do hóspede é um quadro com blob e precisa ser testado no PC do trabalho antes.
CABECALHOS_SEGURANCA = (("X-Content-Type-Options", "nosniff"), ("X-Frame-Options", "SAMEORIGIN"),
                        ("Referrer-Policy", "no-referrer"), ("Cross-Origin-Resource-Policy", "same-origin"))


def criar_handler(estado, cfg, token, ultimo_uso, envio=None):
    pc = socket.gethostname()
    hosts_ok = {f"127.0.0.1:{PORTA}", f"localhost:{PORTA}"}
    envio = envio or Envio(ao_terminar=estado.atualizar)
    liberado = lambda: bool(getattr(estado, "so_ver", False) or getattr(estado, "demo", False))   # noqa: E731
    operadores = [k for k in cfg.get("agentes", {}) if not str(k).startswith("_")]
    # o que as rotas (rotas_api.py) enxergam do servidor; cada lambda procura o nome na hora, para os testes poderem trocá-lo
    contexto = SimpleNamespace(
        estado=estado, cfg=cfg, pc=pc, envio=envio, operadores=operadores, temas_ok=TEMAS_OK,
        agente=lambda: nome_do_agente(),
        marca_pagina=lambda: _marca_pagina(),
        e_admin=lambda: e_admin_aqui(estado.cfg, nome_do_agente(), liberado()),
        pode_nfse=lambda: pode_nfse(),
        operadores_deste_pc=lambda recarregar=False: operadores_deste_pc(carregar_config() if recarregar else cfg, liberado()),
        ler_prefs=lambda: ler_prefs(),
        salvar_pref=lambda chave, valor: salvar_pref(chave, valor),
        carregar_config=lambda: carregar_config(),
        e_principal=lambda cfg_: e_principal(cfg_),
        escrever_linhas_status=lambda *a, **k: escrever_linhas_status(*a, **k),
    )

    # Velocidade (01/12/2026, medição do João): /api/estado e /api/correio têm 1,5 a 1,8 MB e eram montados, serializados e assinados
    # do zero a cada pedido da tela, disputando o Python com a volta de fundo (2,7 s de média nos casos lentos). Agora a resposta pronta
    # vale enquanto nada mudou: a mesma marca de dados (marca_tela), o mesmo operador e tema, e no máximo MEMO_SEGUNDOS (os PCs
    # ligados/desligados vão dentro). Qualquer POST apaga tudo (do_POST), então um clique nunca vê a lista de antes dele.
    memo_respostas = {}
    MEMO_SEGUNDOS = 15

    def resposta_guardada(url, rota, q):
        """-> (corpo, pronto) para self._json: a resposta guardada ou uma nova, já serializada e assinada."""
        ligados = getattr(estado, "pcs", None)   # PC que caiu ou voltou conta na hora, não espera os 15 s
        ligados = tuple((p.get("pc"), bool(p.get("online"))) for p in ligados()) if callable(ligados) else ()
        chave = (url.query, estado.marca_tela(), ligados, contexto.agente(), contexto.ler_prefs().get("tema", ""), int(time.monotonic() // MEMO_SEGUNDOS))
        guardada = memo_respostas.get(url.path)
        if guardada and guardada[0] == chave:
            return guardada[1], guardada[2]
        corpo = rota(contexto, q)
        texto = json.dumps(corpo, ensure_ascii=False, default=str)
        pronto = (texto, assinatura_do_texto(texto))
        if not (isinstance(corpo, dict) and corpo.get("erro")):   # erro não fica guardado
            memo_respostas[url.path] = (chave, corpo, pronto)
        return corpo, pronto

    def pode_nfse():
        """A tela de emissão de NFS-e é do administrador no PC dele e dos operadores de `nfse.pcs_emitem` nos PCs deles; modo casa e
        demonstração não valem (diferente das abas de admin)."""
        return nfse_ponte.pode_usar(estado.cfg, nome_do_agente(), e_principal(estado.cfg), nfse_ponte.hospeda_aqui(estado.cfg), liberado(), pc)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def end_headers(self):   # cabeçalhos de segurança em TODA resposta (auditoria 07/11/2026), num ponto só
            for nome, valor in CABECALHOS_SEGURANCA:
                self.send_header(nome, valor)
            super().end_headers()

        def _json(self, corpo, codigo=200, comparar=False, pronto=None):
            """pronto=(texto, versão): a resposta já montada e assinada (memo_respostas), sem serializar 2 MB de novo."""
            texto = pronto[0] if pronto else json.dumps(corpo, ensure_ascii=False, default=str)   # uma serialização só (fluidez, 09/11/2026)
            versao = ""
            if comparar and codigo == 200:   # velocidade 3: a tela já tem isso = não manda de novo
                versao = pronto[1] if pronto else assinatura_do_texto(texto)
                if self.headers.get("X-Versao") == versao:   # só a hora da leitura e os PCs vão junto; nada de comprimir 2 MB à toa
                    junto = {k: corpo[k] for k in VOLATEIS_JUNTO if isinstance(corpo, dict) and k in corpo}
                    texto = json.dumps({"__igual": True, **junto}, ensure_ascii=False, default=str)
            dados_, gz = comprimir_se_vale(texto.encode("utf-8"), self.headers.get("Accept-Encoding"))
            try:
                self.send_response(codigo)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                if versao:
                    self.send_header("X-Versao", versao)
                if gz:
                    self.send_header("Content-Encoding", "gzip")
                    self.send_header("Vary", "Accept-Encoding")
                self.send_header("Content-Length", str(len(dados_)))
                self.end_headers()
                self.wfile.write(dados_)
            except (ConnectionError, TimeoutError):   # a janela fechou ou trocou de tela no meio da resposta: não é erro do Painel
                logger.debug("cliente saiu antes do fim da resposta")

        def _nfse(self, metodo):
            """Tela de emissão de NFS-e dentro do Painel (12/12/2026): só o administrador, no PC dele (não vale modo casa nem demonstração).
            O quadro da página "Notas fiscais" não manda o X-Token do Painel; vale o cookie que o Painel dá ao administrador em
            POST /api/nfse/sessao (HttpOnly, SameSite=Strict), mais Host e Origin. Ver painel/nfse_ponte.py."""
            if self.headers.get("Host") not in hosts_ok:
                return self._json({"erro": "host"}, 403)
            url = urlparse(self.path)
            if not pode_nfse():
                return self._json({"erro": "não encontrado"}, 404)
            if url.path == "/nfse":                        # os endereços da tela de emissão são relativos a /nfse/
                self.send_response(301)
                self.send_header("Location", "/nfse/")
                self.send_header("Content-Length", "0")
                return self.end_headers()
            if not nfse_ponte.cookie_ok(self.headers.get("Cookie"), token):
                return self._json({"erro": "não autorizado"}, 403)
            corpo = b""
            if metodo == "POST":
                origem = self.headers.get("Origin")
                if origem is not None and origem not in {f"http://127.0.0.1:{PORTA}", f"http://localhost:{PORTA}"}:
                    return self._json({"erro": "origem"}, 403)
                try:
                    tamanho = int(self.headers.get("Content-Length") or 0)
                except ValueError:
                    return self._json({"erro": "tamanho inválido"}, 400)
                if tamanho < 0 or tamanho > nfse_ponte.LIMITE_CORPO:
                    return self._json({"erro": "pedido grande demais"}, 413)
                corpo = self.rfile.read(tamanho)
            status, tipo, dados = estado.nfse_servir(metodo, url.path[len("/nfse"):] or "/", corpo, dict(self.headers.items()), nome_do_agente())
            self.send_response(status)
            self.send_header("Content-Type", tipo)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(dados)))
            self.end_headers()
            return self.wfile.write(dados)

        def _autorizado(self):
            # Host fixo barra DNS rebinding; token barra POST vindo de outra página aberta no navegador
            return self.headers.get("Host") in hosts_ok and hmac.compare_digest(str(self.headers.get("X-Token") or ""), token)   # tempo constante

        def do_GET(self):
            ultimo_uso[0] = time.monotonic()
            if self.headers.get("Host") not in hosts_ok:
                return self._json({"erro": "host"}, 403)
            url = urlparse(self.path)
            if url.path == "/nfse" or url.path.startswith("/nfse/"):
                return self._nfse("GET")
            # A tela do Painel em React (27/11/2026): app_ui/v2, com a senha desta sessão no <meta name="painel-token">.
            if url.path in PAGINAS_DA_TELA:
                html = _pagina_inteira()
                if not html:
                    corpo = "A tela do Painel não está montada neste PC (falta app_ui/v2). Atualize o Painel.".encode("utf-8")
                    self.send_response(503)
                    self.send_header("Content-Type", "text/plain; charset=utf-8")
                    self.send_header("Content-Length", str(len(corpo)))
                    self.end_headers()
                    return self.wfile.write(corpo)
                corpo, gz = comprimir_se_vale(html.replace("__TOKEN__", token).encode("utf-8"), self.headers.get("Accept-Encoding"))
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Cache-Control", "no-cache")
                if gz:
                    self.send_header("Content-Encoding", "gzip")
                    self.send_header("Vary", "Accept-Encoding")
                self.send_header("Content-Length", str(len(corpo)))
                self.end_headers()
                return self.wfile.write(corpo)
            arquivo_v2 = arquivo_da_tela_nova(url.path)
            if arquivo_v2:
                corpo, gz = comprimir_se_vale(arquivo_v2.read_bytes(), self.headers.get("Accept-Encoding"))
                self.send_response(200)
                self.send_header("Content-Type", TIPOS_V2[arquivo_v2.suffix])
                self.send_header("Cache-Control", "max-age=31536000, immutable")   # o nome muda a cada montagem: pode guardar
                if gz:
                    self.send_header("Content-Encoding", "gzip")
                    self.send_header("Vary", "Accept-Encoding")
                self.send_header("Content-Length", str(len(corpo)))
                self.end_headers()
                return self.wfile.write(corpo)
            selo = re.fullmatch(r"/assinaturas/([a-z0-9]+)\.png", url.path)
            if selo and envio_nf.caminho_selo(selo.group(1)):
                corpo = envio_nf.caminho_selo(selo.group(1)).read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "image/png")
                self.send_header("Cache-Control", "no-cache")
                self.send_header("Content-Length", str(len(corpo)))
                self.end_headers()
                return self.wfile.write(corpo)
            if url.path in ("/api/agentes/mapa", "/api/agentes", "/api/desempenho", "/api/agentes/registro"):   # aba Agentes do Smith (28/10/2026): só o administrador, no PC dele
                if not e_admin_aqui(estado.cfg, nome_do_agente(), liberado()):
                    return self._json({"erro": "Só o administrador vê esta aba, no PC dele."}, 403)
                if url.path == "/api/agentes":
                    return self._json(agentes_smith.estado(estado.pcs()))
                if url.path == "/api/agentes/registro":   # o log de tudo deste PC, para a faxina (07/12/2026); só leitura
                    q = {k: v[0] for k, v in parse_qs(url.query).items()}
                    try:
                        return self._json(registros.ler(q.get("horas", 24), q.get("nivel", ""), q.get("modulo", ""), q.get("arquivo", ""),
                                                        q.get("q", ""), q.get("limite", 300)))
                    except ValueError:
                        return self._json({"erro": "filtro inválido"}, 400)
                if url.path == "/api/desempenho":   # quanto cada etapa do servidor demora (desempenho.py); só nomes e milissegundos
                    return self._json({"servidor": desempenho.MEDIDOR.resumo(), "versao": estado.versao})
                # os blocos e ligações do mapa (27/11/2026: a aba é React, telas/agentes/; os dados ficam fora do pacote da tela,
                # que vai para todos os PCs, e só saem daqui para o administrador)
                corpo, gz = comprimir_se_vale((PASTA_UI / "agentes" / "mapa.json").read_bytes(), self.headers.get("Accept-Encoding"))
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                if gz:
                    self.send_header("Content-Encoding", "gzip")
                    self.send_header("Vary", "Accept-Encoding")
                self.send_header("Cache-Control", "no-cache")
                self.send_header("Content-Length", str(len(corpo)))
                self.end_headers()
                return self.wfile.write(corpo)
            if url.path == "/ajustes.js":   # tempos e limites que a tela usa, do ajustes.json (04/11/2026); nada de segredo
                corpo = ajustes.js_da_tela().encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/javascript; charset=utf-8")
                self.send_header("Cache-Control", "no-cache")
                self.send_header("Content-Length", str(len(corpo)))
                self.end_headers()
                return self.wfile.write(corpo)
            estatico = ESTATICOS.get(url.path)
            if estatico:
                arquivo, tipo = estatico
                corpo = (PASTA_UI / arquivo).read_bytes()
                gz = False
                if tipo.startswith("text/"):   # imagem e fonte já são comprimidas
                    corpo, gz = comprimir_se_vale(corpo, self.headers.get("Accept-Encoding"))
                self.send_response(200)
                self.send_header("Content-Type", tipo)
                if gz:
                    self.send_header("Content-Encoding", "gzip")
                    self.send_header("Vary", "Accept-Encoding")
                self.send_header("Cache-Control", "no-cache")
                self.send_header("Content-Length", str(len(corpo)))
                self.end_headers()
                return self.wfile.write(corpo)
            if not self._autorizado():
                return self._json({"erro": "não autorizado"}, 403)
            rota = rotas_api.GET.get(url.path)
            if rota is None:
                return self._json({"erro": "não encontrado"}, 404)
            q = {k: v[0] for k, v in parse_qs(url.query).items()}
            try:
                if url.path in rotas_api.COMPARAR:
                    corpo, pronto = resposta_guardada(url, rota, q)
                    return self._json(corpo, comparar=True, pronto=pronto)
                return self._json(rota(contexto, q), comparar=False)
            except KeyError as e:
                return self._json({"erro": str(e).strip("'\"")}, 404)
            except ValueError as e:
                return self._json({"erro": f"parâmetro inválido: {e}"}, 400)
            except Exception as e:
                logger.exception("erro na API")
                return self._json({"erro": f"não deu pra buscar agora: {e}"}, 500)

        def do_POST(self):
            ultimo_uso[0] = time.monotonic()
            memo_respostas.clear()   # toda ação pode mudar a lista: a próxima leitura da tela monta de novo
            if urlparse(self.path).path.startswith("/nfse/"):
                return self._nfse("POST")
            if not self._autorizado():
                try:   # lê (e joga fora) um corpo pequeno antes de recusar: fechar com dado não lido faz o Windows derrubar a resposta (WinError 10053)
                    sobra = int(self.headers.get("Content-Length") or 0)
                    if 0 < sobra <= 65536:
                        self.rfile.read(sobra)
                except (ValueError, OSError):
                    pass
                return self._json({"erro": "não autorizado"}, 403)
            try:
                tamanho = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                return self._json({"erro": "tamanho inválido"}, 400)
            if tamanho < 0 or tamanho > CORPO_MAXIMO_BYTES:   # teto do que a tela pode mandar (anexo vai em base64): barra pedido enorme na memória
                return self._json({"erro": "pedido grande demais"}, 413)
            try:
                corpo = json.loads(self.rfile.read(tamanho) or b"{}")
            except ValueError:
                return self._json({"erro": "JSON inválido"}, 400)
            path = urlparse(self.path).path
            if path == "/api/nfse/sessao":   # o administrador abre a tela de emissão: ganha o cookie que o quadro usa em /nfse/
                if not pode_nfse():
                    return self._json({"ok": False, "motivo": "A tela de emissão é só do administrador, no PC dele."}, 403)
                # campo de senha: no PC que hospeda a tela, ou em qualquer PC liberado (a senha segue ao Servidor RA, cifrada)
                texto = json.dumps({"ok": True, "entrar": nfse_ponte.pode_ligar_aqui(cfg) or not nfse_ponte.hospeda_aqui(cfg)}).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Set-Cookie", f"{nfse_ponte.NOME_DO_COOKIE}={nfse_ponte.cookie_esperado(token)}; Path=/nfse; HttpOnly; SameSite=Strict")
                self.send_header("Content-Length", str(len(texto)))
                self.end_headers()
                return self.wfile.write(texto)
            if path in ("/api/nfse/entrar", "/api/nfse/sair"):   # ligar/desligar a tela com a senha do certificado (ADR-17)
                if not pode_nfse():
                    return self._json({"ok": False, "motivo": "A tela de emissão é só do administrador, no PC dele."}, 403)
                if not nfse_ponte.hospeda_aqui(cfg):   # PC liberado que não hospeda a tela: o Servidor RA liga/desliga por pedido
                    if path.endswith("sair"):
                        ok, motivo = estado.nfse_ligar_pelo_servidor(nome_do_agente(), "", sair=True)
                    else:
                        ok, motivo = estado.nfse_ligar_pelo_servidor(nome_do_agente(), str(corpo.get("senha") or ""), senha2=str(corpo.get("senha2") or ""))
                    return self._json({"ok": ok, "motivo": motivo})
                if path.endswith("sair"):
                    nfse_ponte.desligar()
                    logger.info("🧾 Tela de emissão desligada pela aba Notas fiscais")
                    return self._json({"ok": True})
                ok, motivo = nfse_ponte.ligar(cfg, str(corpo.get("senha") or ""), str(corpo.get("senha2") or ""))
                logger.info(f"🧾 Tela de emissão: ligar pela aba Notas fiscais -> {'ligada' if ok else 'recusada'}")
                return self._json({"ok": ok, "motivo": motivo})
            if path == "/api/nfse/pendentes":    # pedidos do formulário do Cecomtur ainda sem NF (ADR-22); só o administrador, nos 2 PCs
                if not pode_nfse():
                    return self._json({"ok": False, "motivo": "A lista de pendentes é só do administrador, no PC dele."}, 403)
                if (cfg.get("nfse") or {}).get("pendentes_fonte") == "planilha":   # modo antigo: tudo da planilha, sem olhar a caixa
                    dias = nfse_pendentes.configuracao(cfg)[1]
                    return self._json({"ok": True, "pendentes": nfse_pendentes.montar(estado.fila(dias), cfg), "dias": dias})
                todos = estado.lista_correio().get("emails", [])
                if not todos:   # o Painel acabou de ligar e ainda não leu as caixas: lista vazia agora enganaria ("nada pendente")
                    return self._json({"ok": False, "motivo": "O Painel ainda está lendo as caixas de e-mail. Tente de novo em instantes."})
                fila = estado.fila(60)
                outros = nfse_pendentes.outros_hoteis(corpo.get("hoteis"), estado._caixas_de_hotel()) if corpo.get("hoteis") else []
                resposta = nfse_pendentes.juntar_hoteis(nfse_pendentes.montar_da_caixa(todos, fila, cfg), todos, fila, cfg, outros)
                return self._json({"ok": True, **resposta})
            if path == "/api/nfse/solicitacoes":    # solicitações por e-mail do Cecomtur (não formulário), lidas sob pedido (ADR-25)
                if not pode_nfse():
                    return self._json({"ok": False, "motivo": "A leitura das solicitações é só do administrador, no PC dele."}, 403)
                todos = estado.lista_correio().get("emails", [])
                if not todos:
                    return self._json({"ok": False, "motivo": "O Painel ainda está lendo as caixas de e-mail. Tente de novo em instantes."})
                texto = lambda i, pc: estado.texto_email(i, pc)
                outros = nfse_pendentes.outros_hoteis(corpo.get("hoteis"), estado._caixas_de_hotel()) if corpo.get("hoteis") else []
                resposta = nfse_solicitacoes.juntar_hoteis(nfse_solicitacoes.ler(todos, cfg, texto), todos, cfg, texto, outros)
                return self._json({"ok": True, **resposta})
            if path == "/api/nfse/do_email":    # botão "Emitir nota" do e-mail aberto: lê o que está escrito no texto dele
                if not pode_nfse():
                    return self._json({"ok": False, "motivo": "A tela de emissão é só do administrador, no PC dele."}, 403)
                return self._json({"ok": True, "dados": nfse_solicitacoes.extrair(str(corpo.get("assunto") or ""), str(corpo.get("texto") or ""),
                                                                                 str(corpo.get("ano") or "")[:4], str(corpo.get("remetente") or ""))})
            if path == "/api/nfse/nota_fornecedor":    # nota da Decolar/Hotelbeds: o valor escrito na descrição dela
                if not pode_nfse():
                    return self._json({"ok": False, "motivo": "A tela de emissão é só do administrador, no PC dele."}, 403)
                return self._json(nfse_fornecedor.ler_pdf(corpo["b64"]) if corpo.get("b64") else nfse_fornecedor.ler_texto(corpo.get("texto")))
            if path == "/api/nfse/abrir_pdf":    # a janela do Painel não abre outra janela: o Windows abre o PDF da nota
                if not pode_nfse():
                    return self._json({"ok": False, "motivo": "A tela de emissão é só do administrador, no PC dele."}, 403)
                ok, motivo = nfse_ponte.abrir_pdf(cfg, str(corpo.get("chave") or ""), pasta_estado=PASTA_ESTADO)
                return self._json({"ok": ok, "motivo": motivo})
            if path == "/api/nfse/conversas":    # aba Enviar: em qual conversa do hóspede a nota vai como resposta
                if not pode_nfse():
                    return self._json({"ok": False, "motivo": "A tela de emissão é só do administrador, no PC dele."}, 403)
                return self._json({"ok": True, **estado.conversas_da_nota(corpo, str(corpo.get("email_id") or ""), str(corpo.get("termo") or ""))})
            if path == "/api/nfse/envios":    # aba Enviar: para quem vai cada nota e o que já foi enviado
                if not pode_nfse():
                    return self._json({"ok": False, "motivo": "A tela de emissão é só do administrador, no PC dele."}, 403)
                if corpo.get("enviadas"):
                    nfse_ponte.marcar_enviada(PASTA_ESTADO, corpo.get("enviadas"), time.strftime("%Y-%m-%dT%H:%M:%S"))
                if corpo.get("falharam"):    # o envio não saiu: a nota volta para a aba Enviar
                    nfse_ponte.marcar_enviada(PASTA_ESTADO, corpo.get("falharam"), "")
                achados = nfse_pendentes.emails_informados(estado.fila(60), cfg, corpo.get("notas")) if corpo.get("notas") else {}
                return self._json({"ok": True, "envios": nfse_ponte.envios(PASTA_ESTADO), "do_formulario": achados})
            if path == "/api/nfse/baixar":    # salva o PDF na pasta do agente no Dropbox, com o nome "NF n - TITULAR - ESTADA"
                if not pode_nfse():
                    return self._json({"ok": False, "motivo": "A tela de emissão é só do administrador, no PC dele."}, 403)
                ok, caminho, motivo = nfse_ponte.salvar_na_pasta(cfg, PASTA_ESTADO, str(corpo.get("chave") or ""), nome_do_agente(),
                                                                 estado.nfse_servir, str(corpo.get("nome") or ""))
                # o arquivo também vai para a área de transferência: Ctrl+V já anexa a nota (pedido do João, 16/12/2026)
                return self._json({"ok": ok, "caminho": caminho, "motivo": motivo, "copiado": bool(ok and nfse_ponte.copiar_arquivo_para_area(caminho))})
            if path in ("/api/nfse/guardar_nome", "/api/nfse/nome_da_nota"):   # nome do PDF: "NF n - TITULAR - ESTADA"
                if not pode_nfse():
                    return self._json({"ok": False, "motivo": "A tela de emissão é só do administrador, no PC dele."}, 403)
                chave = str(corpo.get("chave") or "")
                if path.endswith("nome_da_nota"):
                    return self._json({"ok": True, "nome": nfse_ponte.nome_guardado(PASTA_ESTADO, chave)})
                ok, nome, motivo = nfse_ponte.guardar_nome(cfg, PASTA_ESTADO, chave, str(corpo.get("titular") or ""), str(corpo.get("estada") or ""),
                                                           corpo.get("envio") if isinstance(corpo.get("envio"), dict) else None)
                return self._json({"ok": ok, "nome": nome, "motivo": motivo})
            if getattr(estado, "so_ver", False) and path not in rotas_api.POST_NO_MODO_CASA:
                return self._json({"ok": False, "motivo": "Modo casa: só visualização. Faça isso no PC do trabalho."})
            rota = rotas_api.POST.get(path)
            if rota is None:
                return self._json({"erro": "não encontrado"}, 404)
            try:
                resposta = rota(contexto, corpo)
                if isinstance(resposta, tuple):   # (corpo, código HTTP)
                    return self._json(*resposta)
                return self._json(resposta)
            except KeyError as e:
                return self._json({"ok": False, "motivo": str(e).strip("'\"")}, 409)
            except ValueError as e:
                return self._json({"ok": False, "motivo": str(e)}, 400)
            except Exception as e:
                logger.exception("erro na API")
                return self._json({"ok": False, "motivo": f"Erro ao gravar na planilha: {e}"}, 500)

    for verbo in ("do_GET", "do_POST"):   # tempo de cada resposta à tela (só a rota, sem o que vem depois do "?")
        setattr(Handler, verbo, _cronometrado(getattr(Handler, verbo), verbo[3:]))
    return Handler


def abrir_janela():
    """Abre o app (app_janela.py, pywebview). Sem pywebview instalado, cai pro Edge em modo aplicativo."""
    try:
        import webview  # noqa: F401
        pythonw = PASTA_PROJETO / ".venv" / "Scripts" / "pythonw.exe"
        subprocess.Popen([str(pythonw), str(PASTA_PROJETO / "src" / "app_janela.py")], cwd=str(PASTA_PROJETO))
        return
    except ImportError:
        pass
    edge = next((p for p in EDGE if os.path.exists(p)), None)
    url = f"http://127.0.0.1:{PORTA}/"
    if edge is None:
        import webbrowser
        return webbrowser.open(url)
    perfil = armazem.caminho("app_edge")   # perfil separado: a janela não se mistura com o Edge do usuário
    subprocess.Popen([edge, f"--app={url}", f"--user-data-dir={perfil}", "--window-size=1440,900",
                      "--no-first-run", "--no-default-browser-check"])


def esperar_proxima_volta(estado, ultimo_uso, em_uso, em_fundo, relogio=time.monotonic, dormir=time.sleep):
    """Espera a próxima leitura da Central: 15 s com a janela aberta, 1 min fechada. Novidade do robô (21/10/2026)
    adianta, com a janela aberta e pelo menos ACORDAR_MIN_SEGUNDOS depois da última leitura. Enquanto espera, olha a
    pasta de notas do Dropbox a cada 10 s. -> "tempo" | "novidade" """
    inicio = relogio()
    while True:
        aberta = relogio() - ultimo_uso[0] < JANELA_ABERTA_SEGUNDOS
        passou = relogio() - inicio
        if passou >= (em_uso if aberta else em_fundo):
            return "tempo"
        if aberta and estado.acordar.is_set() and passou >= ACORDAR_MIN_SEGUNDOS:
            return "novidade"
        try:
            estado.olhar_dropbox()
        except Exception:
            logger.debug("olhar o Dropbox", exc_info=True)
        dormir(1)


def porta_livre():
    with socket.socket() as s:
        return s.connect_ex(("127.0.0.1", PORTA)) != 0


def proxima_pausa_da_etapa(espera, pausa, limite, ok):
    """A pausa da próxima volta de `etapa_lenta` (09/12/2026): deu certo, volta pro normal; deu erro, dobra (até
    `limite`) — servidor central lento não vira cada PC batendo nele ainda mais forte, a cada `pausa` segundos."""
    return pausa if ok else min(espera * 2, limite)


def travar_instancia_unica():
    """Um servidor do Painel por PC (21/10/2026). Só olhar a porta deixava brecha: dois abertos quase juntos passavam os
    dois e, no Windows, os dois conseguem abrir a mesma porta. Dois Painéis vivos leem a mesma fila Envios_NF e podiam
    mandar o mesmo e-mail duas vezes. Mesma trava do robô e da janela.
    -> arquivo travado (manter aberto enquanto o processo vive) | None se já há outro."""
    import msvcrt
    os.makedirs(PASTA_ESTADO, exist_ok=True)
    arquivo = open(armazem.caminho("_painel.lock"), "a+b")
    try:
        msvcrt.locking(arquivo.fileno(), msvcrt.LK_NBLCK, 1)
        return arquivo
    except OSError:
        arquivo.close()
        return None


_TRAVA = None   # fica aberta enquanto o Painel vive


def main():
    global _TRAVA
    sem_janela = "--sem-janela" in sys.argv
    limite = time.monotonic() + (10 if sem_janela else 0)   # religado logo após matar o anterior: porta e trava levam
    while True:                                              # uns segundos pra soltar
        _TRAVA = travar_instancia_unica() if porta_livre() else None
        if _TRAVA or time.monotonic() >= limite:
            break
        time.sleep(0.5)
    if not _TRAVA:
        if not sem_janela:
            abrir_janela()
        return 0

    from central.backend_roteado import criar_backend
    cota_google.configurar("painel")
    modo_demo = "--demo" in sys.argv   # PC de casa: dados fictícios, sem Google/Outlook/chave (src/painel/demo.py)
    cfg = carregar_config(exigir_chave=not modo_demo)
    so_ver = "--visualizar" in sys.argv and not modo_demo   # PC de casa com a chave: dados reais, só leitura
    if modo_demo:
        from painel import demo
        global CAMINHO_CACHE
        CAMINHO_CACHE = armazem.caminho("painel_cache_demo.pkl")
        cfg = demo.configurar_cfg(cfg)
        backend_demo = demo.BackendDemo()
        estado = Estado(backend_demo, cfg)
        demo.preparar(estado, backend_demo)
        logger.info("🧪 MODO DEMONSTRAÇÃO: dados fictícios, nada vai pro Google nem pro Outlook")
    elif so_ver:
        from central.backend_roteado import criar_backend_casa
        CAMINHO_CACHE = armazem.caminho("painel_cache_casa.pkl")
        estado = Estado(criar_backend_casa(cfg), cfg)
        logger.info("🏠 MODO CASA: dados reais, só visualização (não grava na Central, não mexe no Outlook)")
    else:
        estado = Estado(criar_backend(cfg), cfg)
    estado.demo = modo_demo
    estado.so_ver = so_ver
    if not modo_demo and estado.carregar_cache():
        logger.info(f"📦 Último estado carregado do disco ({estado.atualizado_em:%d/%m %H:%M}) — atualizando em seguida.")
    if not modo_demo and not so_ver:
        estado.segredo = rede_local.segredo_da_chave(caminho_chave_google(cfg))
        estado.rede_ligada = rede_local.Servidor(estado.segredo, {"buscar": estado.rede_buscar, "texto": estado.rede_texto,
                                                                  "anexo": estado.rede_anexo, "ping": estado.rede_ping,
                                                                  "enviar": estado.rede_enviar,
                                                                  "enviar_relatorio": estado.rede_enviar_relatorio,
                                                                  "desligar_consolidado": estado.rede_desligar_consolidado,
                                                                  "atualizar_mail_analytics": estado.rede_atualizar_mail_analytics,
                                                                  "envio_nf": estado.rede_envio_nf,
                                                                  "nfse": estado.rede_nfse, "nfse_ligar": estado.rede_nfse_ligar,
                                                                  "novidade": estado.rede_novidade,
                                                                  "enviar_receber": estado.rede_enviar_receber,
                                                                  "caixas": estado.rede_caixas,
                                                                  "reiniciar_outlook": estado.rede_reiniciar_outlook,
                                                                  "conferir_envio": estado.rede_conferir_envio}).iniciar()
    if not modo_demo and not so_ver:
        envio_automatico.iniciar(estado)   # relatório do dia aos chefes, se estiver ligado neste PC
    token = secrets.token_urlsafe(24)
    ultimo_uso = [-1e9]
    estado.uso_ref = ultimo_uso
    servidor = ServidorPainel(("127.0.0.1", PORTA), criar_handler(estado, cfg, token, ultimo_uso))
    app = cfg.get("app", {})
    em_uso, em_fundo = int(app.get("atualizar_segundos", 15)), int(app.get("atualizar_segundos_fundo", 60))
    if so_ver:   # a cota do Google é dos 4 PCs do trabalho: em casa relê bem mais devagar
        em_uso, em_fundo = max(em_uso, 60), max(em_fundo, 300)

    def laco():
        """Fica rodando enquanto o PC estiver ligado. Janela aberta: relê rápido; fechada: devagar (cota da API)."""
        while True:
            estado.acordar.clear()   # novidade que chegar durante a leitura vale para a próxima volta
            medir = desempenho.MEDIDOR.medir   # só cronometra (28/10/2026): o que passa de 30 s vai para o log
            with medir("painel.volta_completa", logger=logger):
                with medir("painel.atualizar", logger=logger):
                    estado.atualizar()
                # Publica já o que veio da Central (09/11/2026, fluidez). As etapas lentas (notas dos e-mails, Fiscal Intelligence,
                # atividade: 5-20 s cada) rodam cada uma na sua linha, abaixo: o pedido novo e os cliques não esperam por elas.
                estado.preparar_para_a_tela()
                estado.versao_tela += 1
                with medir("painel.canceladas", logger=logger):
                    estado.atualizar_canceladas()
                with medir("painel.salvar_cache", logger=logger):
                    estado.salvar_cache()
            estado.versao_tela += 1
            quebra = desempenho.MEDIDOR.quebra_da_volta("painel.volta_completa", ETAPAS_DA_VOLTA)   # volta lenta: diz onde o tempo foi
            if quebra:
                logger.warning(quebra)
            desempenho.MEDIDOR.talvez_resumir(logger)   # de tempos em tempos: as etapas mais pesadas, com média e p95
            esperar_proxima_volta(estado, ultimo_uso, em_uso, em_fundo)

    def etapa_lenta(nome, trabalho, pausa, pausa_maxima=None):
        """Uma etapa lenta na sua própria linha (09/11/2026, fluidez): antes as 3 rodavam em fila dentro da volta (a volta chegava a
        40-60 s e a novidade esperava). Cada uma já se limita sozinha (NOTAS_EMAILS_SEGUNDOS, fi_minutos, ATIVIDADE_CACHE_SEGUNDOS).

        09/12/2026 (achado: Windows Update + varredura do antivírus deixaram o servidor central lento por horas numa
        madrugada): erro em sequência dobra a pausa a cada volta, até `pausa_maxima` (padrão: 8x a pausa normal) —
        servidor central lento não vira 1 pedido novo a cada `pausa` segundos de CADA PC batendo nele ainda mais
        fraco; volta ao normal na primeira vez que der certo de novo."""
        limite = pausa_maxima or pausa * 8
        def corre():
            espera = pausa
            while True:
                ok = True
                try:
                    with desempenho.MEDIDOR.medir(nome, logger=logger):
                        trabalho()
                    estado.versao_tela += 1   # a tela busca de novo o que essa etapa trouxe
                except Exception as e:   # a tela segue com o último valor guardado
                    logger.warning(f"⚠️ {nome}: {str(e)[:100]}")
                    ok = False
                espera = proxima_pausa_da_etapa(espera, pausa, limite, ok)
                time.sleep(espera)
        threading.Thread(target=corre, daemon=True, name=nome).start()

    threading.Thread(target=laco, daemon=True).start()
    etapa_lenta("painel.notas_emails", estado.atualizar_notas_emails, 5)
    etapa_lenta("painel.fiscal_intelligence", estado.atualizar_fi, 30)
    etapa_lenta("painel.atividade", estado.atualizar_atividade, 5)
    if not modo_demo:   # 07/12/2026: o relatório da Gerência já pronto antes do clique (só lê a planilha quando a cópia vence)
        etapa_lenta("painel.relatorio_semana", lambda: relatorio_semana.aquecer(
            estado.backend, estado.cfg.get("mail_analytics_planilha", relatorio_semana.PLANILHA_MAIL_ANALYTICS)), 60)
    if not modo_demo and not so_ver:
        if not sem_outlook(cfg):   # PC só com o Painel não tem Outlook para vigiar nem para indexar
            estado.vigiar_caixa_de_saida()
            estado.iniciar_indice()
        estado.iniciar_nf_achadas()
        estado.iniciar_vigia_de_envios()   # servidor central ligado: avisa o PC dono do envio na hora
    try:
        acessos.limpar()   # registro de acessos: só os últimos 12 meses
    except Exception as e:
        logger.warning(f"Limpeza do registro de acessos não rodou: {e}")
    try:
        liberado = limpeza.aparar_registros(PASTA_LOGS)   # cópia girada antiga e grande (auditoria 27/10/2026)
        if liberado:
            logger.info(f"🧹 Registros antigos apagados: {liberado // 1_000_000} MB")
    except Exception as e:   # limpeza nunca derruba o Painel
        logger.warning(f"Limpeza de registros não rodou: {e}")
    logger.info(f"🖥️ Painel Notas Fiscais no ar em http://127.0.0.1:{PORTA}/ · agente {nome_do_agente()}")
    if not sem_janela:
        abrir_janela()
    servidor.serve_forever()
    return 0


if __name__ == "__main__":
    sys.exit(main())
