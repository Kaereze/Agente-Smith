"""Vários hotéis na mesma tela: cada um com o seu arquivo e o certificado escolhido pelo CNPJ. Dados inventados (ADR-05)."""
import io
import json
from pathlib import Path

import pytest
from apoio_nfse import SENHA_TESTE, fabricar_pfx
from test_nfse_tela import BASE, FORM
from test_nfse_tela_emissao import pc  # noqa: F401  (fixture)

from nfse import cadastro, certificado, tela

OUTRO = {"nome_hotel": "Hotel Bahia", "perfil": "teste", "prestador_cnpj": "11444777000161", "cod_municipio": "2927408", "serie": "1",
         "cod_trib_nac": "090101", "cod_trib_mun": "001", "nbs": "103031100", "op_simp_nac": 3, "reg_ap_trib_sn": 1,
         "reg_esp_trib": 0, "p_tot_trib_sn": "2.00", "c_class_trib": "", "n_dps": "auto", "dh_emi": "auto", "competencia": "auto"}


def _servidor(pasta):
    (pasta / "bahia.json").write_text(json.dumps(OUTRO), encoding="utf-8")
    return tela.criar_servidor(0, pasta / "nota.json", raiz=pasta, outros={"bahia": pasta / "bahia.json"})


def test_hotel_do_simples_passa_no_xsd_oficial(pc):  # noqa: F811
    s = _servidor(pc)
    try:
        r = tela.conferir(FORM, tela.arquivo_do_hotel(s, "bahia"))
        assert r["ok"], r
        assert "<opSimpNac>3</opSimpNac><regApTribSN>1</regApTribSN><regEspTrib>0</regEspTrib>" in r["xml"]
        assert "<cTribMun>001</cTribMun>" in r["xml"] and "<pTotTribSN>2.00</pTotTribSN>" in r["xml"]
        assert "IBSCBS" not in r["xml"] and "pAliq" not in r["xml"]
    finally:
        s.server_close()


def test_certificado_de_um_hotel_nunca_assina_a_nota_do_outro(pc):  # noqa: F811
    s = _servidor(pc)
    try:
        tela.ligar_emissao(s, certificado.carregar(str(pc / "hotel.pfx"), SENHA_TESTE))      # só o do hotel padrão
        r = tela.emitir({**FORM, "hotel": "bahia"}, s)
        assert not r["emitida"] and "sem o certificado de Hotel Bahia" in r["relatorio"]
        b = tela.base_completa(s)
        assert {h["id"]: h["emissao"] for h in b["hoteis"]} == {"cecomtur": True, "bahia": False}
        assert tela.emitir({**FORM, "hotel": "inexistente"}, s)["emitida"] is False
    finally:
        s.server_close()


def test_abre_varios_certificados_com_a_mesma_senha_pedida_uma_vez(tmp_path, monkeypatch):
    fabricar_pfx(tmp_path / "a.pfx")
    fabricar_pfx(tmp_path / "b.pfx")
    pedidas = []
    monkeypatch.setattr(tela.primeiro_teste, "ler_senha", lambda do_ambiente=True: pedidas.append(1) or SENHA_TESTE)
    senhas = []
    for nome in ("a.pfx", "b.pfx"):
        tela._abrir_certificado(str(tmp_path / nome), senhas)
    assert len(pedidas) == 1 and BASE


def test_painel_liga_o_segundo_hotel_pelo_arquivo_que_ele_indica(pc):  # noqa: F811
    fabricar_pfx(pc / "outro.pfx", cnpj=OUTRO["prestador_cnpj"])
    (pc / "bahia.json").write_text(json.dumps({**OUTRO, "certificado": "outro.pfx"}), encoding="utf-8")
    s = tela.criar_servidor(0, pc / "nota.json", raiz=pc, outros={"bahia": pc / "bahia.json"})
    try:
        assert [i for i, _ in tela.ligar_outros(s, pc / "hotel.pfx", [SENHA_TESTE])] == ["bahia"]
        assert {h["id"]: h["emissao"] for h in tela.base_completa(s)["hoteis"]}["bahia"]
    finally:
        s.server_close()


