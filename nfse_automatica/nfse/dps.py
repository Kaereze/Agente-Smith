"""Montagem do DPS (Declaração de Prestação de Serviço) e do pedido de cancelamento — RASCUNHO.

ATENÇÃO (P-34): os nomes e a ordem das tags abaixo vêm do que se conhece do leiaute nacional v1.00, mas o XSD OFICIAL
não está no projeto ainda. Por isso:
- `validar_xsd` é OBRIGATÓRIO antes de assinar e enviar (RN-80). `primeiro_teste.py emitir` não funciona sem `--xsd`.
- Se o XSD recusar, o XSD manda: ajuste aqui e registre a diferença no cofre.
- Os campos do que ainda é dúvida de negócio (consumo/estacionamento dentro da nota: P-01/P-24/P-26) NÃO são montados
  aqui: a descrição vem pronta de fora e é conferida por gente.

O XML sai compacto (sem quebra de linha entre tags), com UM namespace só (o da raiz), porque `assinatura.py` depende disso.
"""
import json
import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from xml.sax.saxutils import escape

from . import validacao

NS_NFSE = "http://www.sped.fazenda.gov.br/nfse"
VERSAO_LAYOUT = "1.01"          # esquema da produção restrita de 20/10/2026 (aceita 1.00 e 1.01; o leiaute é o do 1.01)
VER_APLIC = "PAINEL-NFSE-0.1"
TP_AMB = 2                      # produção restrita; a trava confere de novo antes de enviar
# Perfil "producao": DPS no formato da NFS-e real (esquema 1.02 de 08/12/2026), copiado de uma nota emitida pelo portal.
# Só GERA e VALIDA offline: a trava continua barrando o envio (tpAmb 1). Liberar o envio exige ADR (ver CLAUDE.md).
PERFIL_TESTE = "teste"
PERFIL_PRODUCAO = "producao"
VERSAO_LAYOUT_PRODUCAO = "1.02"
TP_AMB_PRODUCAO = 1


class DadosInvalidos(Exception):
    """Lista de problemas em `args[0]`."""


@dataclass
class DadosDPS:
    prestador_cnpj: str
    cod_municipio: str            # IBGE de 7 dígitos (Recife = 2611606)
    serie: str
    n_dps: int
    dh_emi: datetime              # com fuso
    competencia: date
    tomador_doc: str              # CPF ou CNPJ
    tomador_nome: str
    descricao: str
    valor: Decimal
    cod_trib_nac: str = "090101"  # hospedagem
    cod_trib_mun: str = ""        # ex.: "501" nos hotéis de Recife (P-29)
    nbs: str = "103031100"
    op_simp_nac: int = 1          # 1 = não optante, 2 = MEI, 3 = ME/EPP (conferir no XSD)
    reg_esp_trib: int = 0
    aliquota_iss: Decimal = None  # só quando o município/regime pede (hotel do Simples não leva)
    trib_issqn: int = 1
    tp_ret_issqn: int = 1
    prestador_im: str = ""        # inscrição municipal; obrigatória quando o município a registrou no CNC (erro E0116)
    # IBS/CBS (reforma tributária): obrigatório para competência a partir de 01/10/2026 (E0855); só para quem NÃO é do Simples
    # a obrigação já vale em 2026. Hospedagem (item 09.01, NBS 1.0303.11.00): INDOP 030101, cClassTrib 200048 (CST 200).
    # Fonte: Anexo VIII (tabela de correlação) e Anexo C (INDOP). Vazio em c_class_trib = não manda o grupo.
    c_class_trib: str = "200048"
    cst_ibscbs: str = ""          # vazio = 3 primeiros dígitos do cClassTrib (200048 -> 200)
    c_ind_op: str = "030101"
    ind_dest: int = 0             # 0 = o destinatário é o próprio tomador
    p_tot_trib_sn: Decimal = None  # só ME/EPP (opSimpNac = 3): % aproximado de tributos do Simples Nacional
    perfil: str = PERFIL_TESTE     # "teste" (produção restrita, esquema 1.01) ou "producao" (formato da nota real, esquema 1.02)
    prestador_fone: str = ""       # DDD + número (6 a 20 dígitos); a nota real do portal leva
    p_tot_trib_fed: Decimal = None  # perfil producao: % aproximado de tributos federais / estaduais / municipais (Lei 12.741)
    p_tot_trib_est: Decimal = None
    p_tot_trib_mun: Decimal = None
    # Endereço do tomador (opcional; a nota real do Cecomtur não leva). Só entra se `tomador_cep` vier preenchido.
    tomador_cep: str = ""
    tomador_cmun: str = ""         # IBGE de 7 dígitos do município do tomador
    tomador_logradouro: str = ""
    tomador_numero: str = ""       # "S/N" quando não há número
    tomador_complemento: str = ""
    tomador_bairro: str = ""


