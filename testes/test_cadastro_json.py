"""cadastros/hoteis.json manda no cadastro dos hotéis (30/11/2026). Central de mentira: nada sai deste PC."""
import json
from pathlib import Path

from central import cadastro_json
from config import carregar_config, ler_hoteis_json

RAIZ = Path(__file__).resolve().parents[1]
CFG = {"agentes": {"João": "", "Clara": "", "Cristian": "", "Bernardo": ""}, "nomes_dos_pcs": {"PC-X": "Camila", "PC-S": "Servidor RA"},
       "cadastro_colunas": {"hotel": "A", "email_hotel": "B", "agente": "C"}}
ABA = "Cadastro_Hoteis"


class CentralDeMentira:
    def __init__(self):
        self.escritas, self.novas = [], []

    def escrever(self, central, atualizacoes):
        self.escritas += atualizacoes

    def anexar_linhas(self, central, aba, linhas):
        self.novas += linhas


def _arquivo(tmp_path, hoteis):
    p = tmp_path / "hoteis.json"
    p.write_text(json.dumps({"hoteis": hoteis}, ensure_ascii=False), encoding="utf-8")
    return p


def _rodar(tmp_path, hoteis, central_linhas, backend=None):
    b = backend or CentralDeMentira()
    feito = cadastro_json.sincronizar(b, "CENTRAL", CFG, central_linhas, ABA, caminho=_arquivo(tmp_path, hoteis),
                                      base=tmp_path / "base.json", saida=tmp_path / "rel.json")
    return feito, b, json.loads((tmp_path / "rel.json").read_text(encoding="utf-8"))


CENTRAL = [["Hotel", "E-mail", "Agente"], ["BAHIA", "nf@bahia.com.br", "João"], ["CANADA", "nf@canada.com.br", "Clara"],
           ["GV", "nf@gv.com.br", "Bernardo"]]
V1 = [{"hotel": "BAHIA", "agente": "João", "email": "nf@bahia.com.br"}, {"hotel": "CANADA", "agente": "Clara", "email": "nf@canada.com.br"},
      {"hotel": "GV", "agente": "Bernardo", "email": "nf@gv.com.br"}]


def test_primeira_vez_so_guarda_e_nao_grava_nada(tmp_path):
    feito, b, rel = _rodar(tmp_path, V1 + [{"hotel": "NOVO", "agente": "Clara", "email": ""}], CENTRAL)
    assert not feito and not b.escritas and not b.novas                      # arquivo pode ter nascido de cópia antiga
    assert rel["primeira"] and rel["diferencas"] == ["NOVO está no hoteis.json e não na Central"]


def test_troca_de_agente_hotel_novo_e_hotel_tirado_vao_para_a_central(tmp_path):
    _rodar(tmp_path, V1, CENTRAL)
    v2 = [{"hotel": "BAHIA", "agente": "Cristian", "email": "nf@bahia.com.br"}, {"hotel": "CANADA", "agente": "Clara", "email": "nf@canada.com.br"},
          {"hotel": "ITAPOA", "agente": "Camila", "email": "nf@itapoa.com.br", "apelidos": ["Itapoá"]}]
    feito, b, rel = _rodar(tmp_path, v2, CENTRAL)
    assert feito
    assert ("'Cadastro_Hoteis'!C2", "Cristian") in b.escritas                 # BAHIA é a linha 2: só o agente e o e-mail
    assert [c for c in b.escritas if c[0].endswith("4")] == [("'Cadastro_Hoteis'!A4", ""), ("'Cadastro_Hoteis'!B4", ""), ("'Cadastro_Hoteis'!C4", "")]
    assert b.novas == [["ITAPOA", "nf@itapoa.com.br", "Camila"]]
    assert "BAHIA → Cristian (nf@bahia.com.br)" in rel["mudancas"] and "GV saiu do cadastro" in rel["mudancas"]
    feito, b, _ = _rodar(tmp_path, v2, CENTRAL)                               # de novo, sem mudança no arquivo: nada
    assert not feito and not b.escritas


def test_arquivo_com_problema_nao_aplica_nada(tmp_path):
    _rodar(tmp_path, V1, CENTRAL)
    feito, b, rel = _rodar(tmp_path, V1 + [{"hotel": "X", "agente": "Fulano"}, {"hotel": "bahia", "agente": "João"}], CENTRAL)
    assert not feito and not b.escritas and not b.novas
    assert any("Fulano" in p for p in rel["problemas"]) and any("duas vezes" in p for p in rel["problemas"])


def test_falha_na_central_tenta_de_novo_depois(tmp_path):
    _rodar(tmp_path, V1, CENTRAL)

    class Quebrada(CentralDeMentira):
        def escrever(self, central, atualizacoes):
            raise RuntimeError("sem rede")
    v2 = [dict(V1[0], agente="Clara")] + V1[1:]
    feito, _, rel = _rodar(tmp_path, v2, CENTRAL, Quebrada())
    assert not feito and "tento de novo" in rel["erro"]
    feito, b, _ = _rodar(tmp_path, v2, CENTRAL)                               # a versão não foi guardada: aplica agora
    assert feito and ("'Cadastro_Hoteis'!C2", "Clara") in b.escritas


def test_o_arquivo_do_projeto_esta_valido_e_os_apelidos_chegam_ao_sistema():
    cfg = carregar_config(exigir_chave=False)
    dados = ler_hoteis_json()
    assert len(dados["hoteis"]) >= 80
    assert cadastro_json.validar(dados, cadastro_json.agentes_validos(cfg)) == []
    assert cfg["apelidos_hoteis"].get("CWB") == "NOVO CWB"                    # apelido que veio do hoteis.json
    texto = (RAIZ / "cadastros" / "hoteis.json").read_text(encoding="utf-8")
    assert all(linha.strip().startswith('{"hotel"') for linha in texto.splitlines() if '"agente"' in linha)   # um hotel por linha
