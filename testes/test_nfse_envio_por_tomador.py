"""Envio da nota para o e-mail de cada tomador (secoes.js envioDaNota), rodado no Node. E-mails e nomes INVENTADOS."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

PASTA = Path(__file__).resolve().parents[1] / "app_react" / "src" / "telas" / "notas"
SECOES, REGRAS = (PASTA / "secoes.js").as_uri(), (PASTA / "regras.js").as_uri()
PEDIDO = "{ email: 'ana@exemplo.com', na_caixa: { emails: [{ id: 'mail-1', caixa: 'cecomtur@exemplo.com' }] } }"


def _node(corpo):
    if not shutil.which("node"):
        pytest.skip("Node não instalado")
    programa = f"import * as s from '{SECOES}'; import * as r from '{REGRAS}'; const p = {PEDIDO};\n{corpo}"
    saida = subprocess.run(["node", "--input-type=module", "-e", programa], capture_output=True, text=True, encoding="utf-8", timeout=90)
    assert saida.returncode == 0, saida.stderr
    return json.loads(saida.stdout)


def test_sem_email_proprio_a_nota_vai_para_o_email_do_pedido_e_responde_a_conversa():
    d = _node("console.log(JSON.stringify([s.envioDaNota(p, { envio_email: '' }), s.envioDaNota(p, {}), s.envioDaNota(p, { envio_email: 'ANA@exemplo.com' })]))")
    esperado = {"para": "ana@exemplo.com", "email_id": "mail-1", "conta": "cecomtur@exemplo.com"}
    assert d == [esperado, esperado, esperado]      # o mesmo e-mail (mesmo em maiúsculas) continua na conversa


def test_email_de_outro_tomador_vai_em_e_mail_novo_pela_mesma_caixa():
    d = _node("console.log(JSON.stringify(s.envioDaNota(p, { envio_email: ' Bruno@Modelo.com ' })))")
    assert d == {"para": "bruno@modelo.com", "email_id": "", "conta": "cecomtur@exemplo.com"}      # sem email_id = não responde ao pedido


def test_email_invalido_e_ignorado_e_a_nota_nao_some_para_ninguem():
    d = _node("console.log(JSON.stringify([s.envioDaNota(p, { envio_email: 'bruno@' }), r.emailValido('bruno@'), r.emailValido('a@b.co')]))")
    assert d[0]["para"] == "ana@exemplo.com" and d[1] is False and d[2] is True


def test_email_proprio_nao_entra_no_corpo_da_nota_nem_desmarca_a_conferencia():
    d = _node("const f = { ...r.formVazio(), tomador_nome: 'X', envio_email: 'a@b.co' }; const g = { ...f, envio_email: 'outro@b.co' };"
              "console.log(JSON.stringify([JSON.stringify(r.corpoDaNota(f)).includes('a@b.co'), r.marcaDaNota(f) === r.marcaDaNota(g)]))")
    assert d == [False, True]


def test_outro_tomador_nasce_sem_email_e_a_leitura_do_print_nao_apaga_o_digitado():
    d = _node("const f = r.formVazio(); f.envio_email = 'x@y.co';"
              "const u = { rotulo: 'NF 1', tipo: 'unica', titular: true, form: { ...f, inc: { ...f.inc, estacionamento: true } }, conferido: '', emissao: null, resposta: null, empresa: null };"
              "const [a, b] = s.separarOutroTomador(u); const nasceu = b.form.envio_email; b.form.envio_email = 'bruno@modelo.com';"
              "const e = { secoes: [a, b], secao: 1, form: b.form, conferido: '', emissao: null, resposta: null, empresa: null, pedido: null, leitura: null };"
              "const out = s.aplicarLeitura(e, { nome: 'ANA', cpf: '11144477735', checkin: '2026-12-08', checkout: '2026-12-09', diarias: 1, apartamentos: 1, valor_diaria: '110.00', valor_estacionamento: '20.00', valor_total: '130.00' });"
              "console.log(JSON.stringify([nasceu, a.form.envio_email, out.secoes[1].form.envio_email]))")
    assert d == ["", "x@y.co", "bruno@modelo.com"]      # a NF 2 nasce sem e-mail; a NF 1 mantém o do titular; o digitado sobrevive à leitura