ARQ_CONTADOR = Path("saida_nfse_teste") / "ultimo_n_dps.txt"   # fora do GitHub; guarda o último número usado (teste)
PRIMEIRO_N_DPS = 910013
# Nota REAL (ADR-14): contador separado, começa em 1 na série do arquivo (aplicativo próprio usa série 0 a 49999).
ARQ_CONTADOR_PRODUCAO = Path("saida_nfse_real") / "ultimo_n_dps.txt"
PRIMEIRO_N_DPS_PRODUCAO = 1


def _contador(perfil):
    if perfil == PERFIL_PRODUCAO:
        return ARQ_CONTADOR_PRODUCAO, PRIMEIRO_N_DPS_PRODUCAO
    return ARQ_CONTADOR, PRIMEIRO_N_DPS


def proximo_n_dps(perfil=PERFIL_TESTE):
    """Próximo número de DPS livre (contador local do perfil). Só avança quando `registrar_n_dps` é chamado após um envio."""
    arquivo, primeiro = _contador(perfil)
    try:
        return int(arquivo.read_text().strip()) + 1
    except (OSError, ValueError):
        return primeiro


def registrar_n_dps(n, perfil=PERFIL_TESTE):
    arquivo, _ = _contador(perfil)
    arquivo.parent.mkdir(exist_ok=True)
    arquivo.write_text(str(int(n)))


def _brl(valor):
    """1234.5 -> '1.234,50' (formato brasileiro, como o portal escreve na descrição)."""
    return f"{validacao.dinheiro(valor):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


ITENS_EXTRAS = (            # (campo do arquivo, texto na descrição). Cada um só entra quando é maior que zero.
    ("valor_consumo", "VALOR DO CONSUMO"),
    ("valor_estacionamento", "VALOR DO ESTACIONAMENTO"),
    ("valor_despesas", "VALOR DAS DESPESAS DE HOSPEDAGEM"),
)


# Rótulo em maiúsculas terminado em ":" e sem nada depois (fim do texto ou outro rótulo): "VALOR DO CONSUMO:" sem valor.
_ROTULO_SEM_VALOR = re.compile(r"([A-ZÀ-Ú][A-ZÀ-Ú \-]*?)\s*:\s*(?=$|[A-ZÀ-Ú][A-ZÀ-Ú \-]*\s*:)")


# "VALOR ...:" seguido de número sem "R$" (todo valor da descrição leva R$).
_VALOR_SEM_CIFRAO = re.compile(r"(VALOR [A-ZÀ-Ú ]+?)\s*:\s*(?!R\$)\d")


def _positivo(v):
    return v is not None and v != "" and validacao.dinheiro(v) > 0


