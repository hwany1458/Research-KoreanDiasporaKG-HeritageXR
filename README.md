# korean-diaspora-kg

Data, code, and graph for:

> Yu-Kyong Lee and Yong-Hwan Lee. **Beyond Fidelity: Where AI-Assisted Description of Korean Diaspora Records Fails, and a Knowledge Graph That Keeps the Evidence.** Submitted to *ACM Journal on Computing and Cultural Heritage*.

The study converts 57 public descriptions of Korean diaspora records into an assertion graph with general-purpose AI assistance and measures where the conversion fails: person-identity resolution across Hangul, Hanja, romanizations, and changed names (RQ1); single-value over-commitment in source disagreements (RQ2); and what a graph that keeps each statement with its origin, quotation, and review history can answer (RQ3). A separate set of extraction runs (two models, four runs) is compared with the verified data.

Vocabulary: **https://hwany1458.github.io/korean-diaspora-kg/kdc/** (namespace `kdc:`)

## Contents

| Folder | What it holds |
|---|---|
| `manifest/items.csv` | The 57 corpus items: tier, cluster, holder, title, type, URL, access date, rights statement, extraction-run status, snapshot SHA-256 digest |
| `graph/` | `v3_assertions.ttl` (assertion layer, 30,902 triples), `v3_materialized.ttl` (conservative materialized view, 217), `v3_flat_dc.ttl` (flat Dublin Core baseline, 796), `r2_baseline.ttl` (repeatable unqualified values), `ext_run1.ttl` (first extraction run as model proposals, 46,435), `cq.xlsx` (competency-query results) |
| `graph/2026-10-01/` | The graph as first built, from which `scripts/build/build_v3.py` derives the current one |
| `shapes/` | SHACL shapes: `shapes_v2.ttl` (corpus graph), `shapes_v3.ttl` (adds extraction runs, snapshots, model proposals) |
| `vocabulary/kdc.ttl` | Labels and definitions of the `kdc:` terms (also served from `docs/`) |
| `data/` | `mentions.json` (name attestations, identities, variant codes), `rq2_oct1.json` (RQ2 statements), `human81.json` (human review of 81 attestations), `snapshot_checks.json` (outcomes of the snapshot comparisons), `rq1_results.json` (matching results), `verification_records.xlsx` (the same records as a workbook, Korean column headings) |
| `extraction/` | Four extraction runs (`run1`, `run2`, `run3`: claude-sonnet-5; `gpt-5.1`), each with `extractions.jsonl`, `run_manifest.json`, and `summary.csv`; `evaluation_4runs.txt` (Table 14); `kit/` (extraction script, instructions, item list) |
| `validation/` | Results of the SHACL regression fixtures (Supplementary Table S11) |
| `scripts/` | `build/` graph construction, R2 baseline, competency queries; `rq1/` matching and variant coding; `extraction/` mapping and evaluation; `validation/` fixtures; `figures/` Figures 5, 7b, 8 |
| `figures/` | Figures generated from the graph |
| `docs/` | The vocabulary page published with GitHub Pages |

## Reproducing the results

Python 3.11 or later; `pip install -r requirements.txt`. Run from the folder that holds each script.

```bash
cd scripts/build
python build_v3.py ../../out --human --orphans --rq2v3 --disputedY   # graph/v3_*.ttl (30,902 / 217 / 796 triples)
python run_cq.py ../../out                                         # competency queries, counts, SHACL -> out/cq.xlsx
python build_r2.py ../../out/v3_assertions.ttl ../../out/r2.ttl     # R2 baseline (Table 13)
cd ../rq1
KDC_DATA=../../data/mentions.json KDC_OUT=../../out/rq1_results.json python rq1_match.py   # Table 10
cd ../validation
python fixtures_v3.py                                               # Table S11: all fixtures pass
cd ../extraction
python map_extraction.py ../../extraction/run1 run1 ../../out/ext_run1.ttl
```

Without flags, `build_v3.py` reproduces the graph of 1 October 2026 triple for triple; `--human` adds the human review of 81 attestations, `--orphans` and `--disputedY` the later identity decisions, and `--rq2v3` the re-verified disagreements (Section 3.5 of the article).

**Page snapshots are not redistributed**, because several holders restrict reuse. Where a step compared a statement with a stored snapshot, the recorded outcome is read from `data/snapshot_checks.json`, so the graph rebuilds identically without the snapshots. To rerun those comparisons, or the extraction evaluation (`ev2.py`), retrieve the pages listed in `manifest/items.csv`, check their digests, and set `KDC_SNAPSHOTS` to the folder of text files (`<item_id>.txt`). Pages change over time; a digest that differs from the manifest means the page is no longer the one that was read.

Hosted models change without notice, so the extraction runs record the model identifier, the digests of the instructions and schema, and the time of each call, but cannot be repeated exactly. `extraction/kit/extract_run.py` reruns the same instructions over a folder of page texts with an Anthropic or OpenAI model.

## Licenses

Data: CC BY 4.0. Code: MIT. See `LICENSE-DATA.md` for the status of quotations from the sources.
