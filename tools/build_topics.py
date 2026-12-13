#!/usr/bin/env python3
"""Build the topic map of an author's citation network with citation-topics, for the topic gate of hepph_match.py.

  python3 build_topics.py --network network_991924.json --out topics_991924.json [--resolution 4] [--min-size 15]

Corpus: the network papers plus every paper cited by at least 2 of them (about 25,000 works). Their INSPIRE
reference lists are downloaded (about 500 requests of 50 records, at most 2 per second) and citation-topics
(pip install citation-topics python-igraph leidenalg) clusters the corpus by its citation links (Leiden).
Output: one JSON with each corpus paper's topic and, per topic, its size and the title of the paper most cited
inside it (its label); and next to it <out>_vosviewer.json, the graph of topics for VOSviewer Online
(https://app.vosviewer.com/?json=<public URL of the file>): one circle per topic (size: papers; colour: area of
related topics; score: the author's share), one line per pair of topics, as strong as the citation links between
them. The map changes slowly, so it is rebuilt once a year; the author's profile over it is recomputed from the
current network at every scoring run, so new own papers count at once.
"""
import argparse, gzip, json, os, re, subprocess, sys, tempfile, time, urllib.error, urllib.parse, urllib.request
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hepph_match import network, topic_profile  # noqa: E402

UA = {"User-Agent": "hep-ph-topics/1.0 (academic literature alert)"}
API = "https://inspirehep.net/api/literature?"
FIELDS = "control_number,references.record,earliest_date,titles.title,citation_count"

def get(params, pause, tries=8):
    url = API + urllib.parse.urlencode(params)
    for i in range(tries):
        time.sleep(pause)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            time.sleep(30 * (i + 1) if e.code == 429 else 5 * (i + 1))
        except Exception:
            time.sleep(5 * (i + 1))
    sys.exit(f"INSPIRE did not answer: {url[:100]}")

GENERIC = re.compile(r"review of particle physics|planck 20\d\d results", re.I)

def plain(t):
    """Title without LaTeX: $Z^\\prime$ -> Z′, $k_t$ -> kt."""
    t = re.sub(r"\\prime", "′", t)
    t = re.sub(r"\\(mathrm|text|rm|bf|it|mathcal|bm|boldsymbol|mathbf)\b", "", t)
    t = re.sub(r"\\([a-zA-Z]+)", lambda m: {"to": "→", "nu": "ν", "mu": "μ", "tau": "τ", "gamma": "γ", "alpha": "α",
                                               "beta": "β", "chi": "χ", "ell": "ℓ", "pi": "π", "eta": "η",
                                               "Lambda": "Λ", "sqrt": "√", "times": "×"}.get(m.group(1), ""), t)
    t = re.sub(r"[$^_{}~]", "", t)
    return " ".join(t.split())