def linhas_hospedagem(checkin, checkout, diarias, valor_diaria, valor_consumo=None, valor_estacionamento=None,
                      valor_despesas=None, apartamentos=1):
    """As linhas da descrição, uma por informação (é o "rascunho" do João; a descrição da nota é a mesma coisa numa linha).
    - Datas só se houver.
    - "QUANTIDADE DE DIÁRIAS : n" sempre que se sabe o número de noites (mesmo se a nota for só do consumo), com
      " (k APT)" quando a reserva tem mais de um apartamento; " VALOR DA DIARIA: R$" só quando as diárias entram na nota.
    - Consumo, estacionamento e despesas só quando maiores que zero, nesta ordem."""
    linhas = []
    if checkin:
        linhas.append(f"DATA DE CHECK-IN : {checkin:%d/%m/%Y}")
    if checkout:
        linhas.append(f"DATA DE CHECK-OUT : {checkout:%d/%m/%Y}")
    if diarias:
        qtd = f"QUANTIDADE DE DIÁRIAS : {int(diarias)}" + (f" ({int(apartamentos)} APT)" if apartamentos and int(apartamentos) > 1 else "")
        if _positivo(valor_diaria):
            qtd += f" VALOR DA DIARIA: R$ {_brl(valor_diaria)}"
        linhas.append(qtd)
    for valor, (_, rotulo) in zip((valor_consumo, valor_estacionamento, valor_despesas), ITENS_EXTRAS):
        if _positivo(valor):
            linhas.append(f"{rotulo}: R$ {_brl(valor)}")
    return linhas


def descricao_hospedagem(checkin, checkout, diarias, valor_diaria, valor_consumo=None, valor_estacionamento=None,
                         valor_despesas=None, apartamentos=1):
    """Texto de hospedagem no mesmo formato do portal (nota real conferida em 10/12/2026):
    'DATA DE CHECK-IN : 08/12/2026 DATA DE CHECK-OUT : 09/12/2026 QUANTIDADE DE DIÁRIAS : 1 VALOR DA DIARIA: R$ 143,05 VALOR DO CONSUMO: R$ 13,80'.
    Tudo é opcional (o hóspede pode pedir só o consumo ou só o estacionamento). Ver `linhas_hospedagem`."""
    return " ".join(linhas_hospedagem(checkin, checkout, diarias, valor_diaria, valor_consumo, valor_estacionamento,
                                      valor_despesas, apartamentos))


def total_das_diarias(diaria, n, aptos, total_reserva=None):
    """Valor das diárias na nota = noites × apartamentos × diária, MAS quando a reserva traz o total de diárias
    (rodapé "DIÁRIAS") e ele difere só por centavos da divisão (ex.: 172,13 + 172,12 = 344,25, e não 2 × 172,13 = 344,26),
    vale o total da reserva (combinado com o João em 10/12/2026). Diferença maior que 1 centavo por noite/apto: ignora."""
    base = validacao.dinheiro(diaria) * n * aptos
    if diaria and validacao.dinheiro(diaria) > 0 and total_reserva not in (None, ""):
        reserva_total = validacao.dinheiro(total_reserva)
        if reserva_total > 0 and abs(reserva_total - base) <= validacao.dinheiro("0.01") * n * aptos:
            return reserva_total
    return base


def _hospedagem_do_json(d):
    """Monta descrição e valor total sozinho a partir de checkin/checkout/diarias/apartamentos/valor_diaria e dos extras
    (valor_consumo, valor_estacionamento, valor_despesas). Tudo opcional, mas a soma tem de passar de zero.
    Diárias = noites; valor das diárias = noites × apartamentos × valor da diária.
    Devolve (descricao, valor) ou None se o arquivo não usa nenhum desses campos (aí valem `descricao` e `valor`)."""
    campos = ("checkin", "checkout", "valor_diaria") + tuple(c for c, _ in ITENS_EXTRAS)
    if not any(d.get(c) not in (None, "") for c in campos):
        return None
    ci = date.fromisoformat(d["checkin"]) if d.get("checkin") else None
    co = date.fromisoformat(d["checkout"]) if d.get("checkout") else None
    zero = validacao.dinheiro("0")
    diaria = validacao.dinheiro(d["valor_diaria"]) if d.get("valor_diaria") not in (None, "") else zero
    if d.get("diarias") not in (None, "", "auto"):
        n = int(d["diarias"])
    elif ci and co:
        n = max((co - ci).days, 0)
    else:
        n = 0
    aptos = int(d["apartamentos"]) if str(d.get("apartamentos") or "").strip() not in ("", "auto") else 1
    if aptos < 1:
        raise ValueError("o número de apartamentos tem de ser 1 ou mais")
    if diaria > 0 and n <= 0:
        raise ValueError("há valor da diária, mas não dá para saber quantas diárias: informe check-in e check-out ou o número de diárias")
    extras = [validacao.dinheiro(d[c]) if d.get(c) not in (None, "") else zero for c, _ in ITENS_EXTRAS]
    if any(v < 0 for v in extras) or diaria < 0:
        raise ValueError("valor negativo não pode")
    valor_diarias = total_das_diarias(diaria, n, aptos, d.get("valor_total_diarias"))
    total = validacao.dinheiro(valor_diarias + sum(extras))
    if total <= 0:
        raise ValueError("a nota está sem valor: preencha diárias, consumo, estacionamento ou despesas")
    return descricao_hospedagem(ci, co, n, diaria, *extras, apartamentos=aptos), total


