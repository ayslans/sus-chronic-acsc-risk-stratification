"""Verify candidate references: Crossref metadata (authors, journal, vol, issue, pages, type) + OpenAlex abstract.
Usage: python newrefs.py <out.json>
"""
import json, sys, time, urllib.parse, urllib.request

DOIS = {
    "duminy2022": "10.1016/j.healthpol.2022.10.003",
    "puhe2021acsc": "10.1016/j.puhe.2021.09.028",
    "sus35_2025": "10.1016/j.lana.2025.101295",
    "susch2025": "10.1016/j.puhe.2025.105844",
    "ncdineq2021": "10.1016/j.lana.2021.100042",
    "multimorb2021": "10.2196/29693",
    "phcquality2021": "10.1016/j.lana.2021.100034",
    "rio2022": "10.1016/j.lana.2022.100363",
    "amazon2021": "10.1371/journal.pone.0248823",
    "hec2023": "10.1002/hec.4676",
    "trends2026": "10.1590/1413-8123202631.14422024",
    "rsp2023": "10.11606/s1518-8787.2023057004879",
    "parana2024": "10.1370/afm.3083",
    "ehj2023": "10.1093/eurheartj/ehad280",
    "timhf2ef2023": "10.1002/ejhf.2948",
    "gaMoran2022": "10.1111/gean.12349",
    "cervical2025": "10.1016/j.puhe.2025.105747",
    "spasta2022": "10.1016/j.spasta.2022.100593",
    "kriging2021": "10.2188/jea.je20210276",
    "pysal2021": "10.1111/gean.12276",
    "gsp2023": "10.1109/msp.2023.3262906",
    "ecog2026": "10.1002/ecog.08938",
    "tripodai2024": "10.1136/bmj-2023-078378",
    "jamanet2023": "10.1001/jamanetworkopen.2023.45050",
    "jce2023auc": "10.1016/j.jclinepi.2023.07.020",
}
UA = {"User-Agent": "ref-check-script/1.0"}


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
for k, doi in DOIS.items():
    rec = {"doi": doi}
    try:
        m = get("https://api.crossref.org/works/" + urllib.parse.quote(doi))["message"]
        rec.update(
            title=(m.get("title") or [""])[0], type=m.get("type"),
            journal=(m.get("container-title") or [""])[0],
            year=(m.get("published-print") or m.get("published-online") or m.get("issued"))["date-parts"][0][0],
            month=((m.get("published-print") or m.get("issued"))["date-parts"][0] + [None, None])[1],
            volume=m.get("volume"), issue=m.get("issue"), page=m.get("page") or m.get("article-number"),
            authors=[f"{a.get('given', '')} {a.get('family', '')}".strip() for a in m.get("author", [])][:7],
            n_authors=len(m.get("author", [])))
        time.sleep(0.4)
        w = get("https://api.openalex.org/works/doi:" + urllib.parse.quote(doi.lower(), safe="/:()<>;-."))
        inv = w.get("abstract_inverted_index") or {}
        pos = sorted((p, t) for t, ps in inv.items() for p in ps)
        rec["abstract"] = " ".join(t for _, t in pos)[:1800]
        rec["is_retracted"] = w.get("is_retracted")
    except Exception as e:
        rec["error"] = str(e)
    out[k] = rec
    print(k, rec.get("journal"), rec.get("year"), "abs" if rec.get("abstract") else "no-abs", rec.get("error", ""), flush=True)
    time.sleep(0.4)
json.dump(out, open(sys.argv[1], "w"), ensure_ascii=False, indent=1)
print("NEWREFS_DONE")
