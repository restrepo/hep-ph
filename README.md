# hep-ph network match

Daily pages ranking the arXiv **hep-ph** listing against the INSPIRE-HEP citation network of an
author: by default [991924](https://inspirehep.net/authors/991924), or the one set in the repository
variable `INSPIRE_AUTHOR`.

- `tools/build_network.py` (hep-network-builder), `tools/hepph_match.py` + `tools/template.html`
  (hep-ph-network-match), `tools/build_site.py` (index and last-5-days logic), `tools/build_topics.py` (the
  yearly topic map for the topic gate, made with [citation-topics](https://github.com/restrepo/citation-topics)).
- `skills/hep-network-builder/SKILL.md`, `skills/hep-ph-network-match/SKILL.md`, `skills/hep-ph-topic-boost/SKILL.md`
  (`tools/boost_topics.py`: watch topics that lift a given paper) — the skills with the current code
  (upload them in claude.ai → Settings → Capabilities → Skills to update the skills).
- `.github/workflows/hep-ph-pages.yml` — runs each weekday evening, 21:17 Bogotá, Monday–Friday, with a backup run at 08:17 the
  next morning in case GitHub skips the evening one (and on demand from the Actions tab), rebuilds the network when it is older than 7 days (so new papers citing the author join it), builds the
  pages and publishes them to GitHub Pages.
- Branch **`site`** (made and updated by the workflow, never edited by hand) — the generated files:
  `index.html`, one `hep-ph-YYYY-MM-DD.html` per day (papers above the threshold, the network graph, then in a collapsed
  list the papers below the threshold scoring at least `NEXT_MIN_SCORE`, and at least `NEXT_PAPERS` of them, then a second collapsed list with
  all the other papers of the day by score, as titles linked to arXiv), `listings/<date>.json` (each day's
  snapshot: its arXiv listing and every paper's INSPIRE id and INSPIRE reference ids; final once the day is 2 days old,
  after which rebuilds reuse it as is and only redo the scoring; kept for the days shown) and `network_<author>.json`, the compact network (own papers with ≤ 10 authors,
  the papers most coupled to them, the important papers citing them and every paper citing them from the last 10 years
  and the current one), with the technical phrases they share most (used for the 10% "shared topics" part of
  the score), and `topics_<author>.json`, the topic map, with `topics_<author>_vosviewer.json`, its graph of topics
for VOSviewer (see below). `main` holds only code and data, so forks can sync without conflicts.

## Topic gate

The score of each paper is multiplied by min(1, fit / `TOPIC_GATE`), where the *topic fit* says how much of the
paper's bibliography lies in your research topics. Papers that reach the threshold through one generic citation
(typically the Review of Particle Physics) but whose references are about other subjects (hadron spectroscopy,
PDFs, heavy-ion physics…) then drop out; papers by you or your co-authors, and papers with no linked references,
are never gated.

- **Topic map** (`topics_<author>.json`, rebuilt once a year, `TOPICS_MAX_AGE`): the network papers and every
  paper cited by at least two of them (about 25,000 works) are grouped into about 50 topics by
  [citation-topics](https://github.com/restrepo/citation-topics) (Leiden clustering of their citation links,
  resolution 4). Building it downloads their reference lists from INSPIRE (about 20 minutes) and installs
  `citation-topics python-igraph leidenalg`; the daily runs need neither.
- **See the topics** of the author 991924
  [in VOSviewer Online](https://app.vosviewer.com/?json=https%3A%2F%2Frestrepo.github.io%2Fhep-ph%2Ftopics_991924_vosviewer.json):
  one circle per topic, sized by its papers and coloured by area (groups of related topics). Lines join topics
  as strongly as their papers cite each other. Each topic is named after the paper most cited inside it, and
  hovering over it shows the author's share and its most cited papers (*Color → Your share (%)* colours the map
  by it). The site's index page links to the graph of whichever author the site is for.
- **Your topic shares** are recomputed at every run from the current network: for each of your papers, the
  fraction of its links (its references and the network papers citing it) in each topic, recent papers weighing
  more (half-life 5 years). New papers of yours count at once, without rebuilding the map.
- **Topic fit** of a listing paper: cosine between your topic shares and its references per topic, times
  1 − e<sup>−n/5</sup> for its n references with a topic (0 to 1). With the default `TOPIC_GATE` 0.05, a paper
  needs a fit of 0.05 to keep its full score.

In a test on 5 listing days (2026-12-07 to 12-11) for INSPIRE authors 991924 and 1045947, the gate removed 25 of
108 and 35 of 134 papers scoring at least 10, all off topic, and did not change how high each author's own later
papers rank against the listing. A map one year old still removed about 80% of them and removed nothing on topic.

The Review of Particle Physics (INSPIRE `rpp` flag) also counts like a paper with over 1,000 citations (0.1) in
the direct-citation part: citing it alone used to give 15.8 points.

## GitHub Pages

Settings → Pages → *Build and deployment* → Source: **GitHub Actions**.
The site is then at <https://restrepo.github.io/hep-ph/>.

## Fork this repository for another INSPIRE author

Anyone can run the same daily pages for a different physicist. No file has to be edited: the author
is a repository variable.

1. **Find the INSPIRE author id.** Open the person's profile on INSPIRE: the id is the number at the
   end of the address, `https://inspirehep.net/authors/<id>` (for example `1045947`). The network
   starts from their papers with at most 10 authors, so the person should have a good number of them.
2. **Fork.** On <https://github.com/restrepo/hep-ph> click **Fork**. Keep the name `hep-ph`; the
   default "Copy the `main` branch only" is fine.
3. **Set the author.** In the fork: **Settings → Secrets and variables → Actions → Variables →
   New repository variable**, name `INSPIRE_AUTHOR`, value the id from step 1.
4. **Enable the workflow.** Open the fork's **Actions** tab and click "I understand my workflows, go
   ahead and enable them" (forks start with workflows, including scheduled ones, disabled).
5. **Enable GitHub Pages.** **Settings → Pages → Build and deployment → Source: GitHub Actions**.
6. **Enable the scheduled runs and do the first run.** **Actions → hep-ph network pages.** GitHub
   shows that scheduled workflows are disabled in forks: click **Enable workflow** (without this the
   site is never updated automatically). Then **Run workflow** (branch `main`). It builds the
   author's citation network from INSPIRE (10–25 minutes) and its topic map (about 20 minutes), then the pages for the last 5 arXiv hep-ph
   announcement days, creates the `site` branch with the generated files and publishes them.
7. **Open the site** at `https://<github-user>.github.io/hep-ph/` (the run's *deploy* step shows the
   address). From then on it updates by itself every weekday evening (21:17 Bogotá, with a backup run at 08:17 the next morning) and rebuilds the
   network weekly.

**Optional settings.** Add any of these as repository variables, next to `INSPIRE_AUTHOR`
(Settings → Secrets and variables → Actions → Variables). Unset means the default.

*Network size* — a change rebuilds the network on the next run:

| Variable | Default | What it does |
|---|---|---|
| `RECENT_YEARS` | `10` | Every paper citing the author's papers from this many past years (and the current one) joins the network. Lower is more conservative: `2` keeps the daily list close to the original selection, `-1` keeps only the important citing papers (≥ 200 citations or citing ≥ 4 of the author's papers). |
| `MAX_AUTHORS` | `10` | The network starts from the author's papers with at most this many authors. Raise it for someone who mostly writes in larger groups. |
| `COUPLED_PER_PAPER` | `5` | For each of the author's papers, this many papers by others that share the most references with it are kept. |
| `NETWORK_MAX_AGE` | `7` | Days before the network is rebuilt, so new citing papers join. |

*Listing* — a change rebuilds the pages on the next run:

| Variable | Default | What it does |
|---|---|---|
| `ARXIV_CATEGORY` | `hep-ph` | arXiv listing to rank, e.g. `hep-th`, `astro-ph.CO`, `gr-qc`. |
| `SCORE_THRESHOLD` | `10` | Papers scoring at least this (0–100) are listed in full on each day's page. |
| `NEXT_MIN_SCORE` | `6` | The folded list below the threshold shows **every** paper scoring at least this… |
| `NEXT_PAPERS` | `20` | …and **at least** this many papers, even if some score below `NEXT_MIN_SCORE` (they come after a "weaker relation" divider). About half the papers scoring 6–8 share a specific reference, coupling or topic with the network, and most above 8; below 6 few do, so 6 is the recommended minimum. |
| `DAYS` | `5` | Announcement days shown on the site. |
| `TIMEZONE` | `America/Bogota` | Time zone that decides which day is "today". |
| `EXTRA_TOPICS` | (none) | Your **watch topics**: phrases you want to count in the shared-topics part even if your own papers don't use them, as `phrase=weight; phrase=weight` (weight 1 by default, at most 4; 2–5 words, no filler words such as "into"). Example: `neutrino portal=1; MeV dark matter=1.5`. Matching papers list them as "Your watch topics: …". The hep-ph-topic-boost skill suggests phrases and weights to lift a given paper. |
| `TOPIC_GATE` | `0.05` | Topic gate (see "Topic gate" above): scores are multiplied by min(1, topic fit / this). Higher is stricter; `0` turns the gate off and the topic map is not built. |
| `TOPICS_MAX_AGE` | `365` | Days before the topic map is rebuilt. Run the workflow with "Rebuild the topic map" ticked to rebuild it at once. |
| `TOPIC_HALF_LIFE` | `5` | Recent topics weigh more: in the shared-topics part of the score, a paper's use of a phrase counts half as much every this many years (`0` turns it off). Only the topic weights change, not the network. |

The times of the daily runs (21:17 Bogotá, and the 08:17 backup) are the one setting that cannot be a
variable: GitHub needs them written in `.github/workflows/hep-ph-pages.yml` (`cron`, in UTC). GitHub
treats these times as best effort: runs often start hours late and are sometimes skipped, which is
why there is a backup run. A missing day can always be filled by hand with **Run workflow** in the
Actions tab. Editing that line is fine, but it
may then need a quick conflict fix when syncing the fork.

**Keeping the fork up to date.** When this repository gets improvements, click **Sync fork** on the
fork's main page. `main` holds only code and data and the author lives in the variable, so syncing
never conflicts; the next run uses the new code.

**Troubleshooting.**
- The run fails at "Save the site on its branch" with a 403: **Settings → Actions → General →
  Workflow permissions → Read and write permissions**, then run the workflow again.
- The deploy step fails saying Pages is not enabled: check step 5 (Source must be **GitHub Actions**,
  not a branch).
- To rebuild the network at once (instead of waiting a week), run the workflow with
  "Rebuild the INSPIRE network file" ticked.

**With the Claude skills** (claude.ai): give hep-network-builder the INSPIRE id to make that author's
network file, then hep-ph-network-match ranks a day's listing against it. No fork is needed for that.

## Run locally

```bash
python3 -I tools/build_network.py --author-recid 991924 --out network_991924.json   # 10–25 min
pip install citation-topics python-igraph leidenalg                                  # only for the topic map
python3 tools/build_topics.py --network network_991924.json --out topics_991924.json  # about 20 min, once a year
python3 -I tools/build_site.py --network network_991924.json --topics topics_991924.json --site site --days 5
```