def _automatico(valor):
    return valor in (None, "", "auto", "AUTO")


def de_json(caminho):
    """Lê o arquivo de dados (nfse/nota.json). `n_dps`, `dh_emi` e `competencia` podem ficar "auto" (ou ausentes):
    o robô usa o próximo número livre e o momento atual."""
    with open(caminho, encoding="utf-8") as f:
        return de_dict(json.load(f))


def de_dict(d):
    """Mesma coisa que `de_json`, a partir de um dicionário já lido (usado pela tela de conferência)."""
    agora = datetime.now().astimezone().replace(microsecond=0) - timedelta(minutes=1)
    hosp = _hospedagem_do_json(d)
    if hosp:
        # Texto escrito à mão no rascunho da tela (ex.: consumo vindo do comprovante) vale no lugar do montado pelos campos;
        # o valor continua sendo a soma dos campos (a tela copia para eles o que foi digitado no rascunho).
        manual = " ".join(str(d.get("descricao_manual") or "").split())
        d = {**d, "descricao": manual or hosp[0], "valor": str(hosp[1])}
    def _pct(chave):
        return validacao.dinheiro(d[chave]) if d.get(chave) not in (None, "") else None
    return DadosDPS(
        prestador_cnpj=d["prestador_cnpj"], cod_municipio=d["cod_municipio"], serie=str(d.get("serie", "1")),
        n_dps=proximo_n_dps(str(d.get("perfil", PERFIL_TESTE) or PERFIL_TESTE).strip().lower()) if _automatico(d.get("n_dps")) else int(d["n_dps"]),
        dh_emi=agora if _automatico(d.get("dh_emi")) else datetime.fromisoformat(d["dh_emi"]),
        competencia=agora.date() if _automatico(d.get("competencia")) else date.fromisoformat(d["competencia"]),
        tomador_doc=str(d.get("tomador_doc", "") or ""), tomador_nome=str(d.get("tomador_nome", "") or ""), descricao=d["descricao"],
        valor=validacao.dinheiro(d["valor"]), cod_trib_nac=d.get("cod_trib_nac", "090101"), cod_trib_mun=d.get("cod_trib_mun", ""),
        nbs=d.get("nbs", "103031100"), op_simp_nac=int(d.get("op_simp_nac", 1)), reg_esp_trib=int(d.get("reg_esp_trib", 0)),
        aliquota_iss=validacao.dinheiro(d["aliquota_iss"]) if d.get("aliquota_iss") not in (None, "") else None,
        prestador_im=str(d.get("prestador_im", "") or "").strip(),
        c_class_trib=str(d.get("c_class_trib", "200048") or "").strip(), cst_ibscbs=str(d.get("cst_ibscbs", "") or "").strip(),
        c_ind_op=str(d.get("c_ind_op", "030101") or "").strip(), ind_dest=int(d.get("ind_dest", 0)),
        p_tot_trib_sn=validacao.dinheiro(d["p_tot_trib_sn"]) if d.get("p_tot_trib_sn") not in (None, "") else None,
        perfil=str(d.get("perfil", PERFIL_TESTE) or PERFIL_TESTE).strip().lower(),
        prestador_fone=validacao.so_alfanum(str(d.get("prestador_fone", "") or "")),
        p_tot_trib_fed=_pct("p_tot_trib_fed"), p_tot_trib_est=_pct("p_tot_trib_est"), p_tot_trib_mun=_pct("p_tot_trib_mun"),
        tomador_cep=validacao.so_alfanum(str(d.get("tomador_cep", "") or "")), tomador_cmun=str(d.get("tomador_cmun", "") or "").strip(),
        tomador_logradouro=str(d.get("tomador_logradouro", "") or "").strip(), tomador_numero=str(d.get("tomador_numero", "") or "").strip(),
        tomador_complemento=str(d.get("tomador_complemento", "") or "").strip(), tomador_bairro=str(d.get("tomador_bairro", "") or "").strip(),
    )


