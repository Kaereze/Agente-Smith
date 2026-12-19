"""Cache em disco do último estado do Painel (estado/painel_cache.pkl): depois de reiniciar o PC a janela já abre com dados.
Saiu de app_servidor.py em 19/12/2026 (auditoria: arquivo grande demais). O arquivo, o formato e a frequência são os mesmos;
quem decide QUANDO salvar continua sendo o Estado (salvar_cache / carregar_cache)."""
import datetime
import os
import pickle

import ajustes
from painel.cache_disco import ler_cache_seguro
from sistema import armazem

CAMINHO_CACHE = armazem.caminho("painel_cache.pkl")   # o modo demonstração e o modo casa trocam por outro arquivo (app_servidor.main)
VERSAO_CACHE = 1
MARGEM_CACHE_DIAS = 15   # o cache em disco guarda a janela da tela + esta margem (o histórico inteiro volta na 1ª leitura da Central)
JANELA_PAINEL_DIAS = ajustes.valor("limpeza.painel_janela_dias")


def desde_do_cache():
    """Data (ISO) a partir da qual as solicitações entram no cache: a janela da tela + a margem."""
    return (datetime.date.today() - datetime.timedelta(days=JANELA_PAINEL_DIAS + MARGEM_CACHE_DIAS)).isoformat()


def gravar(solicitacoes, estados, status, atualizado_em, fi, cadastro, abas_hotel):
    """Grava por arquivo temporário + troca (nunca fica um cache pela metade). Levanta OSError se o disco falhar."""
    pacote = {"versao": VERSAO_CACHE, "solicitacoes": solicitacoes, "estados": estados, "status": status,
              "atualizado_em": atualizado_em, "fi": fi, "cadastro": cadastro, "abas_hotel": abas_hotel}
    CAMINHO_CACHE.parent.mkdir(parents=True, exist_ok=True)
    temporario = CAMINHO_CACHE.with_suffix(".tmp")
    temporario.write_bytes(pickle.dumps(pacote, protocol=pickle.HIGHEST_PROTOCOL))
    os.replace(temporario, CAMINHO_CACHE)


def ler():
    """O cache salvo, ou None se não existe, está estragado ou é de outra versão do formato."""
    try:
        c = ler_cache_seguro(CAMINHO_CACHE.read_bytes())
    except (FileNotFoundError, OSError, pickle.UnpicklingError, EOFError, AttributeError, ImportError, ValueError, IndexError, TypeError):
        return None
    return c if c.get("versao") == VERSAO_CACHE else None
