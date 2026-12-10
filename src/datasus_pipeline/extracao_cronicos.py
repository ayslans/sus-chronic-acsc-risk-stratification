"""Extração DATASUS (SIH-RD, SIM-DO via PySUS) e IBGE (população, idosos, malha) para Parquet.

Layout gravado (hive, idempotente: partição existente é pulada):
    data/raw/sih-rd/uf=CE/ano=2023/mes=01/part.parquet
    data/raw/sim-do/uf=CE/ano=2023/part.parquet
    data/raw/ibge/{populacao,idosos}_CE.parquet, malha_CE.geojson

Todas as colunas DATASUS são gravadas como texto, para preservar zeros à esquerda
(município, CID). A raiz é o projeto, ou ART_LL_ROOT se definida.

CLI:  python src/datasus_pipeline/extracao_cronicos.py CE 2015 2023
"""

import argparse
import io
import logging
import os
import re
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(os.environ.get("ART_LL_ROOT", Path(__file__).resolve().parents[2]))
RAW = ROOT / "data" / "raw"

log = logging.getLogger("extracao")

SISTEMAS = {
    "sih-rd": {"mensal": True, "colunas": [
        "DIAG_PRINC", "DT_INTER", "IDADE", "COD_IDADE", "SEXO",
        "MORTE", "VAL_TOT", "DIAS_PERM", "MUNIC_RES",
        "IDENT", "N_AIH", "CNES", "MUNIC_MOV"]},  # auditoria: AIH longa permanência (IDENT=5), hospital
    "sim-do": {"mensal": False, "colunas": [
        "CODMUNRES", "DTOBITO", "CAUSABAS", "IDADE", "SEXO"]},
}

UF_IBGE = {
    "RO": 11, "AC": 12, "AM": 13, "RR": 14, "PA": 15, "AP": 16, "TO": 17,
    "MA": 21, "PI": 22, "CE": 23, "RN": 24, "PB": 25, "PE": 26, "AL": 27, "SE": 28, "BA": 29,
    "MG": 31, "ES": 32, "RJ": 33, "SP": 35, "PR": 41, "SC": 42, "RS": 43,
    "MS": 50, "MT": 51, "GO": 52, "DF": 53,
}

# Censo 2022 (SIDRA 9514), categorias de idade de 60 anos ou mais
_IDADE_60_MAIS = "93095,93096,93097,93098,49108,49109,60040,60041,6653"


def particao(sistema, uf, ano, mes=None, raiz=RAW):
    """Caminho do Parquet de uma partição."""
    base = Path(raiz) / sistema / f"uf={uf}" / f"ano={ano}"
    return (base / f"mes={mes:02d}" if mes else base) / "part.parquet"


def arquivo_cache(sistema, uf, ano, mes=None):
    """Arquivo original (todas as colunas) que o PySUS guarda no cache, ex.: .../sih/RDCE2301.parquet."""
    base = Path(os.environ.get("PYSUS_CACHEPATH", ROOT / "data" / "pysus_cache")) / "downloads" / "ducklake"
    return base / "sih" / f"RD{uf}{ano % 100:02d}{mes:02d}.parquet" if sistema == "sih-rd" else base / "sim" / f"DO{uf}{ano}.parquet"


def _baixar(sistema, uf, ano, mes):
    """Lê o arquivo do cache local se existir; senão, uma chamada ao PySUS (espelho Parquet, source='catalog')."""
    local = arquivo_cache(sistema, uf, ano, mes)
    if local.exists():  # o catálogo do PySUS não reconhece arquivos copiados de outro cache
        return pd.read_parquet(local)
    # cache do PySUS dentro do projeto (data/pysus_cache), reaproveitável; workers paralelos sobrescrevem
    os.environ.setdefault("PYSUS_CACHEPATH", str(ROOT / "data" / "pysus_cache"))
    import pysus  # import tardio: os testes não precisam de rede

    if sistema == "sih-rd":
        return pysus.ftp.sih(state=uf, year=ano, month=mes, group="RD", as_dataframe=True)
    return pysus.ftp.sim(state=uf, year=ano, as_dataframe=True)