def problemas(d):
    """Conferências antes de montar. Lista vazia = pode seguir. Nunca adivinha: faltou, avisa."""
    erros = []
    producao = d.perfil == PERFIL_PRODUCAO
    if d.perfil not in (PERFIL_TESTE, PERFIL_PRODUCAO):
        erros.append(f"perfil deve ser '{PERFIL_TESTE}' ou '{PERFIL_PRODUCAO}'")
    if producao:
        if d.op_simp_nac == 1 and None in (d.p_tot_trib_fed, d.p_tot_trib_est, d.p_tot_trib_mun):
            erros.append("perfil producao (não optante): informe p_tot_trib_fed, p_tot_trib_est e p_tot_trib_mun")
        if d.prestador_fone and not (d.prestador_fone.isdigit() and 6 <= len(d.prestador_fone) <= 20):
            erros.append("telefone do prestador deve ter de 6 a 20 dígitos (DDD + número)")
    if not validacao.cnpj_valido(d.prestador_cnpj):
        erros.append("CNPJ do prestador inválido")
    if d.prestador_im and not (1 <= len(d.prestador_im) <= 15):
        erros.append("inscrição municipal do prestador deve ter de 1 a 15 caracteres")
    if producao:
        pass                                   # a nota real não leva o grupo IBS/CBS (o governo calcula)
    elif d.c_class_trib:
        if not (d.c_class_trib.isdigit() and len(d.c_class_trib) == 6):
            erros.append("cClassTrib deve ter 6 dígitos")
        if d.cst_ibscbs and not (d.cst_ibscbs.isdigit() and len(d.cst_ibscbs) == 3):
            erros.append("CST do IBS/CBS deve ter 3 dígitos")
        if d.c_ind_op and not (d.c_ind_op.isdigit() and len(d.c_ind_op) == 6):
            erros.append("cIndOp deve ter 6 dígitos")
        if d.competencia < date(2026, 1, 1):
            erros.append("IBS/CBS só pode ser declarado com competência a partir de 01/01/2026 (E0850)")
    elif d.competencia >= date(2026, 10, 1) and d.op_simp_nac != 3:
        erros.append("IBS/CBS é obrigatório com competência a partir de 01/10/2026 (E0855): informe c_class_trib")
    if d.op_simp_nac == 3 and d.p_tot_trib_sn is None:
        erros.append("ME/EPP (opSimpNac 3): informe p_tot_trib_sn (% aproximado de tributos do Simples Nacional)")
    if d.tomador_doc.strip():                  # tomador é opcional (leiaute 0-1): sem documento = tomador não identificado
        ok_doc, tipo = validacao.doc_tomador_valido(d.tomador_doc)
        if not ok_doc:
            erros.append(f"documento do tomador inválido ({tipo})")
        if not d.tomador_nome.strip():
            erros.append("nome do tomador vazio")
    elif d.tomador_nome.strip():
        erros.append("nome do tomador sem documento: informe o CPF/CNPJ ou deixe os dois vazios")
    if d.tomador_cep:
        if not d.tomador_doc.strip():
            erros.append("endereço do tomador sem CPF/CNPJ: informe o documento ou apague o endereço")
        if not (d.tomador_cep.isdigit() and len(d.tomador_cep) == 8):
            erros.append("CEP do tomador deve ter 8 dígitos")
        if not (d.tomador_cmun.isdigit() and len(d.tomador_cmun) == 7):
            erros.append("município do tomador (IBGE) deve ter 7 dígitos")
        for rotulo, valor in (("logradouro", d.tomador_logradouro), ("número", d.tomador_numero), ("bairro", d.tomador_bairro)):
            if not valor:
                erros.append(f"{rotulo} do tomador vazio (use S/N quando não há número)" if rotulo == "número" else f"{rotulo} do tomador vazio")
    if not (d.cod_municipio.isdigit() and len(d.cod_municipio) == 7):
        erros.append("código do município deve ter 7 dígitos")
    if not (15 <= len(d.descricao.strip()) <= 2000):
        erros.append("descrição do serviço fora do tamanho (15 a 2000 letras)")
    for rotulo in _VALOR_SEM_CIFRAO.findall(d.descricao):
        erros.append(f"na descrição, '{rotulo.strip()}:' tem número sem R$: escreva o valor como R$ 0,00")
    for rotulo in _ROTULO_SEM_VALOR.findall(d.descricao):
        erros.append(f"a descrição tem '{rotulo.strip()}:' sem valor: preencha o valor ou apague essa linha do rascunho")
    if d.dh_emi.tzinfo is None:
        erros.append("data/hora de emissão sem fuso horário")
    if d.valor <= 0:
        erros.append("valor deve ser maior que zero")
    if len(d.cod_trib_nac) != 6 or not d.cod_trib_nac.isdigit():
        erros.append("código de tributação nacional deve ter 6 dígitos")
    try:
        validacao.id_dps(d.cod_municipio, d.prestador_cnpj, d.serie, d.n_dps)
    except (ValueError, AssertionError) as erro:
        erros.append(f"Id da DPS: {erro}")
    return erros