def test_segundo_certificado_que_nao_abre_diz_o_motivo(pc):  # noqa: F811
    (pc / "bahia.json").write_text(json.dumps({**OUTRO, "certificado": "nao-existe.pfx"}), encoding="utf-8")
    s = tela.criar_servidor(0, pc / "nota.json", raiz=pc, outros={"bahia": pc / "bahia.json"})
    try:
        assert tela.ligar_outros(s, pc / "hotel.pfx", [SENHA_TESTE]) == []
        motivo = {h["id"]: h["motivo"] for h in tela.base_completa(s)["hoteis"]}["bahia"]
        assert motivo.startswith("nao-existe.pfx") and SENHA_TESTE not in motivo
    finally:
        s.server_close()


def test_o_comando_que_o_painel_usa_entrega_um_arquivo_so(monkeypatch):
    recebido = []
    monkeypatch.setattr(tela, "servir_pelo_painel", lambda porta, pfx, entrada, extras=0: recebido.append(pfx) or 0)
    monkeypatch.setattr(tela.os, "chdir", lambda _: None)
    monkeypatch.setattr("sys.argv", ["tela", "--pelo-painel", "--porta", "0", "--pfx", "hotel.pfx"])
    with pytest.raises(SystemExit) as fim:
        tela.main()
    assert fim.value.code == 0 and recebido == ["hotel.pfx"]


def test_hotel_novo_e_so_um_arquivo(tmp_path):
    (tmp_path / "nota_praia.json").write_text('{"nome_hotel": "Hotel Praia"}', encoding="utf-8")
    (tmp_path / "nota_copia.json").write_text("{}", encoding="utf-8")          # sem nome: não vira hotel
    achados = cadastro.arquivos(tmp_path)
    assert list(achados) == ["cecomtur", "praia"]
    assert cadastro.nome_do_hotel("praia", achados["praia"]) == "Hotel Praia"


def test_acha_o_certificado_do_outro_hotel_mesmo_com_a_outra_extensao_ou_letras_diferentes(pc):  # noqa: F811
    fabricar_pfx(pc / "Outro.P12", cnpj=OUTRO["prestador_cnpj"])                 # a ficha diz "outro.pfx"
    (pc / "bahia.json").write_text(json.dumps({**OUTRO, "certificado": "outro.pfx"}), encoding="utf-8")
    s = tela.criar_servidor(0, pc / "nota.json", raiz=pc, outros={"bahia": pc / "bahia.json"})
    try:
        assert [i for i, _ in tela.ligar_outros(s, pc / "hotel.pfx", [SENHA_TESTE])] == ["bahia"]
        assert tela._achar_certificado(pc, "nao-existe.pfx").name == "nao-existe.pfx"      # sem nada parecido: o nome da ficha
    finally:
        s.server_close()


def test_a_lista_de_hoteis_diz_ate_quando_vale_cada_certificado(pc):  # noqa: F811
    s = _servidor(pc)
    try:
        tela.ligar_emissao(s, certificado.carregar(str(pc / "hotel.pfx"), SENHA_TESTE))      # só o do hotel padrão
        por_id = {h["id"]: h for h in tela.base_completa(s)["hoteis"]}
        ligado, desligado = por_id["cecomtur"], por_id["bahia"]
        assert ligado["certificado_vence_em"] and isinstance(ligado["certificado_dias"], int)
        assert desligado["certificado_vence_em"] == "" and desligado["certificado_dias"] is None
    finally:
        s.server_close()


