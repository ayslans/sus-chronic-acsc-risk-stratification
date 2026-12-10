"""Teste offline do extrair(): partição, zeros à esquerda, idempotência e período ausente."""

import pandas as pd

from datasus_pipeline import extracao_cronicos as ex


def test_extrair(tmp_path, monkeypatch):
    chamadas = []

    def falso(sistema, uf, ano, mes):
        chamadas.append((ano, mes))
        if mes == 2:
            raise FileNotFoundError("período ausente")
        return pd.DataFrame({"CODMUNRES": ["230440"], "CAUSABAS": ["E119"], "EXTRA": [1]})

    monkeypatch.setattr(ex, "_baixar", falso)
    monkeypatch.setitem(ex.SISTEMAS, "teste", {"mensal": True, "colunas": ["CODMUNRES", "CAUSABAS", "SEXO"]})

    feitos = ex.extrair("teste", "CE", [2023], raiz=tmp_path)
    assert len(feitos) == 11  # fevereiro pulado sem derrubar o resto
    df = pd.read_parquet(ex.particao("teste", "CE", 2023, 1, tmp_path))
    assert list(df.columns) == ["CODMUNRES", "CAUSABAS", "SEXO"]
    assert df.CODMUNRES[0] == "230440" and df.SEXO.isna().all()

    n = len(chamadas)
    ex.extrair("teste", "CE", [2023], raiz=tmp_path)
    assert len(chamadas) == n + 1  # só o mês que faltava é tentado de novo


def test_tabnet_tabela(monkeypatch):
    # entidades HTML contêm ';' (o separador do formato prn) e "-" significa zero
    html = ('<PRE>"Unidade da Federa&ccedil;&atilde;o";"2015";"2016";"Total"\n\n'
            '"23 Cear&aacute;";10;-;10\n"53 Distrito Federal";5;7;12\n"Total";15;7;22\n&</PRE>')
    monkeypatch.setattr(ex, "_tabnet", lambda *a, **k: html)
    df = ex._tabnet_tabela(ex.TABNET["sih"], ["nruf1501.dbf"], ["124"])
    assert df.to_dict("list") == {"uf": ["CE", "DF", "CE", "DF"], "ano": [2015, 2015, 2016, 2016], "valor": [10, 5, 0, 7]}


def test_baixar_le_do_cache(tmp_path, monkeypatch):
    monkeypatch.setenv("PYSUS_CACHEPATH", str(tmp_path))
    assert ex.arquivo_cache("sih-rd", "CE", 2015, 3).name == "RDCE1503.parquet"
    assert ex.arquivo_cache("sim-do", "CE", 2015).name == "DOCE2015.parquet"
    arq = ex.arquivo_cache("sih-rd", "CE", 2015, 3)
    arq.parent.mkdir(parents=True)
    pd.DataFrame({"IDENT": ["1"]}).to_parquet(arq)
    assert ex._baixar("sih-rd", "CE", 2015, 3).IDENT.tolist() == ["1"]  # sem rede