def vos_path(out):
    """topics_991924.json -> topics_991924_vosviewer.json (also for a temporary name ending in .json.tmp)."""
    base, tmp = (out[:-4], ".tmp") if out.endswith(".tmp") else (out, "")
    return os.path.splitext(base)[0] + "_vosviewer.json" + tmp

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--network", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--resolution", type=float, default=4)
    ap.add_argument("--min-size", type=int, default=15)
    ap.add_argument("--min-cited", type=int, default=2, help="corpus: papers cited by at least this many network papers")
    ap.add_argument("--pause", type=float, default=0.5, help="seconds between INSPIRE requests")
    a = ap.parse_args()
    log = lambda s: print(s, file=sys.stderr, flush=True)
    N = json.load(open(a.network))
    works = {str(p["id"]): {"references": [str(x) for x in p["r"]], "year": p["y"], "title": p["t"], "cites": p["c"]}
             for p in N["papers"]}
    cnt = Counter(str(x) for p in N["papers"] for x in p["r"])
    todo = sorted((x for x, n in cnt.items() if n >= a.min_cited and x not in works), key=int)
    log(f"network: {len(works)} papers; {len(todo)} papers cited by >= {a.min_cited} of them to download")
    for i in range(0, len(todo), 50):
        d = get({"q": " or ".join(f"recid:{x}" for x in todo[i:i + 50]), "size": 100, "fields": FIELDS}, a.pause)
        for h in d["hits"]["hits"]:
            m = h["metadata"]
            works[str(m["control_number"])] = {
                "references": [r["record"]["$ref"].rsplit("/", 1)[1] for r in m.get("references", []) if "record" in r],
                "year": int((m.get("earliest_date") or "0")[:4] or 0),
                "title": (m.get("titles") or [{"title": ""}])[0]["title"], "cites": m.get("citation_count") or 0}
        if i % 2500 == 0: log(f"  {i + 50}/{len(todo)}")
    with tempfile.TemporaryDirectory() as tmp:
        inp = os.path.join(tmp, "works.jsonl")
        with open(inp, "w") as f:   # sorted, so the same corpus always gives the same topics
            for k in sorted(works, key=int):
                w = works[k]
                f.write(json.dumps({"id": k, "references": sorted(x for x in w["references"] if x in works),
                                    "year": w["year"]}) + "\n")
        exe = os.path.join(os.path.dirname(sys.executable), "citation-topics")
        cmd = [exe if os.path.exists(exe) else "citation-topics", "run", inp, os.path.join(tmp, "out"),
               "--resolution", f"{a.resolution:g}", "--min-size", str(a.min_size), "-q"]
        subprocess.run(cmd, check=True, env={**os.environ, "PYTHONHASHSEED": "0"})
        subprocess.run(cmd[:1] + ["export", os.path.join(tmp, "out"), "--vosviewer", "-q"], check=True)
        topic = {}
        with gzip.open(os.path.join(tmp, "out", "works.jsonl.gz"), "rt") as f:
            for line in f:
                w = json.loads(line)
                if w.get("topic") is not None and w["topic"] >= 0: topic[w["id"]] = w["topic"]
        T = {e["topic"]: e for e in json.load(open(os.path.join(tmp, "out", "topics.json")))}
        vos = json.load(open(os.path.join(tmp, "out", "topics_vosviewer.json")))
    size = Counter(topic.values())
    # label: the paper most cited inside the topic (most cited overall when the run lists none), skipping the
    # Review of Particle Physics and Planck, which are cited everywhere
    top = {t: [x["id"] for x in T.get(t, {}).get("most_cited", [])
               if x["id"] in works and not GENERIC.search(works[x["id"]]["title"])] for t in size}
    label = {}
    for k in sorted(topic, key=lambda k: -works[k]["cites"]):
        label.setdefault(topic[k], plain(works[k]["title"]))
    for t, ids in top.items():
        if ids: label[t] = plain(works[ids[0]]["title"])
    # the author's share of each topic, as the daily scorer computes it
    net = network(a.network, None, str(N["author"]["recid"]))[0]
    share = topic_profile(net, topic, int(time.strftime("%Y")))
    esc = lambda x: x.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    for it in vos["network"]["items"]:
        t = it["id"] - 1; lab = label.get(t, f"Topic {t}")
        it["label"] = lab if len(lab) <= 60 else lab[:58] + "…"
        e = T.get(t, {})
        years = f", {e['year_p10']}–{e['year_p90']}" if "year_p10" in e else ""
        it["description"] = (f"<b>{esc(lab)}</b><br>{size[t]:,} papers{years}; your share {100 * share.get(t, 0):.1f}%"
                             "<br>Most cited inside the topic:<br>" +
                             "<br>".join(f"• {esc(plain(works[k]['title']))}" for k in top.get(t, [])[:5]))
        it["scores"] = {**it.get("scores", {}), "Your share (%)": round(100 * share.get(t, 0), 2)}
    out = {"format": "hep-topics/1", "author": N["author"], "built": time.strftime("%Y-%m-%d"),
           "network_built": N["built"], "params": {"resolution": a.resolution, "min_size": a.min_size, "min_cited": a.min_cited},
           "corpus": len(works), "topics": {str(t): {"size": n, "label": label[t]} for t, n in sorted(size.items())},
           "topic": {k: topic[k] for k in sorted(topic, key=int)}}
    with open(a.out, "w") as f: json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    with open(vos_path(a.out), "w") as f: json.dump(vos, f, ensure_ascii=False, separators=(",", ":"))
    log(f"wrote {a.out}: {len(topic)} of {len(works)} corpus papers in {len(size)} topics, "
        f"{os.path.getsize(a.out) / 1024:.0f} KB")

if __name__ == "__main__":
    main()
