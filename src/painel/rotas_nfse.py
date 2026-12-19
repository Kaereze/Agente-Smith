"""Rotas POST /api/nfse/* que só leem dados e respondem JSON (saiu de app_servidor.criar_handler).

Ficaram no servidor as rotas que mexem em cookie ou ligam/desligam a tela de emissão (/api/nfse/sessao, entrar, sair).
Todas daqui são só do administrador, no PC dele (`ctx.pode_nfse()`). `tratar` devolve a resposta (dict, ou (dict, código)) ou None
quando o caminho não é de nenhuma destas rotas."""
import time

from config import PASTA_ESTADO
from painel import nfse_fornecedor, nfse_pendentes, nfse_ponte, nfse_solicitacoes

_SO_ADMIN = {"ok": False, "motivo": "A tela de emissão é só do administrador, no PC dele."}
_CAIXAS_LENDO = {"ok": False, "motivo": "O Painel ainda está lendo as caixas de e-mail. Tente de novo em instantes."}


def _pendentes(ctx, corpo):
    estado, cfg = ctx.estado, ctx.cfg
    if (cfg.get("nfse") or {}).get("pendentes_fonte") == "planilha":   # modo antigo: tudo da planilha, sem olhar a caixa
        dias = nfse_pendentes.configuracao(cfg)[1]
        return {"ok": True, "pendentes": nfse_pendentes.montar(estado.fila(dias), cfg), "dias": dias}
    todos = estado.lista_correio().get("emails", [])
    if not todos:   # o Painel acabou de ligar e ainda não leu as caixas: lista vazia agora enganaria ("nada pendente")
        return _CAIXAS_LENDO
    fila = estado.fila(60)
    outros = nfse_pendentes.outros_hoteis(corpo.get("hoteis"), estado._caixas_de_hotel()) if corpo.get("hoteis") else []
    return {"ok": True, **nfse_pendentes.juntar_hoteis(nfse_pendentes.montar_da_caixa(todos, fila, cfg), todos, fila, cfg, outros)}


def _solicitacoes(ctx, corpo):
    estado, cfg = ctx.estado, ctx.cfg
    todos = estado.lista_correio().get("emails", [])
    if not todos:
        return _CAIXAS_LENDO
    texto = lambda i, pc: estado.texto_email(i, pc)   # noqa: E731
    outros = nfse_pendentes.outros_hoteis(corpo.get("hoteis"), estado._caixas_de_hotel()) if corpo.get("hoteis") else []
    return {"ok": True, **nfse_solicitacoes.juntar_hoteis(nfse_solicitacoes.ler(todos, cfg, texto), todos, cfg, texto, outros)}


def _do_email(ctx, corpo):   # botão "Emitir nota" do e-mail aberto: lê o que está escrito no texto dele
    return {"ok": True, "dados": nfse_solicitacoes.extrair(str(corpo.get("assunto") or ""), str(corpo.get("texto") or ""),
                                                           str(corpo.get("ano") or "")[:4], str(corpo.get("remetente") or ""))}


def _nota_fornecedor(ctx, corpo):   # nota da Decolar/Hotelbeds: o valor escrito na descrição dela
    return nfse_fornecedor.ler_pdf(corpo["b64"]) if corpo.get("b64") else nfse_fornecedor.ler_texto(corpo.get("texto"))


def _abrir_pdf(ctx, corpo):   # a janela do Painel não abre outra janela: o Windows abre o PDF da nota
    ok, motivo = nfse_ponte.abrir_pdf(ctx.cfg, str(corpo.get("chave") or ""), pasta_estado=PASTA_ESTADO)
    return {"ok": ok, "motivo": motivo}


def _conversas(ctx, corpo):   # aba Enviar: em qual conversa do hóspede a nota vai como resposta
    return {"ok": True, **ctx.estado.conversas_da_nota(corpo, str(corpo.get("email_id") or ""), str(corpo.get("termo") or ""))}


def _envios(ctx, corpo):   # aba Enviar: para quem vai cada nota e o que já foi enviado
    if corpo.get("enviadas"):
        nfse_ponte.marcar_enviada(PASTA_ESTADO, corpo.get("enviadas"), time.strftime("%Y-%m-%dT%H:%M:%S"))
    if corpo.get("falharam"):    # o envio não saiu: a nota volta para a aba Enviar
        nfse_ponte.marcar_enviada(PASTA_ESTADO, corpo.get("falharam"), "")
    achados = nfse_pendentes.emails_informados(ctx.estado.fila(60), ctx.cfg, corpo.get("notas")) if corpo.get("notas") else {}
    return {"ok": True, "envios": nfse_ponte.envios(PASTA_ESTADO), "do_formulario": achados}


def _baixar(ctx, corpo):   # salva o PDF na pasta do agente no Dropbox, com o nome "NF n - TITULAR - ESTADA"
    ok, caminho, motivo = nfse_ponte.salvar_na_pasta(ctx.cfg, PASTA_ESTADO, str(corpo.get("chave") or ""), ctx.agente(),
                                                     ctx.estado.nfse_servir, str(corpo.get("nome") or ""))
    # o arquivo também vai para a área de transferência: Ctrl+V já anexa a nota (pedido do João, 16/12/2026)
    return {"ok": ok, "caminho": caminho, "motivo": motivo, "copiado": bool(ok and nfse_ponte.copiar_arquivo_para_area(caminho))}


def _nome_da_nota(ctx, corpo):
    return {"ok": True, "nome": nfse_ponte.nome_guardado(PASTA_ESTADO, str(corpo.get("chave") or ""))}


def _guardar_nome(ctx, corpo):   # nome do PDF: "NF n - TITULAR - ESTADA"
    ok, nome, motivo = nfse_ponte.guardar_nome(ctx.cfg, PASTA_ESTADO, str(corpo.get("chave") or ""), str(corpo.get("titular") or ""),
                                               str(corpo.get("estada") or ""), corpo.get("envio") if isinstance(corpo.get("envio"), dict) else None)
    return {"ok": ok, "nome": nome, "motivo": motivo}


ROTAS = {
    "/api/nfse/pendentes": _pendentes,          # pedidos do formulário do Cecomtur ainda sem NF (ADR-22)
    "/api/nfse/solicitacoes": _solicitacoes,    # solicitações por e-mail do Cecomtur (não formulário), lidas sob pedido (ADR-25)
    "/api/nfse/do_email": _do_email,
    "/api/nfse/nota_fornecedor": _nota_fornecedor,
    "/api/nfse/abrir_pdf": _abrir_pdf,
    "/api/nfse/conversas": _conversas,
    "/api/nfse/envios": _envios,
    "/api/nfse/baixar": _baixar,
    "/api/nfse/guardar_nome": _guardar_nome,
    "/api/nfse/nome_da_nota": _nome_da_nota,
}


def tratar(ctx, path, corpo):
    """-> a resposta da rota, ou None se `path` não é daqui. Quem não é o administrador no PC dele recebe 403."""
    rota = ROTAS.get(path)
    if rota is None:
        return None
    if not ctx.pode_nfse():
        return dict(_SO_ADMIN), 403
    return rota(ctx, corpo)
