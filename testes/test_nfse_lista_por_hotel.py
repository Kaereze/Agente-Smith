"""Lista de pedidos por hotel (organizar.js), rodada no Node: mesma ordem da Caixa de entrada, agente e região de cada hotel. Dados INVENTADOS."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

NOTAS = (Path(__file__).resolve().parents[1] / "app_react" / "src" / "telas" / "notas" / "organizar.js").as_uri()

# Os PCs como o Painel entrega (estado.pcs) e o cadastro (estado.hoteis). O PC desta tela é o "PC-B", do agente Bruno.
ESTADO = {
    "pc": "PC-B",
    "pcs": [
        {"pc": "PC-A", "agente": "Alice", "contas_lista": ["Mar@exemplo.test", "azul@exemplo.test"]},
        {"pc": "PC-C", "agente": "Celso", "contas_lista": ["serra@exemplo.test"]},
        {"pc": "PC-B", "agente": "Bruno", "contas_lista": ["vale@exemplo.test", "bahia@exemplo.test"]},
        {"pc": "PC-CASA", "agente": "Alice", "contas_lista": []},
    ],
    "hoteis": [
        {"hotel": "MAR", "agente": "Alice", "email": "mar@exemplo.test"}, {"hotel": "AZUL", "agente": "Alice", "email": "azul@exemplo.test"},
        {"hotel": "SERRA", "agente": "Celso", "email": "serra@exemplo.test"}, {"hotel": "VALE", "agente": "Bruno", "email": "vale@exemplo.test"},
        {"hotel": "BAHIA", "agente": "Bruno", "email": "bahia@exemplo.test"}, {"hotel": "PRAIA", "agente": "Celso", "email": "praia@exemplo.test"},
    ],
}
HOTEIS = [
    {"id": "mar", "nome": "Mar", "email": "mar@exemplo.test", "municipio": "Natal / RN"},
    {"id": "solto", "nome": "Solto", "email": "", "municipio": "Cidade"},
    {"id": "serra", "nome": "Serra", "email": "serra@exemplo.test", "municipio": "Curitiba / PR"},
    {"id": "praia", "nome": "Praia", "email": "praia@exemplo.test", "municipio": "Vitória / ES"},      # caixa fechada em todos os PCs
    {"id": "azul", "nome": "Azul", "email": "azul@exemplo.test", "municipio": "Recife / PE"},
    {"id": "vale", "nome": "Vale", "email": "VALE@exemplo.test", "municipio": "Florianópolis / SC"},
    {"id": "bahia", "nome": "Hotel Bahia", "email": "bahia@exemplo.test", "municipio": "Salvador / BA"},
]


def _node(expr):
    if not shutil.which("node"):
        pytest.skip("Node não instalado")
    programa = f"""import * as o from '{NOTAS}';
