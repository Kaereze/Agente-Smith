"""Estado da rede entre os PCs: o que este PC responde aos outros e o que pergunta a eles."""

import datetime
import json
import socket
import threading
import time
import urllib.error
import uuid

from painel import atividade
from painel import nfse_ponte
import avisos_windows
from emails import busca_outlook
from emails import enderecos
from central import cota_google
from emails import enviar_receber
from emails import envio_pc_dono
from emails import envio_relatorio
from emails import espelho_emails
from emails import outlook_vivo
from rede import rede_local
from rede import rede_pcs
from painel import relatorio_semana
from painel import saude
from config import e_principal, sem_outlook
from sistema.log_util import configurar_logging
import ajustes

logger = configurar_logging("app")

VERIFICAR_ATUALIZACAO_MINUTOS = ajustes.valor("atualizacao.verificar_github_minutos")
TELAS = {"visao": "Visão geral", "fila": "Notas fiscais", "correio": "E-mails", "log": "Log", "maquinas": "Máquinas"}   # pra Máquinas mostrar onde cada um está
SEM_REDE_SEGUNDOS = ajustes.valor("rede.pc_sem_resposta_segundos")   # PC que não respondeu pela rede: 5 min usando a cópia, sem esperar
JANELA_ABERTA_SEGUNDOS = ajustes.valor("rede.janela_fechada_apos_segundos")   # a janela pede dados a cada 15 s; sem pedido há 90 s = fechada
ATIVIDADE_CACHE_SEGUNDOS = ajustes.valor("rede.atividade_cache_segundos")