def test_segunda_senha_abre_o_hotel_cujo_certificado_tem_outra_senha(pc, monkeypatch, capsys):  # noqa: F811
    """Braz (17/12/2026): o certificado dele tem outra senha. A tela recebe uma senha a mais e tenta as duas em cada hotel."""
    fabricar_pfx(pc / "outro.pfx", cnpj=OUTRO["prestador_cnpj"])
    (pc / "bahia.json").write_text(json.dumps({**OUTRO, "certificado": "outro.pfx"}), encoding="utf-8")
    monkeypatch.setattr(tela.cadastro, "arquivos", lambda: {"cecomtur": pc / "nota.json", "bahia": pc / "bahia.json"})
    abrir = tela.certificado.carregar
    SEGUNDA = b"segunda-senha-inventada"

    def carregar(caminho, senha):          # só o outro.pfx "tem" a segunda senha; o principal só abre com a primeira
        if Path(caminho).name == "outro.pfx":
            return abrir(caminho, SENHA_TESTE if senha in (SEGUNDA, SEGUNDA.decode()) else "errada")
        return abrir(caminho, senha)
    monkeypatch.setattr(tela.certificado, "carregar", carregar)
    entrada = io.BytesIO(SENHA_TESTE.encode() + b"\nchave-do-painel\n" + SEGUNDA + b"\n")
    assert tela.servir_pelo_painel(0, str(pc / "hotel.pfx"), entrada, extras=1) == 0
    assert json.loads(capsys.readouterr().out)["ok"] is True
    # sem a segunda senha, o outro hotel fica desligado e o principal liga
    s = tela.criar_servidor(0, pc / "nota.json", raiz=pc, outros={"bahia": pc / "bahia.json"})
    try:
        assert tela.ligar_outros(s, pc / "hotel.pfx", [SENHA_TESTE]) == []
        assert [i for i, _ in tela.ligar_outros(s, pc / "hotel.pfx", [SENHA_TESTE, SEGUNDA.decode()])] == ["bahia"]
    finally:
        s.server_close()


def test_senha_do_hotel_na_hora_de_emitir_liga_so_aquele_certificado(pc, monkeypatch):  # noqa: F811
    """Braz: certificado com outra senha. Na hora de emitir, a senha deste hotel liga o certificado dele sem derrubar a tela."""
    fabricar_pfx(pc / "outro.pfx", cnpj=OUTRO["prestador_cnpj"])
    (pc / "bahia.json").write_text(json.dumps({**OUTRO, "certificado": "outro.pfx"}), encoding="utf-8")
    abrir = tela.certificado.carregar
    monkeypatch.setattr(tela.certificado, "carregar",
                        lambda caminho, senha: abrir(caminho, SENHA_TESTE if senha == "senha-do-hotel-inventada" else "errada"))
    s = tela.criar_servidor(0, pc / "nota.json", raiz=pc, outros={"bahia": pc / "bahia.json"})
    try:
        tela.ligar_emissao(s, abrir(str(pc / "hotel.pfx"), SENHA_TESTE))
        s.pfx_principal = str(pc / "hotel.pfx")
        assert tela.ligar_outros(s, pc / "hotel.pfx", [SENHA_TESTE]) == []
        r = tela.ligar_hotel({"hotel": "bahia", "senha": "senha-errada-inventada"}, s)
        assert r["ok"] is False and "senha-errada-inventada" not in json.dumps(r)
        assert not {h["id"]: h["emissao"] for h in tela.base_completa(s)["hoteis"]}["bahia"]
        assert tela.ligar_hotel({"hotel": "bahia", "senha": "senha-do-hotel-inventada"}, s) == {"ok": True, "motivo": ""}
        assert {h["id"]: h["emissao"] for h in tela.base_completa(s)["hoteis"]} == {"cecomtur": True, "bahia": True}
        assert tela.ligar_hotel({"hotel": "bahia", "senha": "qualquer"}, s)["ok"]          # já ligado: não tenta de novo
        assert tela.ligar_hotel({"hotel": "nao-existe", "senha": "x"}, s) == {"ok": False, "motivo": "Hotel desconhecido."}
        assert not tela.ligar_hotel({"hotel": "bahia", "senha": ""}, s)["ok"]
    finally:
        s.server_close()


def test_senha_do_hotel_errada_tem_limite_por_minuto(pc, monkeypatch):  # noqa: F811
    (pc / "bahia.json").write_text(json.dumps({**OUTRO, "certificado": "nao-existe.pfx"}), encoding="utf-8")
    s = tela.criar_servidor(0, pc / "nota.json", raiz=pc, outros={"bahia": pc / "bahia.json"})
    try:
        s.pfx_principal = str(pc / "hotel.pfx")
        for _ in range(tela.TENTATIVAS_DE_SENHA):
            assert not tela.ligar_hotel({"hotel": "bahia", "senha": "x"}, s)["ok"]
        assert "Muitas senhas erradas" in tela.ligar_hotel({"hotel": "bahia", "senha": "x"}, s)["motivo"]
    finally:
        s.server_close()
