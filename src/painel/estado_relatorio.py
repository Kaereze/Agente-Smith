"""Relatório do dia/semana e as contagens por hora que entram nele (parte do Estado).
Saiu de app_servidor.py em 19/12/2026 (auditoria: arquivo grande demais); os métodos são os mesmos, só mudaram de arquivo."""
import datetime
import time

from painel import contagem_horaria, contagem_painel, email_relatorio, notas_dropbox, relatorio_semana
from sistema.log_util import configurar_logging

logger = configurar_logging("app")
RELER_SE_FALTA_S = 120   # relatório da Gerência faltando um agente: relê o Mail Analytics no máximo a cada 2 min (07/12/2026)


class RelatorioMixin:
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