def id_da_dps(d):
    return validacao.id_dps(d.cod_municipio, d.prestador_cnpj, d.serie, d.n_dps)


def _tag(nome, valor):
    return f"<{nome}>{escape(str(valor))}</{nome}>"


def _doc(tag_cnpj_cpf_valor):
    limpo = validacao.so_alfanum(tag_cnpj_cpf_valor)
    return _tag("CPF", limpo) if len(limpo) == 11 else _tag("CNPJ", limpo)


def _toma(d):
    """Bloco do tomador: documento + nome (+ endereço nacional, se informado). Vazio = tomador não identificado."""
    if not d.tomador_doc.strip():
        return ""
    end = ""
    if d.tomador_cep:
        end = ("<end><endNac>" + _tag("cMun", d.tomador_cmun) + _tag("CEP", d.tomador_cep) + "</endNac>" + _tag("xLgr", d.tomador_logradouro)
               + _tag("nro", d.tomador_numero) + (_tag("xCpl", d.tomador_complemento) if d.tomador_complemento else "")
               + _tag("xBairro", d.tomador_bairro) + "</end>")
    return "<toma>" + _doc(d.tomador_doc) + _tag("xNome", d.tomador_nome.strip()) + end + "</toma>"


def _tot_trib(d):
    """Total aproximado de tributos (Lei 12.741). Regras E0712/E0713: não optante não manda indTotTrib nem pTotTribSN;
    ME/EPP não manda indTotTrib; MEI não manda pTotTribSN. Para não optante vai vTotTrib (zeros no teste)."""
    if d.perfil == PERFIL_PRODUCAO and d.op_simp_nac == 1:
        return ("<pTotTrib>" + _tag("pTotTribFed", d.p_tot_trib_fed) + _tag("pTotTribEst", d.p_tot_trib_est)
                + _tag("pTotTribMun", d.p_tot_trib_mun) + "</pTotTrib>")
    if d.op_simp_nac == 1:
        zero = validacao.dinheiro("0.00")
        return "<vTotTrib>" + _tag("vTotTribFed", zero) + _tag("vTotTribEst", zero) + _tag("vTotTribMun", zero) + "</vTotTrib>"
    if d.op_simp_nac == 3:
        return _tag("pTotTribSN", d.p_tot_trib_sn)
    return _tag("indTotTrib", 0)


