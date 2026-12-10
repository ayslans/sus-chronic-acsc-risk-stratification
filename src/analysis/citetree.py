"""Forward-citation tracking via OpenAlex: for each original reference, list peer-reviewed journal articles
published 2021-2026 that cite it, ranked by relevance to a topic query. Writes JSON.
Usage: python citetree.py <out.json>
"""
import json, sys, time, urllib.parse, urllib.request

REFS = {  # key: (doi, topic query used to rank the citing works)
    "billings1993": ("10.1377/hlthaff.12.1.162", "ambulatory care sensitive conditions hospitalization primary care"),
    "alfradique2009": ("10.1590/S0102-311X2009000600016", "ambulatory care sensitive conditions Brazil"),
    "rosano2013": ("10.1093/eurpub/cks053", "avoidable hospitalization primary care systematic review"),
    "paim2011": ("10.1016/S0140-6736(11)60054-8", "Brazil unified health system SUS"),
    "schmidt2011": ("10.1016/S0140-6736(11)60135-9", "non-communicable diseases Brazil burden"),
    "macinko2010": ("10.1377/hlthaff.2010.0251", "family health strategy hospitalizations ambulatory care sensitive Brazil municipalities"),
    "dourado2011": ("10.1097/MLR.0b013e31820fc39f", "family health strategy ambulatory care sensitive hospitalizations Brazil"),
    "rasella2014": ("10.1136/bmj.g4014", "primary health care cardiovascular mortality Brazil municipalities"),
    "dasilva2017": ("10.1136/bmjgh-2016-000242", "primary health care avoidable hospitalisations Brazil"),
    "pinto2018": ("10.1590/1413-81232018236.05592018", "ambulatory care sensitive conditions family health strategy"),
    "goncalves2016": ("10.1093/fampra/cmv051", "primary care quality ambulatory care sensitive hospitalizations"),
    "inglis2015": ("10.1002/14651858.CD007228.pub3", "telemonitoring heart failure meta-analysis hospitalization"),
    "koehler2018": ("10.1016/S0140-6736(18)31880-4", "remote patient management heart failure"),
    "moran1950": ("10.2307/2332142", "spatial autocorrelation hospitalization municipalities"),
    "anselin1995": ("10.1111/j.1538-4632.1995.tb00338.x", "local indicators of spatial association health Brazil"),
    "benjamini1995": ("10.1111/j.2517-6161.1995.tb02031.x", "false discovery rate spatial clusters local indicators"),
    "castro2006": ("10.1111/j.0016-7363.2006.00682.x", "false discovery rate local spatial autocorrelation"),
    "marshall1991": ("10.2307/2347593", "empirical Bayes smoothing disease mapping small areas"),
    "besag1991": ("10.1007/BF00116466", "Bayesian spatial model disease mapping small area"),
    "riebler2016": ("10.1177/0962280216660421", "disease mapping BYM2 small area estimation"),
    "assuncao1999": ("10.1002/(SICI)1097-0258(19990830)18:16<2147::AID-SIM179>3.0.CO;2-I", "spatial autocorrelation rates population"),
    "shuman2013": ("10.1109/MSP.2012.2235192", "graph signal processing epidemiology disease"),
    "ortega2018": ("10.1109/JPROC.2018.2820126", "graph signal processing spatiotemporal epidemic forecasting"),
    "rey2007": ("10.52324/001c.8285", "PySAL spatial analysis library"),
    "roberts2017": ("10.1111/ecog.02881", "spatial cross-validation leakage prediction"),
    "collins2015": ("10.7326/M14-0697", "TRIPOD reporting prediction model machine learning"),
    "hanley1982": ("10.1148/radiology.143.1.7063747", "area under ROC curve evaluation clinical prediction"),
    "efron1993": ("10.1007/978-1-4899-4541-9", "bootstrap confidence intervals prediction model validation"),
    "he2015": ("10.1109/ICCV.2015.123", "weight initialization deep neural networks"),
    "obermeyer2019": ("10.1126/science.aax2342", "algorithmic bias population health risk prediction equity"),
    "raasveldt2019": ("10.1145/3299869.3320212", "DuckDB analytical"),
}
UA = {"User-Agent": "citation-tree-script/1.0"}
SEL = "id,doi,title,publication_year,type,cited_by_count,authorships,primary_location,relevance_score"


def get(url):
    for a in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                return json.load(r)
        except Exception as e:
            err = e
            time.sleep(3 * (a + 1))
    raise err


out = {}
for key, (doi, q) in REFS.items():
    rec = {"doi": doi}
    try:
        w = get("https://api.openalex.org/works/doi:" + urllib.parse.quote(doi.lower(), safe="/:()<>;-."))
        rec.update(openalex_id=w["id"].rsplit("/", 1)[1], cited_by=w.get("cited_by_count"))
        flt = (f"cites:{rec['openalex_id']},from_publication_date:2021-01-01,type:article|review,"
               "primary_location.source.type:journal")
        res = get("https://api.openalex.org/works?" + urllib.parse.urlencode(
            {"filter": flt, "search": q, "per-page": 8, "select": SEL}))
        rec["n_citing_2021plus"] = res["meta"]["count"]
        rec["candidates"] = [{
            "title": c["title"], "year": c["publication_year"], "doi": c["doi"], "type": c["type"],
            "cited_by": c["cited_by_count"],
            "journal": ((c.get("primary_location") or {}).get("source") or {}).get("display_name"),
            "authors": [a["author"]["display_name"] for a in c["authorships"][:6]],
        } for c in res["results"]]
    except Exception as e:
        rec["error"] = str(e)
    out[key] = rec
    print(key, rec.get("n_citing_2021plus"), rec.get("error", ""), flush=True)
    time.sleep(0.4)
json.dump(out, open(sys.argv[1], "w"), ensure_ascii=False, indent=1)
print("CITETREE_DONE")
