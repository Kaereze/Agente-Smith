"""Regras por município (nfse/municipios_regras.json): completam a ficha, nunca mandam nela, e as fichas de hoje batem com elas."""
import json

import apoio_nfse  # noqa: F401

from nfse import cadastro


def test_a_ficha_manda_o_municipio_so_completa(tmp_path):
    f = tmp_path / "nota_x.json"
    f.write_text(json.dumps({"nome_hotel": "X", "cod_municipio": "2611606"}), encoding="utf-8")
    assert cadastro.ficha(f)["cod_trib_mun"] == "501"                      # faltava: vem do município
    f.write_text(json.dumps({"nome_hotel": "X", "cod_municipio": "2611606", "cod_trib_mun": ""}), encoding="utf-8")
    assert cadastro.ficha(f)["cod_trib_mun"] == ""                          # a ficha diz vazio: vale a ficha


def test_municipio_sem_regra_nao_muda_nada(tmp_path):
    f = tmp_path / "nota_x.json"
    f.write_text(json.dumps({"nome_hotel": "X", "cod_municipio": "9999999"}), encoding="utf-8")
    assert cadastro.ficha(f) == {"nome_hotel": "X", "cod_municipio": "9999999"}
    assert cadastro.avisos_da_ficha({"cod_municipio": "9999999"}) == []


def test_avisa_quando_a_ficha_destoa_do_municipio():
    ruim = {"cod_municipio": "2611606", "cod_trib_mun": "", "prestador_im": ""}
    assert len(cadastro.avisos_da_ficha(ruim)) == 2
    assert cadastro.avisos_da_ficha({"cod_municipio": "2611606", "cod_trib_mun": "501", "prestador_im": "123"}) == []


def test_todas_as_fichas_de_hoje_batem_com_o_municipio():
    for id_, arquivo in cadastro.arquivos().items():
        if id_ == cadastro.PADRAO:        # nota.json é o piloto de teste (Florianópolis), sem regra
            continue
        ficha = cadastro.ler(arquivo)
        if ficha.get("perfil") == "teste":   # ainda sem nota real conferida; a inscrição municipal só será exigida em janeiro (João, 21/12/2026)
            continue
        assert cadastro.avisos_da_ficha(ficha) == [], id_