class RedeMixin:
    """Métodos de Estado (app_servidor.py) movidos para cá em 29/10/2026; mesma lógica, mesmo `self`."""

    # ---------- rede de PCs ----------
    def _extras_pc(self):
        """Colunas E-J da linha deste PC em PCs_Painel."""
        outlook = "sem Outlook" if sem_outlook(self.cfg) else (self.outlook or "?")
        leituras, escritas = cota_google.consumo_deste_pc()
        # "'" na frente: a planilha lê "09119e6" como número (9.12E+09) e estragaria a versão
        uso = getattr(self, "uso_ref", None)
        aberta = bool(uso and time.monotonic() - uso[0] < JANELA_ABERTA_SEGUNDOS)
        tela = TELAS.get(getattr(self, "vista_atual", ""), "")
        return [outlook, "'" + self.versao, self.cfg.get("papel", ""), rede_pcs.ultima_conferencia(),
                rede_local.endereco_deste_pc() if self.rede_ligada else "", f"'{leituras}/{escritas}",
                f"aberto|{tela}|{datetime.datetime.now():%H:%M}" if aberta else "fechado",
                saude.coluna(getattr(self, "saida_travada", 0), self._ultima_copia(), self._planilhas_sem_cadastro(),
                             self._ultimo_robo(), getattr(self, "ultimo_recebido", ""), getattr(self, "motivo_outlook", ""),
                             getattr(self, "caixas_senha", []))]

    def _rede(self, lidas, solicitacoes):
        if getattr(self, "so_ver", False):   # modo casa: só olha; não executa comando nem se registra como PC
            return
        pc, agente = socket.gethostname(), self._agente()
        linhas = []
        try:
            linhas += self._conferir_reinicio(agente)
        except Exception:
            logger.debug("conferir reinício", exc_info=True)
        try:
            linhas += self._conferencia_diaria(agente)
        except Exception:
            logger.debug("conferência diária", exc_info=True)
        if not self.versao_registrada:   # 1ª volta depois de ligar: registra se a versão mudou
            try:
                anterior = self._caminho_versao().read_text(encoding="utf-8").strip()
            except OSError:
                anterior = ""
            if anterior and anterior != self.versao:
                linhas.append(atividade.linha(atividade.ATUALIZADO, detalhe=f"de {anterior} para {self.versao}", agente=agente))
            self._caminho_versao().write_text(self.versao, encoding="utf-8")
            self.versao_registrada = True
        estado_outlook = None if sem_outlook(self.cfg) else rede_pcs.outlook_aberto()   # "aberto" | "sem janela" | "fechado" | None
        if estado_outlook is not None and estado_outlook != self.outlook:
            aberto = estado_outlook == "aberto"
            if self.outlook is not None or not aberto:
                tipo = atividade.OUTLOOK_ABERTO if aberto else atividade.OUTLOOK_FECHADO
                detalhe = ("o robô deste PC voltou a ler os e-mails das caixas daqui" if aberto else
                           "Outlook aberto sem janela: não baixa e-mail (o guardião vai abrir)" if estado_outlook == "sem janela"
                           else "o robô deste PC parou de ler os e-mails das caixas daqui")
                linhas.append(atividade.linha(tipo, detalhe=detalhe, agente=agente))
            self.outlook = estado_outlook
        # Pedido novo na planilha: só o principal registra (os outros veriam o mesmo e repetiriam)
        chaves = {s["chave"]: s for s in solicitacoes}
        if self.chaves_vistas is not None and e_principal(self.cfg):
            novas = [chaves[k] for k in chaves.keys() - self.chaves_vistas]
            linhas += [atividade.linha(atividade.NOVA_SOLICITACAO, s["hotel"], s["nome"],
                                       f"pedido de {s['carimbo']} · {s['email']}", agente="Robô") for s in novas[:30]]
            if len(novas) > 30:
                linhas.append(atividade.linha(atividade.NOVA_SOLICITACAO, detalhe=f"+{len(novas) - 30} pedidos novos", agente="Robô"))
        self.chaves_vistas = set(chaves)
        if rede_pcs.ABA_COMANDOS in lidas:
            self.comandos_linhas = lidas[rede_pcs.ABA_COMANDOS]   # para o painel de controle do Mail Analytics
        for id_c, comando, por in rede_pcs.pendentes(lidas.get(rede_pcs.ABA_COMANDOS, []), pc):
            if id_c not in self.comandos_em_execucao:
                self.comandos_em_execucao.add(id_c)
                threading.Thread(target=self._executar_comando, args=(id_c, comando, por), daemon=True).start()
        if self.cfg.get("painel", {}).get("atualizar_sozinho", True) and time.monotonic() >= self.proxima_verificacao:
            self.proxima_verificacao = time.monotonic() + VERIFICAR_ATUALIZACAO_MINUTOS * 60
            threading.Thread(target=self._verificar_atualizacao, args=(True,), daemon=True).start()
        atividade.registrar(self.backend, self.central, linhas)
        # Aviso do Windows: PC desligou, Outlook fechou ou conferência parou (principal: todos; os outros: só ele)
        for titulo, texto in self.avisos.mudancas(self.pcs(), pc, e_principal(self.cfg),
                                                  cfg_avisos=self.cfg.get("painel", {}).get("avisos")):
            avisos_windows.mostrar(titulo, texto)
        for titulo, texto in self.avisos.outlook(self.pcs(), pc, e_principal(self.cfg)):   # Outlook parado (26/10/2026)
            avisos_windows.mostrar(titulo, texto)

    def pcs(self):
        return rede_pcs.ler_pcs(self.envio_nf.pcs_linhas)

    def atualizar_atividade(self, forcar=False):
        """Lê a aba Atividade_Robo do Google e guarda na memória. Chamado pelo laço do Painel, NUNCA pelo clique da tela."""
        _, lido = self.atividade_cache
        if not forcar and time.monotonic() - lido < ATIVIDADE_CACHE_SEGUNDOS:
            return
        linhas = self.backend.ler_abas(self.central, [atividade.ABA])[0].get(atividade.ABA, [])
        self.atividade_cache = (linhas, time.monotonic())

    def atividade_resumo(self):
        linhas, _ = self.atividade_cache   # só memória: o clique nunca espera o Google (29/10/2026); quem lê é o laço
        return {"pcs": self.pcs(), "eventos": atividade.ler(linhas, 400), "este_pc": socket.gethostname(),
                "versao": self.versao, "atualizacao": self.atualizacao}

    def _enderecos_rede(self, so_online=True):
        """PC que não respondeu pela rede nos últimos 5 min fica de fora (usuário, 15/10/2026: o e-mail e o histórico
        demoravam porque cada pedido esperava 12 s pelo PC da Clara, que está em outra faixa de rede): usa a cópia."""
        agora, fora = time.monotonic(), getattr(self, "_sem_rede", {})
        return {p["pc"]: p["rede"] for p in self.pcs() if p.get("rede") and (p["online"] or not so_online)
                and p["pc"] != socket.gethostname() and agora - fora.get(p["pc"], -1e9) > SEM_REDE_SEGUNDOS}

    def _anotar_rede(self, respostas):
        fora = self.__dict__.setdefault("_sem_rede", {})
        for pc, r in (respostas or {}).items():
            if "não respondeu pela rede" in str((r or {}).get("erro", "")):
                fora[pc] = time.monotonic()
            elif r and "erro" not in r:
                fora.pop(pc, None)

    # --- chamadas que chegam dos outros PCs (rede_local) ---
    def rede_buscar(self, corpo):
        if sem_outlook(getattr(self, "cfg", {})):   # PC só com o Painel: não tem caixa para pesquisar
            return {"resultados": [], "completo": True, "fonte": "sem_outlook", "pc": socket.gethostname()}
        indice = getattr(self, "indice", None)
        if indice is not None and not corpo.get("vivo") and indice.total():
            r = indice.buscar(corpo.get("q", ""), limite=min(int(corpo.get("limite") or busca_outlook.LIMITE_POR_PC), 200))
            return {"resultados": [{**x, "pc": socket.gethostname()} for x in r], "completo": self.montador.pronto,
                    "fonte": "indice", "pc": socket.gethostname()}
        import pythoncom
        pythoncom.CoInitialize()
        ns = outlook_vivo.aplicativo().GetNamespace("MAPI")
        rapido = bool(corpo.get("so_enviados"))   # só os Itens Enviados, com limite de tempo curto
        r = busca_outlook.buscar(ns, self._caixas_de_hotel(), corpo.get("q", ""), socket.gethostname(),
                                 limite=min(int(corpo.get("limite") or busca_outlook.LIMITE_POR_PC), 200),
                                 tempo_maximo=min(float(corpo.get("tempo") or busca_outlook.TEMPO_MAXIMO), busca_outlook.TEMPO_MAXIMO),
                                 pastas=((5, "enviado"),) if rapido else busca_outlook.PASTAS)
        return {**r, "pc": socket.gethostname()}

    def rede_texto(self, corpo):
        """Texto inteiro de um e-mail das caixas deste PC: do espelho (já lido) ou direto do Outlook."""
        local = espelho_emails.item_local(str(corpo.get("id", ""))) if corpo.get("id") else {}
        if local and "texto" in local:
            return {"texto": local.get("texto", ""), "citado": local.get("citado", ""), "pc": socket.gethostname()}
        if not corpo.get("entry"):
            raise KeyError("e-mail não está mais no espelho deste PC")
        import pythoncom
        pythoncom.CoInitialize()
        ns = outlook_vivo.aplicativo().GetNamespace("MAPI")
        return busca_outlook.abrir(ns, str(corpo["entry"]), self._caixas_de_hotel(), socket.gethostname())

    def rede_anexo(self, corpo):
        """Anexo de um e-mail das caixas deste PC (foto, PDF do hóspede) pra ver no Painel. Só leitura."""
        entry = str(corpo.get("entry") or "") or espelho_emails.item_local(str(corpo.get("id", ""))).get("entry_id", "")
        if not entry:
            raise KeyError("e-mail não está mais no espelho deste PC")
        import pythoncom
        pythoncom.CoInitialize()
        ns = outlook_vivo.aplicativo().GetNamespace("MAPI")
        return {**busca_outlook.ler_anexo(ns, entry, self._caixas_de_hotel(), str(corpo.get("nome", ""))), "pc": socket.gethostname()}

    def rede_enviar(self, corpo):
        """Pedido do robô (PC principal, 15/10/2026): manda o e-mail do formulário da própria caixa do hotel, que
        está neste Outlook, para ela mesma (envio_pc_dono.enviar_aqui)."""
        import pythoncom
        pythoncom.CoInitialize()
        app = outlook_vivo.aplicativo()
        return envio_pc_dono.enviar_aqui(app, app.GetNamespace("MAPI"), corpo, self._caixas_de_hotel())

    def rede_enviar_relatorio(self, corpo):
        """Pedido do PC administrador (26/11/2026): ele não abre Outlook nenhum; o relatório do Mail Analytics sai daqui,
        do Outlook do PC principal (envio_relatorio). Só o principal atende."""
        if not e_principal(self.cfg) or sem_outlook(self.cfg):
            raise PermissionError("só o PC principal envia o relatório do Mail Analytics")
        if not envio_relatorio.conferido(corpo):   # segunda trava (07/12/2026): quem pede sem ter conferido os agentes não envia
            raise PermissionError("Relatório preso: o pedido não traz a conferência dos agentes do Mail Analytics.")
        import pythoncom
        pythoncom.CoInitialize()
        return envio_relatorio.enviar_aqui(outlook_vivo.aplicativo(), corpo, envio_relatorio.destinatarios_permitidos(self.cfg))

    def enviar_relatorio_gerencia(self, corpo, quem):
        """Gerência, "Enviar relatório" (02/12/2026): o relatório (Mail Analytics só lido + Painel) sai pelo Outlook do PC principal, da
        conta do CECOMTUR, pelo mesmo caminho que o notebook administrador já usa (envio_relatorio). Só o administrador pede; a lista de
        destinatários permitidos do PC principal continua valendo. Nada é gravado no Mail Analytics."""
        if getattr(self, "demo", False):
            return {"ok": False, "motivo": "Modo demonstração: nada é enviado."}
        if getattr(self, "so_ver", False):
            return {"ok": False, "motivo": "Modo só leitura: este PC não envia e-mail."}
        validos, ruins = enderecos.ler(corpo.get("para"))
        if ruins or not validos:
            return {"ok": False, "motivo": f"Confira o endereço: “{ruins[0]}” não é um e-mail." if ruins else "Escolha para quem enviar."}
        if len(validos) > envio_relatorio.MAX_DESTINATARIOS:
            return {"ok": False, "motivo": f"No máximo {envio_relatorio.MAX_DESTINATARIOS} destinatários."}
        tipo = str(corpo.get("tipo") or "semana")
        try:   # no envio, lê a planilha do Mail Analytics na hora (a tela guarda a leitura por 30 min)
            relatorio_semana.ler(self.backend, self.cfg.get("mail_analytics_planilha", relatorio_semana.PLANILHA_MAIL_ANALYTICS), forcar=True)
        except Exception as e:
            logger.debug(f"releitura do Mail Analytics antes do envio: {e}")
        rel = self.relatorio_semana(int(corpo.get("deslocamento") or 0), tipo if tipo in ("dia", "mes") else "semana",
                                    "semana" if corpo.get("contra") == "semana" else "anterior")
        faltam = relatorio_semana.agentes_faltando(rel)
        if faltam:   # trava (05/12/2026): sem os 5 agentes não sai, nem pelo botão nem pelo automático
            return {"ok": False, "motivo": f"Relatório preso: falta o Mail Analytics de {', '.join(faltam)}."}
        pedido = {"id": str(corpo.get("_id") or "") or "MA-" + uuid.uuid4().hex[:24], "para": validos, "assunto": rel["texto"].split("\n")[0],
                  "conferido": {"faltam": [], "periodo": rel.get("ini", ""),   # o PC principal só manda com esta conferência (07/12/2026)
                                "agentes": [a for a in relatorio_semana.ABAS if (rel.get("por_agente", {}).get(a) or {}).get("dias")]},
                  "html": (rel.get("html") or {}).get("escuro" if corpo.get("tema") == "escuro" else "claro") or relatorio_semana.html_do_relatorio(rel["texto"]),
                  "conta_de": str((self.cfg.get("gerencia") or {}).get("conta_remetente", ""))}
        permitidos = envio_relatorio.destinatarios_permitidos(self.cfg)
        try:
            if e_principal(self.cfg) and not sem_outlook(self.cfg):
                import pythoncom
                pythoncom.CoInitialize()
                r = envio_relatorio.enviar_aqui(outlook_vivo.aplicativo(), pedido, permitidos)
            else:
                principal = next((p for p in self.pcs() if p.get("papel") == "principal" and p.get("online") and p.get("rede")), None)
                if not principal or not getattr(self, "segredo", None):
                    return {"ok": False, "motivo": "O PC principal não está ligado ou não responde pela rede: o relatório sai do Outlook dele."}
                r = rede_local.perguntar(self.segredo, principal["rede"], "enviar_relatorio", pedido, tempo=90)
        except PermissionError as e:
            return {"ok": False, "motivo": str(e)}
        except urllib.error.HTTPError as e:
            try:
                motivo = str(json.loads(e.read().decode("utf-8")).get("erro", ""))
            except (ValueError, OSError):
                motivo = ""
            return {"ok": False, "motivo": motivo or f"O PC principal recusou (código {e.code}). Confira a lista de destinatários permitidos dele."}
        except Exception as e:
            logger.warning(f"⚠️ Relatório da Gerência não saiu: {str(e)[:120]}")
            return {"ok": False, "motivo": f"Não consegui enviar: {str(e)[:150]}"}
        if r.get("erro"):
            return {"ok": False, "motivo": str(r["erro"])[:200]}
        logger.info(f"📤 Relatório da Gerência ({rel['texto'].splitlines()[0]}) enviado por {quem}: {len(validos)} destinatário(s), pela conta {r.get('conta', '?')}")
        return {"ok": True, "pc": r.get("pc", ""), "conta": r.get("conta", ""), "para": len(validos), "ja_estava": bool(r.get("ja_estava"))}

    def relatorio_do_dia_para_envio(self):
        """O relatório de ontem com a planilha do Mail Analytics lida na hora (para o envio automático decidir)."""
        try:
            relatorio_semana.ler(self.backend, self.cfg.get("mail_analytics_planilha", relatorio_semana.PLANILHA_MAIL_ANALYTICS), forcar=True)
        except Exception as e:
            logger.debug(f"releitura do Mail Analytics: {e}")
        return self.relatorio_semana(1, "dia", "semana")

    def rede_desligar_consolidado(self, _corpo):
        """O notebook administrador pede (26/11/2026): desliga a tarefa do consolidado do Mail Analytics deste PC."""
        return envio_relatorio.desligar_consolidado_aqui()

    def rede_atualizar_mail_analytics(self, _corpo):
        """O notebook administrador pede (06/12/2026): traz o código novo do Mail Analytics deste PC (git pull fixo)."""
        from painel import mail_analytics_pc
        return mail_analytics_pc.atualizar_aqui()

    def rede_conferir_envio(self, corpo):
        import pythoncom
        pythoncom.CoInitialize()
        return envio_pc_dono.conferir_aqui(outlook_vivo.aplicativo().GetNamespace("MAPI"), corpo, self._caixas_de_hotel())

    def rede_enviar_receber(self, _corpo):
        """Outro PC (ou este Painel) pede o Enviar/Receber deste Outlook (27/10/2026): roda e espera acabar."""
        if not outlook_vivo.pode_usar():
            return {"erro": "Outlook fechado neste PC"}
        import pythoncom
        pythoncom.CoInitialize()
        r = enviar_receber.rodar_aqui(outlook_vivo.aplicativo().GetNamespace("MAPI"))
        self.versao_tela += 1
        return r

    def rede_caixas(self, _corpo):
        """Outro PC (ou este Painel) pergunta quais caixas daqui têm e-mail preso (27/10/2026)."""
        return {"pc": socket.gethostname(), "caixas": list(getattr(self, "caixas_presas", []) or [])}

    def rede_reiniciar_outlook(self, _corpo):
        """Fecha à força e abre de novo o Outlook DESTE PC (27/10/2026: o que o João fazia à mão quando parava de enviar)."""
        import pythoncom
        pythoncom.CoInitialize()
        r = outlook_vivo.reiniciar()
        self.versao_tela += 1
        return r

    # --- tela de emissão de NFS-e (12/12/2026): ver painel/nfse_ponte.py ---
    def nfse_servir(self, metodo, caminho, corpo, cabecalhos, quem):
        """Pedido da página "Notas fiscais" para a tela de emissão. -> (status, tipo, bytes). Quem chama já conferiu que `quem` é o
        administrador neste PC. No Servidor RA vai direto à tela; no PC do João, pergunta ao Painel do Servidor RA pela rede."""
        c = nfse_ponte.configuracao(self.cfg)
        if not c:
            return nfse_ponte.resposta_de({"erro": "A tela de emissão não está configurada neste Painel."})
        if nfse_ponte.hospeda_aqui(self.cfg):
            return nfse_ponte.resposta_de(nfse_ponte.encaminhar_local(c["porta"], metodo, caminho, corpo, cabecalhos))
        host = next((p for p in self.pcs() if str(p.get("pc", "")).upper() == c["servidor_pc"] and p.get("rede")), None)
        if not host or not getattr(self, "segredo", None):
            return nfse_ponte.resposta_de({"erro": "O Servidor RA não está ligado ou não responde pela rede."})
        pedido = nfse_ponte.montar_pedido(metodo, caminho, corpo, cabecalhos, quem, socket.gethostname())
        try:
            r = rede_local.perguntar(self.segredo, host["rede"], "nfse", pedido, tempo=nfse_ponte.TEMPO_LOCAL + 20)
        except urllib.error.HTTPError as e:
            try:
                motivo = str(json.loads(e.read().decode("utf-8")).get("erro", ""))
            except (ValueError, OSError):
                motivo = ""
            return nfse_ponte.resposta_de({"erro": motivo or f"O Servidor RA recusou o pedido (código {e.code})."})
        except Exception as e:
            logger.warning(f"⚠️ Tela de emissão: o Servidor RA não respondeu ({type(e).__name__})")
            return nfse_ponte.resposta_de({"erro": "O Servidor RA não respondeu pela rede."})
        return nfse_ponte.resposta_de(r)

    def rede_nfse(self, corpo):
        """No Servidor RA: pedido do Painel do João para a tela de emissão (só ele, só de um PC de administrador)."""
        if not nfse_ponte.hospeda_aqui(self.cfg):
            raise PermissionError("este PC não hospeda a tela de emissão de NFS-e")
        if getattr(self, "demo", False) or getattr(self, "so_ver", False):
            raise PermissionError("modo demonstração ou casa: sem emissão de nota")
        quem, pc = corpo.get("quem"), corpo.get("pc")
        if not nfse_ponte.pedido_permitido(self.cfg, quem, pc, self.pcs()):
            raise PermissionError("a tela de emissão é só do administrador, no PC dele")
        dados = nfse_ponte.corpo_do_pedido(corpo)
        if dados is None:
            raise PermissionError("pedido inválido")
        if corpo.get("metodo") == "POST":
            logger.info(f"🧾 Tela de emissão: {corpo.get('caminho')} pedido por {quem} ({pc})")
        return nfse_ponte.encaminhar_local(nfse_ponte.configuracao(self.cfg)["porta"], str(corpo.get("metodo")),
                                           str(corpo.get("caminho")), dados, corpo.get("cabecalhos"))

    def nfse_ligar_pelo_servidor(self, quem, senha, sair=False, senha2=""):
        """Num PC que não hospeda a tela (Bernardo, Cristian, PC do João): liga ou desliga a tela de emissão NO Servidor RA, que é
        onde ficam o certificado e a senha. A senha vai só dentro do pedido assinado e cifrado, sem log. -> (ok, motivo)."""
        c = nfse_ponte.configuracao(self.cfg)
        if not c or nfse_ponte.hospeda_aqui(self.cfg):
            return False, "Este PC não manda a senha para o Servidor RA."
        host = next((p for p in self.pcs() if str(p.get("pc", "")).upper() == c["servidor_pc"] and p.get("rede")), None)
        if not host or not getattr(self, "segredo", None):
            return False, "O Servidor RA não está ligado ou não responde pela rede."
        pedido = {"quem": quem, "pc": socket.gethostname(), "sair": bool(sair), "senha": "" if sair else str(senha or ""),
                  "senha2": "" if sair else str(senha2 or "")}
        try:
            r = rede_local.perguntar(self.segredo, host["rede"], "nfse_ligar", pedido, tempo=nfse_ponte.PRAZO_PARA_LIGAR + 30)
        except urllib.error.HTTPError as e:
            try:
                motivo = str(json.loads(e.read().decode("utf-8")).get("erro", ""))
            except (ValueError, OSError):
                motivo = ""
            return False, motivo or f"O Servidor RA recusou o pedido (código {e.code})."
        except Exception as e:
            logger.warning(f"⚠️ Tela de emissão: o Servidor RA não respondeu ao ligar ({type(e).__name__})")
            return False, "O Servidor RA não respondeu pela rede."
        return bool((r or {}).get("ok")), str((r or {}).get("motivo") or "")[:300]

    def rede_nfse_ligar(self, corpo):
        """No Servidor RA: pedido de um PC liberado para ligar ou desligar a tela de emissão. Nada da senha vai para o log."""
        if not nfse_ponte.hospeda_aqui(self.cfg):
            raise PermissionError("este PC não hospeda a tela de emissão de NFS-e")
        if getattr(self, "demo", False) or getattr(self, "so_ver", False):
            raise PermissionError("modo demonstração ou casa: sem emissão de nota")
        quem, pc = corpo.get("quem"), corpo.get("pc")
        if not nfse_ponte.pedido_permitido(self.cfg, quem, pc, self.pcs()):
            raise PermissionError("a tela de emissão é só de quem tem permissão, no PC dele")
        if corpo.get("sair"):
            nfse_ponte.desligar()
            logger.info(f"🧾 Tela de emissão desligada por {quem} ({pc})")
            return {"ok": True, "motivo": ""}
        ok, motivo = nfse_ponte.ligar(self.cfg, str(corpo.get("senha") or ""), str(corpo.get("senha2") or ""))
        logger.info(f"🧾 Tela de emissão: ligar pedido por {quem} ({pc}) -> {'ligada' if ok else 'recusada'}")
        return {"ok": ok, "motivo": motivo}

    def rede_ping(self, _corpo):
        return {"pc": socket.gethostname(), "agente": self._agente(), "versao": self.versao}

    def rede_novidade(self, corpo):
        """O robô deste PC (ou o Painel de outro PC, repassando) gravou e-mail/NF novo na Central (21/10/2026): o laço
        relê já. Do robô daqui: repassa aos outros PCs uma vez (o repassado não é repassado de novo)."""
        acordar = self.__dict__.setdefault("acordar", threading.Event())
        if str((corpo or {}).get("o_que", "")) == "formulario":   # cópia rápida (23/10/2026): relê as abas dos hotéis já
            self.hoteis_lidos_em = -1e9
        acordar.set()
        if not (corpo or {}).get("repassado"):
            threading.Thread(target=self._repassar_novidade, args=(dict(corpo or {}),), daemon=True).start()
        return {"ok": True}

    def _repassar_novidade(self, corpo):
        enderecos = self._enderecos_rede()
        if not enderecos or not getattr(self, "segredo", None):
            return
        self._anotar_rede(rede_local.perguntar_a_todos(self.segredo, enderecos, "novidade",
                                                       {"o_que": str(corpo.get("o_que", ""))[:20], "repassado": True},
                                                       tempo=5))

    def rede_envio_nf(self, corpo):
        """Envio direto (21/10/2026): outro PC gravou um pedido para a caixa que está aqui e avisa na hora."""
        return self.envio_nf.receber_pela_rede(corpo)