def _gravar(df, destino):
    """Escrita atômica: temporário + rename, para nunca deixar partição pela metade."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = destino.with_suffix(".tmp")
    df.to_parquet(tmp, index=False)
    tmp.replace(destino)


def extrair(sistema, uf, anos, raiz=RAW):
    """Baixa as partições que faltam; períodos indisponíveis são registrados e pulados.

    Returns:
        list[Path]: partições presentes ao final.
    """
    cfg = SISTEMAS[sistema]
    presentes = []
    for ano in anos:
        for mes in (range(1, 13) if cfg["mensal"] else [None]):
            destino = particao(sistema, uf, ano, mes, raiz)
            if destino.exists():
                presentes.append(destino)
                continue
            try:
                df = _baixar(sistema, uf, ano, mes)
            except Exception as erro:  # FTP/espelho sem o período: segue adiante
                log.warning("sem dados %s %s %s/%s: %s", sistema, uf, ano, mes, erro)
                continue
            if df is None or len(df) == 0:
                log.warning("vazio %s %s %s/%s", sistema, uf, ano, mes)
                continue
            # reindex: coluna ausente em anos antigos vira nulo em vez de quebrar
            _gravar(df.reindex(columns=cfg["colunas"]).astype("string"), destino)
            presentes.append(destino)
            log.info("ok %s", destino)
    return presentes


def _sidra(caminho):
    """Consulta à API SIDRA do IBGE, devolvendo DataFrame com cabeçalho legível."""
    resp = requests.get(f"https://apisidra.ibge.gov.br/values{caminho}", timeout=180)
    resp.raise_for_status()
    dados = resp.json()
    df = pd.DataFrame(dados[1:])
    df.columns = list(dados[0].values())
    return df


def populacao(uf, raiz=RAW):
    """População municipal por ano: estimativas (SIDRA 6579) + Censo 2022 (SIDRA 4709).

    Anos sem dado (ex.: 2023) são interpolados linearmente entre vizinhos.
    Município com 6 dígitos, como no DATASUS.
    """
    destino = Path(raiz) / "ibge" / f"populacao_{uf}.parquet"
    if destino.exists():
        return pd.read_parquet(destino)
    filtro = f"/n6/in%20n3%20{UF_IBGE[uf]}"
    partes = [_sidra(f"/t/6579{filtro}/v/9324/p/all"), _sidra(f"/t/4709{filtro}/v/93/p/2022")]
    df = pd.concat(partes)[["Município (Código)", "Ano", "Valor"]]
    df.columns = ["mun", "ano", "pop"]
    df = df.assign(mun=df.mun.str[:6], ano=df.ano.astype(int),
                   pop=pd.to_numeric(df["pop"], errors="coerce"))
    largo = df.pivot_table(index="ano", columns="mun", values="pop")
    largo = largo.reindex(range(largo.index.min(), largo.index.max() + 1)).interpolate("index")
    df = largo.stack().rename("pop").reset_index()
    _gravar(df, destino)
    return df


def idosos(uf, raiz=RAW):
    """Proporção de residentes com 60+ anos por município (Censo 2022, SIDRA 9514)."""
    destino = Path(raiz) / "ibge" / f"idosos_{uf}.parquet"
    if destino.exists():
        return pd.read_parquet(destino)
    df = _sidra(f"/t/9514/n6/in%20n3%20{UF_IBGE[uf]}/v/93/p/2022/c2/6794"
                f"/c287/100362,{_IDADE_60_MAIS}/c286/113635")
    df = df.assign(mun=df["Município (Código)"].str[:6],
                   valor=pd.to_numeric(df["Valor"], errors="coerce").fillna(0),
                   total=df["Idade"].eq("Total"))
    tot = df[df.total].groupby("mun").valor.sum()
    velhos = df[~df.total].groupby("mun").valor.sum()
    out = (velhos / tot).rename("pct_60mais").reset_index()
    _gravar(out, destino)
    return out


# Censo por faixa de idade (classificação 287): 2022 = SIDRA 9514, 2010 = SIDRA 1378 (demais classificações no total)
CENSOS_IDADE = {2022: (9514, "/c2/6794", "/c286/113635"), 2010: (1378, "/c2/0", "/c1/0/c455/0")}


def faixa_etaria(inicio):
    """Faixa usada na padronização indireta a partir da idade inicial do grupo."""
    return "00-39" if inicio < 40 else "80+" if inicio >= 80 else f"{inicio // 10 * 10}-{inicio // 10 * 10 + 9}"


def _codigos_idade(tabela):
    """Idades simples ('Menos de 1 ano', 'N ano(s)', '100 anos ou mais') da tabela, por código.

    Os censos agrupam idades de formas diferentes; as idades simples existem nos dois e não se sobrepõem.
    """
    meta = requests.get(f"https://servicodados.ibge.gov.br/api/v3/agregados/{tabela}/metadados", timeout=180).json()
    cats = next(c for c in meta["classificacoes"] if c["id"] == 287)["categorias"]
    idade = lambda nome: (0 if nome == "Menos de 1 ano" else 100 if nome == "100 anos ou mais"
                          else int(m.group(1)) if (m := re.fullmatch(r"(\d+) anos?", nome)) else None)
    return {str(c["id"]): faixa_etaria(i) for c in cats if (i := idade(c["nome"])) is not None}


def pop_idade(uf, raiz=RAW, censo=2022):
    """População por faixa etária e município (Censo 2022 ou 2010), para a padronização indireta por idade."""
    destino = Path(raiz) / "ibge" / f"pop_idade_{uf}{'' if censo == 2022 else f'_{censo}'}.parquet"
    if destino.exists():
        return pd.read_parquet(destino)
    tabela, sexo, resto = CENSOS_IDADE[censo]
    faixa_de = _codigos_idade(tabela)
    df = _sidra(f"/t/{tabela}/n6/in%20n3%20{UF_IBGE[uf]}/v/93/p/{censo}{sexo}"
                f"/c287/{','.join(faixa_de)}{resto}")
    df = df.assign(mun=df["Município (Código)"].str[:6], faixa=df["Idade (Código)"].map(faixa_de),
                   pop=pd.to_numeric(df["Valor"], errors="coerce").fillna(0))
    out = df.groupby(["mun", "faixa"], as_index=False)["pop"].sum()
    _gravar(out, destino)
    return out


def cobertura_ans(raiz=RAW):
    """Beneficiários de planos de assistência médica por município (ANS, dados abertos PDA-047).

    A ANS publica só o retrato mais recente, então a covariável é fixa no tempo.
    """
    destino = Path(raiz) / "ans" / "beneficiarios_mun.parquet"
    if destino.exists():
        return pd.read_parquet(destino)
    url = ("https://dadosabertos.ans.gov.br/FTP/PDA/taxa_de_cobertura_de_planos_de_saude-047/"
           "pda-047-taxa_cobertura.csv")
    for tentativa in range(3):  # o servidor da ANS corta downloads longos com frequência
        try:
            resp = requests.get(url, timeout=600)
            resp.raise_for_status()
            break
        except requests.RequestException:
            if tentativa == 2:
                raise
    df = pd.read_csv(io.BytesIO(resp.content), sep=";", encoding="latin-1",
                     usecols=["PERIODO", "CD_MUNICIPIO", "BENEF_ASSISTENCIA_MEDICA"])
    out = (df.assign(mun=df.CD_MUNICIPIO.astype(str).str.zfill(6))
             .groupby("mun", as_index=False)
             .agg(benef_planos=("BENEF_ASSISTENCIA_MEDICA", "sum"), periodo_ans=("PERIODO", "max")))
    _gravar(out, destino)
    return out


def nomes_municipios(raiz=RAW):
    """Nome, UF e região de todos os municípios (API de localidades do IBGE)."""
    destino = Path(raiz) / "ibge" / "municipios_BR.parquet"
    if destino.exists():
        return pd.read_parquet(destino)
    resp = requests.get("https://servicodados.ibge.gov.br/api/v1/localidades/municipios", timeout=180)
    resp.raise_for_status()
    # regiões imediatas cobrem todos os municípios (microrregião vem nula em alguns)
    ufs = [(m, m["regiao-imediata"]["regiao-intermediaria"]["UF"]) for m in resp.json()]
    out = pd.DataFrame([{"mun": str(m["id"])[:6], "nome": m["nome"], "uf": uf["sigla"],
                         "regiao": uf["regiao"]["nome"]} for m, uf in ufs])
    _gravar(out, destino)
    return out


# TabNet/DATASUS: validação externa por UF de residência × ano. HTTP é recusado pelo servidor; HTTPS funciona com
# um cliente comum. Correspondência exata com os CIDs do estudo (a DPOC do SIH só existe agregada a J40–J43 no TabNet).
TABNET = {
    "sih": {"def": "sih/cnv/nruf.def", "arquivo": "nruf{aa}{mm}.dbf", "coluna": "Ano_processamento",
            "incremento": "Internações", "campo": "SLista_Morb__CID-10",
            "grupos": {"Diabetes": ["Diabetes mellitus"], "Insuficiência cardíaca": ["Insuficiência cardíaca"],
                       "Hipertensão": ["Hipertensão essencial (primária)", "Outras doenças hipertensivas"]}},
    "sim": {"def": "sim/cnv/obt10uf.def", "arquivo": "obtuf{aa}.dbf", "coluna": "Ano_do_Óbito",
            "incremento": "Óbitos_p/Residênc", "campo": "SCategoria_CID-10",
            "grupos": {"Diabetes": ["E10", "E11", "E12", "E13", "E14"], "Insuficiência cardíaca": ["I50"],
                       "Hipertensão": ["I10", "I11", "I12", "I13", "I15"], "DPOC": ["J44"]}},
}


def _tabnet(metodo, url, tentativas=6, **kw):
    """Requisição ao TabNet com repetição: o servidor recusa conexões de forma intermitente."""
    for i in range(tentativas):
        try:
            resp = requests.request(metodo, url, timeout=(15, 300), **kw)
            resp.raise_for_status()
            return resp.content.decode("latin-1")
        except requests.RequestException:
            if i == tentativas - 1:
                raise


def _tabnet_opcoes(definicao, campo):
    """Texto → código das opções de um filtro do formulário (os códigos mudam entre definições)."""
    from html import unescape
    html = _tabnet("GET", f"https://tabnet.datasus.gov.br/cgi/deftohtm.exe?{definicao}")
    sel = re.search(rf'name="?{re.escape(campo)}"?[^>]*>(.*?)</select>', html, re.S | re.I).group(1)
    return {unescape(t).strip(): v for v, t in re.findall(r'value="?([^">]*)"?[^>]*>([^<]*)', sel, re.I)}


def _tabnet_tabela(cfg, arquivos, codigos):
    """Uma consulta: linhas = UF, colunas = ano; devolve formato longo (uf, ano, valor)."""
    from html import unescape
    from urllib.parse import urlencode
    campos = [("Linha", "Unidade_da_Federação"), ("Coluna", cfg["coluna"]), ("Incremento", cfg["incremento"]),
              *[("Arquivos", a) for a in arquivos], *[(cfg["campo"], c) for c in codigos],
              ("formato", "prn"), ("mostre", "Mostra")]
    html = _tabnet("POST", f"https://tabnet.datasus.gov.br/cgi/tabcgi.exe?{cfg['def']}",
                   data=urlencode(campos, encoding="latin-1"),   # nomes de campo com acento
                   headers={"Content-Type": "application/x-www-form-urlencoded"})
    bloco = re.search(r"<PRE>(.*?)</PRE>", html, re.S | re.I)
    if not bloco:
        raise RuntimeError(f"TabNet não devolveu tabela ({cfg['def']})")
    # unescape antes do split: entidades como &ccedil; contêm ';'
    linhas = [unescape(l).replace('"', "").split(";") for l in bloco.group(1).strip().splitlines() if l.strip()]
    tab = pd.DataFrame([l for l in linhas[1:] if re.match(r"^\d{2} ", l[0])],   # "23 Ceará"; sem o Total
                       columns=[c.strip() for c in linhas[0]])
    longo = tab.melt(id_vars=tab.columns[0], var_name="ano", value_name="valor")
    longo = longo[longo.ano.str.fullmatch(r"\d{4}")]
    sigla = {v: k for k, v in UF_IBGE.items()}
    return pd.DataFrame({"uf": longo.iloc[:, 0].str[:2].astype(int).map(sigla).to_numpy(),
                         "ano": longo.ano.astype(int).to_numpy(),
                         "valor": pd.to_numeric(longo.valor.str.strip().replace("-", "0"), errors="coerce").to_numpy()})


def tabnet_residencia(sistema, anos, raiz=RAW):
    """Internações (SIH, AIH tipo 1) ou óbitos (SIM) por UF de residência × ano no TabNet, por condição.

    Fonte oficial e independente do PySUS, usada na validação externa (notebook 00, A5).
    """
    destino = Path(raiz).parent / "external" / f"tabnet_{sistema}_residencia.csv"
    if destino.exists():
        return pd.read_csv(destino)
    cfg = TABNET[sistema]
    meses = range(1, 13) if "{mm}" in cfg["arquivo"] else [0]
    arquivos = [cfg["arquivo"].format(aa=f"{a % 100:02d}", mm=f"{m:02d}") for a in anos for m in meses]
    opcoes = _tabnet_opcoes(cfg["def"], cfg["campo"])
    # SIH: rótulo termina no nome da lista; SIM: rótulo começa no CID (alguns com '@' na frente, ex. '@E10 ...')
    codigo = lambda nome: next(v for t, v in opcoes.items() if t.endswith(nome) or t.lstrip("@").split()[0] == nome)
    out = pd.concat([_tabnet_tabela(cfg, arquivos, [codigo(n) for n in nomes]).assign(grupo=g)
                     for g, nomes in cfg["grupos"].items()], ignore_index=True)
    destino.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(destino, index=False)
    return out


def malha_brasil(raiz=RAW):
    """GeoJSON de todos os municípios do Brasil num só arquivo (fronteiras entre UFs consistentes)."""
    destino = Path(raiz) / "ibge" / "malha_BR.geojson"
    if destino.exists():
        return destino
    url = ("https://servicodados.ibge.gov.br/api/v3/malhas/paises/BR"
           "?intrarregiao=municipio&formato=application/vnd.geo%2Bjson&qualidade=minima")
    resp = requests.get(url, timeout=600)
    resp.raise_for_status()
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(resp.content)
    return destino


def malha(uf, raiz=RAW):
    """GeoJSON dos municípios da UF (API de malhas do IBGE). Devolve o caminho."""
    destino = Path(raiz) / "ibge" / f"malha_{uf}.geojson"
    if destino.exists():
        return destino
    url = (f"https://servicodados.ibge.gov.br/api/v3/malhas/estados/{UF_IBGE[uf]}"
           "?intrarregiao=municipio&formato=application/vnd.geo%2Bjson&qualidade=intermediaria")
    resp = requests.get(url, timeout=180)
    resp.raise_for_status()
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(resp.content)
    return destino


def extrair_tudo(uf, anos, raiz=RAW):
    """SIH-RD, SIM-DO e insumos do IBGE para uma UF."""
    for sistema in SISTEMAS:
        extrair(sistema, uf, anos, raiz)
    populacao(uf, raiz)
    idosos(uf, raiz)
    pop_idade(uf, raiz)
    malha(uf, raiz)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("uf")
    p.add_argument("ano_inicio", type=int)
    p.add_argument("ano_fim", type=int)
    a = p.parse_args()
    extrair_tudo(a.uf.upper(), range(a.ano_inicio, a.ano_fim + 1))