const E = {json.dumps(ESTADO)}, H = {json.dumps(HOTEIS)};
console.log(JSON.stringify({expr}));"""
    saida = subprocess.run(["node", "--input-type=module", "-e", programa], capture_output=True, text=True, encoding="utf-8", timeout=90)
    assert saida.returncode == 0, saida.stderr
    return json.loads(saida.stdout)


def test_regiao_sai_da_uf_do_municipio_de_prestacao():
    assert _node("['Florianópolis / SC', 'Porto Velho / RO', 'Aracaju / SE', 'Rondonópolis / MT', 'São Paulo / SP', 'Cidade', '', null].map(o.regiaoDe)") == [
        "Sul", "Norte", "Nordeste", "Centro-Oeste", "Sudeste", "", "", ""]


def test_todas_as_ufs_tem_regiao():
    ufs = "AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO".split()
    assert all(_node(f"{json.dumps(ufs)}.map((u) => o.regiaoDe('X / ' + u))"))


def test_ordem_igual_a_da_caixa_de_entrada():
    """O PC desta tela primeiro, os outros agentes de A a Z; dentro de cada um, os hotéis de A a Z pelo nome que a Caixa de entrada mostra."""
    ordem = _node("o.hoteisNaOrdem(H, E).map((h) => [h.id, h.agente])")
    assert ordem == [["bahia", "Bruno"], ["vale", "Bruno"], ["azul", "Alice"], ["mar", "Alice"], ["praia", "Celso"], ["serra", "Celso"], ["solto", ""]]


def test_sem_os_dados_dos_pcs_fica_de_a_a_z_e_nada_some():
    assert _node("o.hoteisNaOrdem(H, null).map((h) => h.id)") == ["azul", "bahia", "mar", "praia", "serra", "solto", "vale"]


def test_o_agente_que_ja_vem_no_hotel_vale_quando_o_painel_nao_sabe():
    assert _node("o.hoteisNaOrdem([{id: 'x', nome: 'X', agente: 'Dora'}], E).map((h) => h.agente)") == ["Dora"]


def test_pedidos_por_hotel_na_ordem_e_o_hotel_desconhecido_no_fim():
    grupos = _node("""o.porHotel([{chave: 1, hotel_id: 'mar'}, {chave: 2, hotel_id: 'vale'}, {chave: 3, hotel_id: 'novo', hotel_nome: 'Novo'}, {chave: 4, hotel_id: 'mar'}],
      o.hoteisNaOrdem(H, E)).map((g) => [g.hotel.nome, g.pedidos.map((p) => p.chave)])""")
    assert grupos == [["Vale", [2]], ["Mar", [1, 4]], ["Novo", [3]]]


def test_pedido_sem_marca_de_hotel_e_do_cecomtur():
    assert _node("o.porHotel([{chave: 1}], [{id: 'cecomtur', nome: 'Cecomtur'}]).map((g) => g.hotel.nome)") == ["Cecomtur"]


def test_mostrar_mais_nao_parte_um_hotel_no_meio():
    corte = "o.cortarPorHotel([{pedidos: [1, 2, 3]}, {pedidos: [4, 5]}, {pedidos: [6]}], %s, %s)"
    assert _node(corte % (4, "false")) == {"grupos": [{"pedidos": [1, 2, 3]}, {"pedidos": [4, 5]}], "resta": 1}
    assert _node(corte % (4, "true"))["resta"] == 0
    assert _node(corte % (30, "false"))["resta"] == 0


def test_opcoes_de_agente_e_regiao_com_a_conta_de_pedidos():
    conta = "{vale: {n: 2}, mar: {n: 3}, serra: {n: 1}}"
    assert _node(f"o.opcoesDe('agente', o.hoteisNaOrdem(H, E), {conta})") == [
        ["", "Todos os agentes"], ["Bruno", "Bruno (2)"], ["Alice", "Alice (3)"], ["Celso", "Celso (1)"], ["?", "Sem agente (0)"]]
    assert _node(f"o.opcoesDe('regiao', o.hoteisNaOrdem(H, E), {conta})") == [
        ["", "Todas as regiões"], ["Nordeste", "Nordeste (3)"], ["Sudeste", "Sudeste (0)"], ["Sul", "Sul (3)"], ["?", "Sem região (0)"]]


def test_filtro_de_agente_e_regiao():
    f = "o.hoteisNaOrdem(H, E).filter((h) => o.noFiltro(h, %s)).map((h) => h.id)"
    assert _node(f % "{agente: 'Alice', regiao: ''}") == ["azul", "mar"]
    assert _node(f % "{agente: '', regiao: 'Sul'}") == ["vale", "serra"]
    assert _node(f % "{agente: 'Celso', regiao: 'Sul'}") == ["serra"]
    assert _node(f % "{agente: '?', regiao: ''}") == ["solto"]


def test_o_que_o_hospede_pediu_em_palavras():
    assert _node("o.itensPorExtenso({itens: {diarias: true, consumo: true, estacionamento: true}})") == "Diárias, consumo e estacionamento"
    assert _node("o.itensPorExtenso({itens: {diarias: true}})") == "Diárias"
    assert _node("o.itensPorExtenso({itens: {}, informacoes: 'Só o nome'})") == "Só o nome"   # o que ele escreveu nunca se perde
    assert _node("o.itensPorExtenso({itens: null})") == "Não respondeu"


def test_quando_pediu():
    """O carimbo vem da planilha como está escrito lá (mês/dia ou dia/mês, hora com um ou dois dígitos); o dia certo é o campo "data"."""
    q = "o.quandoPediu({data: '%s', carimbo: '%s'}, '2026-12-22')"
    assert _node(q % ("2026-12-22", "12/22/2026 07:17:00")) == "Hoje, 07:17"
    assert _node(q % ("2026-12-22", "22/12/2026 7:17:00")) == "Hoje, 07:17"
    assert _node(q % ("2026-12-21", "12/21/2026 21:40:10")) == "Ontem, 21:40"
    assert _node(q % ("2026-12-05", "12/5/2026 10:02:00")) == "05/12, 10:02"
    assert _node(q % ("2026-12-22", "2026-12-22 07:17")) == "Hoje, 07:17"          # nota sem formulário e pedido por e-mail
    assert _node(q % ("", "2026-12-21 21:40:10")) == "Ontem, 21:40"
    assert _node(q % ("", "data estranha")) == "data estranha"                       # o que não dá para entender aparece como veio
    assert _node(q % ("", "")) == ""


def test_ordem_dos_pedidos_segue_o_dia_e_a_hora_nao_o_texto_da_planilha():
    """Como texto, "1/2/2027" vem antes de "12/30/2026" e "10:05" antes de "9:30"."""
    pedidos = [{"chave": "c", "data": "2027-01-02", "carimbo": "1/2/2027 9:00:00"}, {"chave": "b", "data": "2026-12-30", "carimbo": "12/30/2026 10:05:00"},
               {"chave": "a", "data": "2026-12-30", "carimbo": "12/30/2026 9:30:00"}]
    assert _node(f"{json.dumps(pedidos)}.sort((a, b) => o.momentoDoPedido(a).localeCompare(o.momentoDoPedido(b))).map((p) => p.chave)") == ["a", "b", "c"]


def test_hospede_da_reserva_so_e_a_mesma_pessoa_quando_nome_e_documento_batem():
    """Sem o documento de quem recebe a nota, o servidor usa o do hóspede da reserva: documento igual, sozinho, não diz que é a mesma pessoa."""
    m = "o.mesmaPessoa({nome: '%s', doc: '%s', titular: '%s', doc_titular: '%s'})"
    assert _node(m % ("Ana Exemplo", "11144477735", "ANA EXEMPLO", "111.444.777-35")) is True
    assert _node(m % ("Ana Exemplo", "11144477735", "", "")) is True                       # não informou outro
    assert _node(m % ("Exemplo Viagens Ltda", "52998224725", "Paulo Teste", "52998224725")) is False   # é o nome que acha a reserva
    assert _node(m % ("Ana Exemplo", "11144477735", "Ana Exemplo", "52998224725")) is False


def test_a_fila_e_uma_conta_so_para_a_lista_e_para_o_numero_da_aba():
    """22/12/2026: a aba de baixo seguia dizendo "Pendentes (14)" com 13 na lista, porque comparava a chave do pedido com a da nota emitida."""
    base = "pendentes: [{chave: 'a', partes: 1}, {chave: 'b', partes: 2}, {chave: 'c', partes: 1}], rascunhos: {}, prontas: {}, duvidosas: []"
    fila = lambda resto: [p["chave"] for p in _node(f"o.naFila({{{base}, {resto}}})")]  # noqa: E731
    assert fila("feitas: [], escondidas: []") == ["a", "b", "c"]
    assert fila("feitas: ['a#0'], escondidas: []") == ["b", "c"]               # emitida: sai na hora
    assert fila("feitas: ['b#0'], escondidas: []") == ["a", "b", "c"]          # dividida em duas: só sai quando as duas saírem
    assert fila("feitas: ['b#0', 'b#1'], escondidas: ['c']") == ["a"]          # descartada também sai
    assert _node("o.naFila({pendentes: null, rascunhos: {}, prontas: {}, duvidosas: [], feitas: [], escondidas: []})") == []


def test_nota_sem_formulario_entra_na_fila_com_o_que_ja_foi_digitado():
    fila = _node("""o.naFila({pendentes: [{chave: 'a', partes: 1}], prontas: {}, duvidosas: [], feitas: [], escondidas: [],
      rascunhos: {'manual:1': {pedido: {chave: 'manual:1', origem: 'manual', partes: 1}, secoes: [{form: {tomador_nome: 'Hóspede de Exemplo', tomador_doc: '11144477735'}}]},
                  'manual:2': {pedido: {chave: 'manual:2', origem: 'manual', partes: 1}, secoes: [{form: {}}]}, a: {secoes: [{form: {}}]}}})""")
    assert [(p["chave"], p.get("nome"), p.get("doc")) for p in fila] == [("manual:1", "Hóspede de Exemplo", "11144477735"), ("manual:2", "Nota sem nome", ""), ("a", None, None)]