def _ibscbs(d):
    """Grupo IBS/CBS do DPS (vai depois de <valores>). Vazio se não informado. CST = 3 primeiros dígitos do cClassTrib."""
    if not d.c_class_trib or d.perfil == PERFIL_PRODUCAO:
        return ""
    cst = d.cst_ibscbs or d.c_class_trib[:3]
    return ("<IBSCBS>" + (_tag("cIndOp", d.c_ind_op) if d.c_ind_op else "") + _tag("indDest", d.ind_dest)
            + "<valores><trib>" + _tag("CST", cst) + _tag("cClassTrib", d.c_class_trib) + "<gIBSCBS/></trib></valores></IBSCBS>")


def montar_dps(d):
    """XML do DPS SEM assinatura (str). Levanta DadosInvalidos se `problemas` achar algo."""
    achados = problemas(d)
    if achados:
        raise DadosInvalidos(achados)
    id_ = id_da_dps(d)
    if d.perfil == PERFIL_PRODUCAO:
        return _montar_dps_producao(d, id_)
    # Ordem do esquema da produção restrita de 20/10/2026: cServ termina em xDescServ; tribMun termina em pAliq.
    cserv = _tag("cTribNac", d.cod_trib_nac) + (_tag("cTribMun", d.cod_trib_mun) if d.cod_trib_mun else "")
    cserv += (_tag("cNBS", d.nbs) if d.nbs else "") + _tag("xDescServ", d.descricao.strip())
    trib_mun = _tag("tribISSQN", d.trib_issqn) + _tag("tpRetISSQN", d.tp_ret_issqn)
    if d.aliquota_iss is not None:
        trib_mun += _tag("pAliq", d.aliquota_iss)
    inf = (_tag("tpAmb", TP_AMB) + _tag("dhEmi", d.dh_emi.replace(microsecond=0).isoformat()) + _tag("verAplic", VER_APLIC)
           + _tag("serie", int(d.serie)) + _tag("nDPS", d.n_dps) + _tag("dCompet", d.competencia.isoformat()) + _tag("tpEmit", 1)
           + _tag("finNFSe", 0)        # NFS-e regular; obrigatório no esquema da produção restrita de 20/10/2026 (E1235)
           + _tag("cLocEmi", d.cod_municipio)
           + "<prest>" + _doc(d.prestador_cnpj) + (_tag("IM", d.prestador_im) if d.prestador_im else "") + "<regTrib>" + _tag("opSimpNac", d.op_simp_nac) + _tag("regEspTrib", d.reg_esp_trib)
           + "</regTrib></prest>"
           + _toma(d)
           + "<serv><locPrest>" + _tag("cLocPrestacao", d.cod_municipio) + "</locPrest><cServ>" + cserv + "</cServ></serv>"
           + "<valores><vServPrest>" + _tag("vServ", d.valor) + "</vServPrest><trib><tribMun>" + trib_mun + "</tribMun>"
           + "<totTrib>" + _tot_trib(d) + "</totTrib></trib></valores>" + _ibscbs(d))
    return f'<DPS xmlns="{NS_NFSE}" versao="{VERSAO_LAYOUT}"><infDPS Id="{id_}">{inf}</infDPS></DPS>'


