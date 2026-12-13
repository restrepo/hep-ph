#!/usr/bin/env python3
"""Build the topic map of an author's citation network with citation-topics, for the topic gate of hepph_match.py.

  python3 build_topics.py --network network_991924.json --out topics_991924.json [--resolution 4] [--min-size 15]

Corpus: the network papers plus every paper cited by at least 2 of them (about 25,000 works). Their INSPIRE
reference lists are downloaded (about 500 requests of 50 records, at most 2 per second) and citation-topics
(pip install citation-topics python-igraph leidenalg) clusters the corpus by its citation links (Leiden).
Output: one JSON with each corpus paper's topic and, per topic, its size and most cited title. The map changes
slowly, so it is rebuilt once a year; the author's profile over it is recomputed from the current network at
every scoring run, so new own papers count at once.
"""
import argparse, gzip, json, os, subprocess, sys, tempfile, time, urllib.error, urllib.parse, urllib.request
from collections import Counter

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
        topic = {}
        with gzip.open(os.path.join(tmp, "out", "works.jsonl.gz"), "rt") as f:
            for line in f:
                w = json.loads(line)
                if w.get("topic") is not None and w["topic"] >= 0: topic[w["id"]] = w["topic"]
    size = Counter(topic.values())
    label = {}
    for k in sorted(topic, key=lambda k: -works[k]["cites"]):
        label.setdefault(topic[k], works[k]["title"])
    out = {"format": "hep-topics/1", "author": N["author"], "built": time.strftime("%Y-%m-%d"),
           "network_built": N["built"], "params": {"resolution": a.resolution, "min_size": a.min_size, "min_cited": a.min_cited},
           "corpus": len(works), "topics": {str(t): {"size": n, "label": label[t]} for t, n in sorted(size.items())},
           "topic": {k: topic[k] for k in sorted(topic, key=int)}}
    with open(a.out, "w") as f: json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    log(f"wrote {a.out}: {len(topic)} of {len(works)} corpus papers in {len(size)} topics, "
        f"{os.path.getsize(a.out) / 1024:.0f} KB")

if __name__ == "__main__":
    main()
