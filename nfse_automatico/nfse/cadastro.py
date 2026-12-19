"""Quais hotéis existem: um arquivo de nota por hotel nesta pasta.

`nota.json` é o Cecomtur. Hotel novo = um arquivo `nota_<id>.json` com "nome_hotel" (e "certificado", o nome do .pfx/.p12
na mesma pasta do principal). Sem "nome_hotel" o arquivo é ignorado, para uma cópia de segurança não virar hotel.
Liberar a NOTA REAL continua sendo outro passo, de propósito: `producao_hoteis.json` (ADR-16).
"""
import json
import re
from pathlib import Path

PASTA = Path(__file__).resolve().parent
PADRAO = "cecomtur"


def ler(arquivo):
    return json.loads(Path(arquivo).read_text(encoding="utf-8"))


def cnpj_e_perfil(arquivo):
    d = ler(arquivo)
    return re.sub(r"\D", "", str(d.get("prestador_cnpj", ""))), str(d.get("perfil", "")).strip().lower()


def nome_do_hotel(id_, arquivo):
    try:
        return str(ler(arquivo).get("nome_hotel") or "").strip() or id_.capitalize()
    except (OSError, ValueError, AttributeError):
        return id_.capitalize()


def arquivos(pasta=PASTA):
    """{id: arquivo} de todos os hotéis, o padrão primeiro."""
    achados = {PADRAO: Path(pasta) / "nota.json"}
    for arquivo in sorted(Path(pasta).glob("nota_*.json")):
        try:
            tem_nome = bool(str(ler(arquivo).get("nome_hotel") or "").strip())
        except (OSError, ValueError, AttributeError):
            continue
        if tem_nome:
            achados[arquivo.stem.removeprefix("nota_")] = arquivo
    return achados


# --- regras por município (nfse/municipios_regras.json) -----------------------------------------------------------------------------------
ARQ_MUNICIPIOS = PASTA / "municipios_regras.json"


def regras_do_municipio(cod_municipio, arquivo=ARQ_MUNICIPIOS):
    """Regras conhecidas do município (código IBGE) ou {} se ele ainda não tem nota real conferida."""
    try:
        return dict(ler(arquivo).get(re.sub(r"\D", "", str(cod_municipio or "")), {}))
    except (OSError, ValueError, AttributeError):
        return {}


def ficha(arquivo, regras=None):
    """A ficha do hotel já com o que o município sabe: só entra o que a ficha NÃO diz (a ficha sempre vale mais)."""
    dados = ler(arquivo)
    regra = regras_do_municipio(dados.get("cod_municipio")) if regras is None else regras
    if "cod_trib_mun" in regra and "cod_trib_mun" not in dados:
        dados["cod_trib_mun"] = regra["cod_trib_mun"]
    return dados


def avisos_da_ficha(dados, regras=None):
    """Conferência da ficha contra o município: [] se bate ou se o município não tem regra. Não bloqueia nada, só avisa."""
    regra = regras_do_municipio(dados.get("cod_municipio")) if regras is None else regras
    if not regra:
        return []
    achados, nome = [], regra.get("nome", "o município")
    if "cod_trib_mun" in regra and str(dados.get("cod_trib_mun", "") or "") != regra["cod_trib_mun"]:
        achados.append(f"código municipal da ficha ({dados.get('cod_trib_mun', '') or 'vazio'}) difere do que as notas de {nome} usam ({regra['cod_trib_mun'] or 'vazio'})")
    if regra.get("im_nas_notas") and not str(dados.get("prestador_im", "") or "").strip():
        achados.append(f"as notas de {nome} levam inscrição municipal e a ficha está sem")
    return achados