def _montar_dps_producao(d, id_):
    """DPS no formato da NFS-e real (esquema 1.02), igual ao do portal: finNFSe após tpEmit, fone no prestador, indDest depois
    do tomador (e não dentro de IBSCBS), cServ = cTribNac, cNBS, xDescServ, pTotTrib no lugar de vTotTrib, sem IBS/CBS.
    Série: o portal usa 70000 (faixa do Emissor Web); aplicativo próprio usa 0 a 49999 (E0010), então vale a `serie` do arquivo."""
    cserv = (_tag("cTribNac", d.cod_trib_nac) + (_tag("cTribMun", d.cod_trib_mun) if d.cod_trib_mun else "")
             + (_tag("cNBS", d.nbs) if d.nbs else "") + _tag("xDescServ", d.descricao.strip()))
    trib_mun = _tag("tribISSQN", d.trib_issqn) + _tag("tpRetISSQN", d.tp_ret_issqn)
    if d.aliquota_iss is not None:
        trib_mun += _tag("pAliq", d.aliquota_iss)
    inf = (_tag("tpAmb", TP_AMB_PRODUCAO) + _tag("dhEmi", d.dh_emi.replace(microsecond=0).isoformat()) + _tag("verAplic", VER_APLIC)
           + _tag("serie", int(d.serie)) + _tag("nDPS", d.n_dps) + _tag("dCompet", d.competencia.isoformat()) + _tag("tpEmit", 1)
           + _tag("finNFSe", 0) + _tag("cLocEmi", d.cod_municipio)
           + "<prest>" + _doc(d.prestador_cnpj) + (_tag("IM", d.prestador_im) if d.prestador_im else "")
           + (_tag("fone", d.prestador_fone) if d.prestador_fone else "")
           + "<regTrib>" + _tag("opSimpNac", d.op_simp_nac) + _tag("regEspTrib", d.reg_esp_trib) + "</regTrib></prest>"
           + _toma(d)
           + _tag("indDest", d.ind_dest)
           + "<serv><locPrest>" + _tag("cLocPrestacao", d.cod_municipio) + "</locPrest><cServ>" + cserv + "</cServ></serv>"
           + "<valores><vServPrest>" + _tag("vServ", d.valor) + "</vServPrest><trib><tribMun>" + trib_mun + "</tribMun>"
           + "<totTrib>" + _tot_trib(d) + "</totTrib></trib></valores>")
    return f'<DPS xmlns="{NS_NFSE}" versao="{VERSAO_LAYOUT_PRODUCAO}"><infDPS Id="{id_}">{inf}</infDPS></DPS>'


def montar_pedido_cancelamento(chave, cnpj_autor, motivo_codigo, motivo_texto, dh_evento, n_pedido=1, ambiente="teste"):
    """XML do pedido de cancelamento (evento 101101), sem assinatura. `ambiente` "producao" = tpAmb 1 e esquema 1.02.

    Motivo: 15 a 255 letras (RN-84). O código do motivo (1, 2…) ainda não foi confirmado: P-21.
    """
    # A chave real tem letras no fim (visto na nota de 10/12/2026); o XSD (TSChaveNFSe) só limita a 50.
    if not (chave.isascii() and chave.isalnum() and len(chave) == 50):
        raise DadosInvalidos(["chave de acesso deve ter 50 letras/números"])
    if not validacao.cnpj_valido(cnpj_autor):
        raise DadosInvalidos(["CNPJ do autor inválido"])
    if not (15 <= len(motivo_texto.strip()) <= 255):
        raise DadosInvalidos(["motivo deve ter de 15 a 255 letras"])
    id_ = f"PRE{chave}101101"
    producao = ambiente == "producao"
    inf = (_tag("tpAmb", TP_AMB_PRODUCAO if producao else TP_AMB) + _tag("verAplic", VER_APLIC)
           + _tag("dhEvento", dh_evento.replace(microsecond=0).isoformat())
           + _tag("CNPJAutor", validacao.so_alfanum(cnpj_autor)) + _tag("chNFSe", chave)
           + "<e101101>" + _tag("xDesc", "Cancelamento de NFS-e") + _tag("cMotivo", motivo_codigo) + _tag("xMotivo", motivo_texto.strip())
           + "</e101101>")
    versao = VERSAO_LAYOUT_PRODUCAO if producao else VERSAO_LAYOUT
    return f'<pedRegEvento xmlns="{NS_NFSE}" versao="{versao}"><infPedReg Id="{id_}">{inf}</infPedReg></pedRegEvento>'


def validar_xsd(xml, caminho_xsd):
    """Valida contra o XSD oficial. Precisa do pacote lxml (pip install lxml). Devolve lista de erros (vazia = válido)."""
    try:
        from lxml import etree
    except ImportError:
        raise RuntimeError("para validar o XSD instale o lxml:  pip install lxml") from None
    esquema = etree.XMLSchema(etree.parse(str(caminho_xsd)))
    documento = etree.fromstring(xml.encode("utf-8"))
    esquema.validate(documento)
    return [f"linha {e.line}: {e.message}" for e in esquema.error_log]
