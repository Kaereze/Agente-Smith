"""As regras da emissão de NFS-e na tela em React (app_react/src/telas/notas/regras.js), rodadas no Node: o que vai para o
projeto de NFS-e, o rascunho da descrição e a conferência dos dados. Dados INVENTADOS. Sem Node, os testes são pulados."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

REGRAS = (Path(__file__).resolve().parents[1] / "app_react" / "src" / "telas" / "notas" / "regras.js").as_uri()
# os campos que o projeto de NFS-e lê (nfse/tela.py, CAMPOS_FORMULARIO) + a referência, que dá nome ao arquivo
CAMPOS = ["apartamentos", "checkin", "checkout", "descricao_manual", "diarias", "referencia", "tomador_bairro", "tomador_cep", "tomador_cmun",
          "tomador_complemento", "tomador_doc", "tomador_logradouro", "tomador_nome", "tomador_numero", "valor_consumo", "valor_despesas",
          "valor_diaria", "valor_estacionamento", "valor_total_diarias"]
RESERVA = {"referencia": "FULANO DE TESTE - 1234", "nome": "Fulano de Teste", "cpf": "11144477735", "checkin": "2026-12-06", "checkout": "2026-12-08",
           "diarias": 2, "apartamentos": 1, "valor_diaria": "143.05", "valor_consumo": "13.80", "valor_estacionamento": "0.00",
           "valor_despesas": "0.00", "valor_total_diarias": "", "valor_total": "299.90", "avisos": [], "conferido": [], "alerta_pagamento": ""}


def _node(codigo):
    if not shutil.which("node"):
        pytest.skip("Node não instalado")
    programa = f"import * as r from '{REGRAS}';\nconst RESERVA = {json.dumps(RESERVA)};\n{codigo}"
    saida = subprocess.run(["node", "--input-type=module", "-e", programa], capture_output=True, text=True, encoding="utf-8", timeout=30)
    assert saida.returncode == 0, saida.stderr
    return json.loads(saida.stdout)


def test_o_que_vai_para_o_projeto_depois_de_ler_a_reserva():
    corpo = _node("console.log(JSON.stringify(r.corpoDaNota(r.daReserva(r.formVazio(), RESERVA))))")
    assert sorted(corpo) == CAMPOS
    assert corpo["tomador_nome"] == "FULANO DE TESTE" and corpo["tomador_doc"] == "111.444.777-35" and corpo["referencia"] == "FULANO DE TESTE - 1234"
    assert (corpo["checkin"], corpo["checkout"], corpo["diarias"], corpo["apartamentos"]) == ("2026-12-06", "2026-12-08", "2", "1")
    assert (corpo["valor_diaria"], corpo["valor_consumo"]) == ("143.05", "13.80")
    assert corpo["valor_estacionamento"] == "" and corpo["valor_despesas"] == ""          # desmarcado: fora da nota
    assert corpo["descricao_manual"] == "" and all(corpo[c] == "" for c in CAMPOS if c.startswith("tomador_c") or c == "tomador_bairro")


def test_dinheiro_e_datas_digitados():
    r = _node('console.log(JSON.stringify([["1.234,56","R$ 13,80","143.05","1.234","12.345.678",""].map(r.numero), Number.isNaN(r.numero("abc")),'
              ' r.isoDe("06/12/2026"), r.isoDe("31/02/2026"), r.isoDe("6/12/26"), r.mascaraData("06122026"), r.dataIncompleta("06/12")]))')
    assert r == [[1234.56, 13.8, 143.05, 1234, 12345678, 0], True, "2026-12-06", "", "", "06/12/2026", True]


def test_sem_diarias_digitadas_vai_automatico_e_as_datas_contam():
    r = _node('const f = { ...r.formVazio(), checkin: "06/12/2026", checkout: "09/12/2026", valor_diaria: "100,00" };'
              'console.log(JSON.stringify([r.corpoDaNota(f).diarias, r.contas(f).n, r.contas(f).total, r.textoDoRascunho(f).split("\\n")]))')
    assert r[:3] == ["auto", 3, 300]
    assert r[3] == ["DATA DE CHECK-IN : 06/12/2026", "DATA DE CHECK-OUT : 09/12/2026", "QUANTIDADE DE DIÁRIAS : 3 VALOR DA DIARIA: R$ 100,00", "VALOR DO CONSUMO:"]


def test_diarias_divididas_com_diferenca_de_centavo_usam_o_total_da_reserva():
    assert _node('console.log(JSON.stringify([r.totalDiarias(172.13, 2, 1, "344.25"), r.totalDiarias(172.13, 2, 1, "300"), r.totalDiarias(172.13, 2, 1, "")]))') == [344.25, 344.26, 344.26]


def test_rascunho_a_mao_ganha_o_cifrao_vale_como_descricao_e_segue_as_caixinhas():
    r = _node('const base = r.daReserva(r.formVazio(), RESERVA);'
              'const g = r.garantirCifrao("VALOR DO CONSUMO: 25,00", 23);'
              'const f = r.doRascunho(base, "DATA DE CHECK-IN : 06/12/2026\\nOBS DO TESTE\\nVALOR DO CONSUMO: R$ 25,00");'
              'const sem = r.aposMudarCampo({ ...f, inc: { ...f.inc, consumo: false } });'
              'const com = r.aposMudarCampo({ ...f, valor_estacionamento: "20,00", inc: { ...f.inc, estacionamento: true } });'
              'console.log(JSON.stringify([g, f.valor_consumo, r.corpoDaNota(f).descricao_manual, sem.rascunho, com.rascunho.split("\\n")]))')
    assert r[0] == {"texto": "VALOR DO CONSUMO: R$ 25,00", "cursor": 26} and r[1] == "25,00"
    assert r[2] == "DATA DE CHECK-IN : 06/12/2026 OBS DO TESTE VALOR DO CONSUMO: R$ 25,00"
    assert "CONSUMO" not in r[3] and "OBS DO TESTE" in r[3] and r[4][-1] == "VALOR DO ESTACIONAMENTO: R$ 20,00"


def test_conferencia_avisa_nota_repetida_envio_sem_resposta_e_total_diferente():
    codigo = ('const f = r.daReserva(r.formVazio(), RESERVA);'
              'const nota = (extra) => ({ n_dps: "7", emitida_em: "2026-12-08T11:00:00-03:00", documento: "111.444.777-35", valor: "1,00", descricao: "", situacao: "emitida", ...extra });'
              'const conf = (historico, form = f) => r.conferencia({ form, leitura: RESERVA, historico, resposta: null, hoje: "2026-12-13" }).map((x) => x.tom + " " + x.texto);'
              'console.log(JSON.stringify([conf([]), conf([nota({ valor: "299,90" })]), conf([nota({ descricao: "DATA DE CHECK-IN : 06/12/2026" })]),'
              ' conf([nota({ situacao: "consultar" })]), conf([nota({ situacao: "cancelada", valor: "299,90" }), nota({ documento: "529.982.247-25", valor: "299,90" })]),'
              ' conf([], { ...f, inc: { ...f.inc, consumo: false } }), conf([], { ...f, checkout: "20/12/2026", diarias: "2" })]))')
    limpa, mesmo_valor, mesmo_checkin, sem_resposta, outras, parte, futura = _node(codigo)
    assert not [x for x in limpa if not x.startswith("ok")] and any("O total bate" in x for x in limpa)
    assert mesmo_valor[0].startswith("grave") and "mesmo valor (DPS 7, de 08/12/2026)" in mesmo_valor[0]
    assert "mesmo check-in" in mesmo_checkin[0] and "sem resposta" in sem_resposta[0]
    assert not [x for x in outras if x.startswith("grave")]                       # cancelada e de outra pessoa não contam
    assert any("só uma parte da reserva: R$ 286,10 de R$ 299,90" in x for x in parte)
    assert any("ainda não terminou" in x for x in futura) and any("as datas dão 14 noite(s)" in x for x in futura)


# DPS de exemplo, como o projeto de NFS-e monta (dados inventados)
XML = ('<DPS xmlns="http://www.sped.fazenda.gov.br/nfse" versao="1.02"><infDPS Id="DPS1"><tpAmb>1</tpAmb><serie>1</serie><nDPS>6</nDPS><dCompet>2026-12-13</dCompet>'
       '<prest><CNPJ>11222333000181</CNPJ><fone>8133334444</fone></prest><toma><CNPJ>11222333000181</CNPJ><xNome>EMPRESA DE EXEMPLO &amp; CIA</xNome>'
       '<end><endNac><cMun>4205407</cMun><CEP>88010530</CEP></endNac><xLgr>RUA EXEMPLO</xLgr><nro>10</nro><xBairro>CENTRO</xBairro></end></toma>'
       '<serv><cServ><cTribNac>090101</cTribNac><cNBS>103031100</cNBS><xDescServ>DIARIA: R$ 250,00 &lt;TESTE&gt;</xDescServ></cServ></serv>'
       '<valores><vServPrest><vServ>538.50</vServ></vServPrest><trib><totTrib><pTotTrib><pTotTribFed>13.45</pTotTribFed><pTotTribEst>0.00</pTotTribEst>'
       '<pTotTribMun>5.00</pTotTribMun></pTotTrib></totTrib></trib></valores></infDPS></DPS>')


def test_a_previa_mostra_o_que_esta_no_xml_que_vai():
    previa = REGRAS.replace("regras.js", "previa.js")
    m = _node(f"const p = await import('{previa}');\nconsole.log(JSON.stringify(p.modeloDaNota({json.dumps(XML)})))")
    assert m["tomador"]["nome"] == "EMPRESA DE EXEMPLO & CIA" and m["tomador"]["doc"] == "11222333000181"
    assert m["tomador"]["endereco"] == {"cep": "88010530", "cmun": "4205407", "rua": "RUA EXEMPLO", "numero": "10", "complemento": "", "bairro": "CENTRO"}
    assert m["descricao"] == "DIARIA: R$ 250,00 <TESTE>" and m["valor"] == 538.5 and m["tributos"] == ["13.45", "0.00", "5.00"]
    assert (m["numero"], m["serie"], m["competencia"], m["prestador"]["doc"]) == ("6", "1", "2026-12-13", "11222333000181")


def test_cnpj_exige_endereco_e_cpf_nao():
    r = _node('const conf = (f) => r.conferencia({ form: f, leitura: null, historico: [], resposta: { problemas: [] }, hoje: "2026-12-13" }).filter((x) => x.tom === "erro").map((x) => x.texto);'
              'const f = { ...r.formVazio(), tomador_nome: "EMPRESA DE EXEMPLO", tomador_doc: "11.222.333/0001-81" };'
              'const cheio = { ...f, tomador_cep: "88010-530", tomador_cmun: "4205407", tomador_logradouro: "RUA EXEMPLO", tomador_numero: "10", tomador_bairro: "CENTRO" };'
              'const repetido = r.conferencia({ form: f, leitura: null, historico: [], resposta: { problemas: [r.ENDERECO_DE_CNPJ] }, hoje: "2026-12-13" }).filter((x) => x.tom === "erro").length;'
              'console.log(JSON.stringify([conf(f), conf(cheio), conf({ ...f, tomador_doc: "111.444.777-35" }), repetido]))')
    assert r[0] == ["Tomador com CNPJ: o endereço é obrigatório (CEP, rua, número e bairro)"]
    assert r[1] == [] and r[2] == [] and r[3] == 1                     # a mesma frase vinda do projeto não aparece duas vezes


def test_estada_forma_a_referencia_e_mudar_um_dado_pede_conferir_de_novo():
    r = _node('const f = r.daReserva(r.formVazio(), { ...RESERVA, estada: "9001" });'
              'const marca = r.marcaDaNota(f);'
              'const vale = (x) => r.marcaDaNota(x) === marca;'
              'console.log(JSON.stringify([f.estada, r.referenciaDe("Fulano de Teste", "9001"), r.referenciaDe("", ""), vale({ ...f }),'
              ' vale({ ...f, tomador_nome: "OUTRO" }), vale({ ...f, checkout: "09/12/2026" }), vale({ ...f, valor_consumo: "1,00" }),'
              ' vale({ ...f, tomador_cep: "88010-530" })]))')
    assert r == ["9001", "FULANO DE TESTE - 9001", "", True, False, False, False, False]


# resposta INVENTADA no formato da BrasilAPI
EMPRESA = {"razao_social": "Empresa  de Exemplo Ltda", "descricao_situacao_cadastral": "BAIXADA", "descricao_tipo_de_logradouro": "RUA", "logradouro": "DAS FLORES", "numero": "SN", "complemento": "SALA   2", "bairro": "CENTRO", "municipio": "FLORIANOPOLIS", "uf": "SC", "cep": "88010530", "codigo_municipio_ibge": 4205407}


def test_cnpj_preenche_nome_e_endereco_da_receita_e_tira_quando_o_documento_muda():
    r = _node(f'const e = r.empresaDaReceita({json.dumps(EMPRESA)});'
              'const f = r.preencherEmpresa({ ...r.formVazio(), tomador_doc: "11.222.333/0001-81", estada: "9001" }, e);'
              'const g = r.tirarEmpresa(f, e);'
              'const avisos = r.conferencia({ form: f, empresa: { doc: "11222333000181", dados: e }, historico: [], hoje: "2026-12-12" });'
              'console.log(JSON.stringify([f.tomador_nome, f.referencia, f.tomador_cep, f.tomador_logradouro, f.tomador_numero,'
              ' f.tomador_complemento, f.tomador_cmun, f.municipio, r.faltaEndereco(f), g.tomador_nome, g.tomador_cep, g.municipio,'
              ' avisos.some((x) => x.texto.includes("BAIXADA"))]))')
    assert r == ["EMPRESA DE EXEMPLO LTDA", "EMPRESA DE EXEMPLO LTDA - 9001", "88010-530", "RUA DAS FLORES", "S/N", "SALA 2",
                 "4205407", "FLORIANOPOLIS / SC", False, "", "", "", True]


def test_diarias_com_centavos_nao_mostram_conta_que_nao_fecha_e_nota_acima_do_pago_avisa():
    r = _node('const f = r.daReserva(r.formVazio(), { ...RESERVA, diarias: 4, checkin: "2026-12-08", checkout: "2026-12-12",'
              ' valor_diaria: "196.17", valor_consumo: "0.00", valor_total_diarias: "784.70", valor_total: "784.70", pagamento: "784.70" });'
              'const c = r.contas(f);'
              'const avisos = (g) => r.conferencia({ form: g, leitura: { valor_total: "784.70", pagamento: "784.70" }, historico: [],'
              ' hoje: "2026-12-12" }).filter((x) => x.texto.includes("passa do pagamento")).length;'
              'console.log(JSON.stringify([c.total, r.detalheDasDiarias(c), r.detalheDasDiarias(r.contas({ ...f, valor_total_diarias: "" })),'
              ' avisos(f), avisos({ ...f, inc: { ...f.inc, consumo: true }, valor_consumo: "10,00" })]))')
    assert r == [784.7, "4 diárias, total da reserva", "4 diárias × R$ 196,17", 0, 1]


def test_previa_da_nfse_sai_da_dps_sem_inventar_o_que_o_governo_cria():
    modulo = REGRAS.replace("regras.js", "previaNota.js")
    dps = ("<DPS><infDPS><tpAmb>1</tpAmb><serie>1</serie><nDPS>12</nDPS><dCompet>2026-12-12</dCompet><finNFSe>0</finNFSe><cLocEmi>4205407</cLocEmi>"
           "<prest><CNPJ>11222333000181</CNPJ><fone>4832220000</fone><regTrib><opSimpNac>1</opSimpNac></regTrib></prest>"
           "<toma><CPF>11144477735</CPF><xNome>HOSPEDE FICTICIO &amp; CIA</xNome></toma>"
           "<serv><cServ><cTribNac>090101</cTribNac><cNBS>103031100</cNBS><xDescServ>HOSPEDAGEM TESTE</xDescServ></cServ></serv>"
           "<valores><vServPrest><vServ>784.70</vServ></vServPrest><trib><tribMun><tribISSQN>1</tribISSQN><tpRetISSQN>1</tpRetISSQN></tribMun>"
           "<totTrib><pTotTrib><pTotTribFed>11.33</pTotTribFed><pTotTribEst>0.00</pTotTribEst><pTotTribMun>5.00</pTotTribMun></pTotTrib></totTrib>"
           "</trib></valores></infDPS></DPS>")
    hotel = {"cnpj": "11222333000181", "nome": "HOTEL EXEMPLO LTDA", "im": "123", "fone": "-", "email": "-", "mun": "Florianópolis / SC",
             "ibge_cep": "42.05407 / 88.000-000", "end": "RUA A, 1, CENTRO", "cod_trib_nac": "090101", "x_trib_nac": "Hospedagem", "aliq_issqn": "2.50"}
    codigo = (f"import {{ notaPrevista }} from '{modulo}';"
              f"const dps = {json.dumps(dps)}, base = {{ municipio: 'Florianópolis / SC' }}, hotel = {json.dumps(hotel)};"
              "const celulas = (n) => Object.fromEntries([...n.identificacao, ...n.blocos.flatMap((b) => b.linhas || [])].flat().map((x) => [x.rotulo, [x.valor, x.tipo]]));"
              "const com = notaPrevista(dps, { ...base, ultima_nota: hotel }), sem = notaPrevista(dps, base),"
              " outro = notaPrevista(dps, { ...base, ultima_nota: { ...hotel, cnpj: '99999999000190' } });"
              "console.log(JSON.stringify([celulas(com), celulas(sem), com.informacoes, outro.comUltimaNota, com.blocos.filter((b) => b.aviso).length]))")
    com, sem, informacoes, do_outro_hotel, avisos = _node(codigo)
    for campo in ("CHAVE DE ACESSO DA NFS-e", "NÚMERO DA NFS-e", "DATA E HORA DA EMISSÃO DA NFS-e"):
        assert com[campo][1] == "depois" and not any(ch.isdigit() for ch in com[campo][0])
    assert com["SITUAÇÃO DA NFS-e"] == ["Ainda não emitida", "alerta"] and com["NÚMERO DA DPS"] == ["12", "previsto"]
    assert com["VALOR DA OPERAÇÃO / SERVIÇO"][0] == "R$ 784,70" and com["VALOR LÍQUIDO DA NFS-e"][0] == "R$ 784,70"
    assert com["ISSQN Apurado"] == ["R$ 19,62", "previsto"] and com["Alíquota Aplicada"] == ["2,50 %", "previsto"]
    assert sem["ISSQN Apurado"][1] == "depois" and sem["BC ISSQN"][1] == "depois" and sem["Endereço"][0] == "-"
    assert com["Código de Tributação Nacional/Municipal"][0] == "09.01.01 / -" and com["Código da NBS"][0] == "1.0303.11.00"
    assert informacoes.endswith("Federais: 11,33 %; Estaduais: 0,00 %; Municipais: 5,00 %;") and do_outro_hotel is False and avisos == 3


def test_avisa_quando_o_projeto_de_nfse_do_pc_ficou_para_tras():
    r = _node('const f = r.daReserva(r.formVazio(), RESERVA);'
              'const c = (base) => r.conferencia({ form: f, leitura: null, historico: [], resposta: null, hoje: "2026-12-13", base }).filter((x) => x.texto === r.PROJETO_ANTIGO).map((x) => x.tom);'
              'console.log(JSON.stringify([c({ perfil: "producao" }), c({ perfil: "producao", ultima_nota: null }), c(undefined)]))')
    assert r == [["grave"], [], []]


# Rondonópolis (nota real nº 147, 15/12/2026): as diárias saem como "DESPESAS DE HOSPEDAGEM: R$ total", sem "VALOR DA DIARIA".
UMA_DIARIA = ('const base = r.daReserva(r.formVazio(), {...RESERVA, checkin: "2026-12-10", checkout: "2026-12-11", diarias: 1,'
              ' valor_diaria: "65.29", valor_consumo: "0.00"});')
DESCRICAO_DA_NOTA_147 = ("DATA DE CHECK-IN : 10/12/2026 DATA DE CHECK-OUT : 11/12/2026 QUANTIDADE DE DIÁRIAS : 1 "
                         "DESPESAS DE HOSPEDAGEM: R$ 65,29")


def test_previa_no_estilo_do_rondonopolis_escreve_a_descricao_da_nota_real_e_os_outros_hoteis_nao_mudam():
    r = _node(UMA_DIARIA + 'const antes = r.descricaoDoRascunho(r.textoDoRascunho(base));'
              'r.definirEstilo(r.ESTILO_DESPESAS);'
              'const depois = r.descricaoDoRascunho(r.textoDoRascunho(base));'
              'r.definirEstilo("");'
              'console.log(JSON.stringify([antes, depois, r.descricaoDoRascunho(r.textoDoRascunho(base))]))')
    assert r[0].endswith("QUANTIDADE DE DIÁRIAS : 1 VALOR DA DIARIA: R$ 65,29") and r[2] == r[0]
    assert r[1] == DESCRICAO_DA_NOTA_147


def test_previa_do_rondonopolis_com_varias_diarias_apartamentos_e_consumo():
    r = _node('r.definirEstilo(r.ESTILO_DESPESAS);'
              'const f = r.daReserva(r.formVazio(), {...RESERVA, diarias: 2, apartamentos: 2, valor_diaria: "65.29", valor_consumo: "10.00"});'
              'console.log(JSON.stringify(r.textoDoRascunho(f).split("\\n")))')
    assert r[2] == "QUANTIDADE DE DIÁRIAS : 2 (2 APT)" and r[3] == "DESPESAS DE HOSPEDAGEM: R$ 261,16"
    assert r[4] == "VALOR DO CONSUMO: R$ 10,00" and "VALOR DA DIARIA" not in " ".join(r)


def test_rascunho_a_mao_no_estilo_do_rondonopolis_segue_o_valor_das_diarias():
    r = _node(UMA_DIARIA + 'r.definirEstilo(r.ESTILO_DESPESAS);'
              'const f = r.doRascunho(base, "DATA DE CHECK-IN : 10/12/2026\\nQUANTIDADE DE DIÁRIAS : 1\\nDESPESAS DE HOSPEDAGEM: R$ 70,00");'
              'const mudou = r.aposMudarCampo({ ...f, valor_total_diarias: "", valor_diaria: "80,00" });'
              'const sem = r.aposMudarCampo({ ...f, inc: { ...f.inc, diarias: false } });'
              'console.log(JSON.stringify([f.valor_diaria, f.inc.diarias, r.contas(f).total, mudou.rascunho.split("\\n"), sem.rascunho.split("\\n")]))')
    assert r[0] == "70,00" and r[1] is True and r[2] == 70
    assert r[3][-1] == "DESPESAS DE HOSPEDAGEM: R$ 80,00" and "VALOR DA DIARIA" not in " ".join(r[3])
    assert not any(l.startswith("DESPESAS DE HOSPEDAGEM") for l in r[4])


def test_copiar_cpf_ou_cnpj_leva_so_os_digitos():
    r = _node("console.log(JSON.stringify(['111.444.777-35', '11.222.333/0001-81', ' 12.ABC.345/01DE-35 ', '', null].map(r.documentoLimpo)))")
    assert r == ["11144477735", "11222333000181", "12ABC34501DE35", "", ""]
