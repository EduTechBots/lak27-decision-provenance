# When Was the Design Decided?
## A Provenance Test for Human-Centred Learning Analytics

Anna Wróblewska and Filip Kucia · Warsaw University of Technology

Accepted full research paper, LAK 2027 / Journal of Learning Analytics special section. Reproducibility materials, author-adjudicated coding v8.3 (7 December 2026).

This distribution contains bibliographic metadata, coding labels, screening and audit decisions, the historical coding protocol, the exact API prompt, analysis scripts and derived results. It excludes third-party abstracts, source PDFs, verbatim evidence passages and free-text model responses, as well as credentials and private working notes. The complete archival inputs are kept separately. Empty source labels are preserved; no coding decisions have been changed for the public export.

## Reproduce the reported quantitative results

From the repository root, with Python 3.10 or later:

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python analysis/reproduce.py --figures
python analysis/manuscript_figures.py
```

The default analysis uses `coding/primary_coding_final.csv`. It reproduces the screening counts from the frozen filter decisions, the seeded control sample, the primary-code distributions, raw and merged-reversal model agreement, selected validation statistics, the disposition of the 21 historically sampled disagreements and the three manuscript charts. The offline calculation uses no external services or model calls. The three charts match the V1.24 manuscript figure files byte for byte in the tested environment.

| Result | v8.3 |
|---|---:|
| Records screened / candidates / included articles | 908 / 56 / 31 |
| C1 / C2 / C4 attribution | 3 / 4 / 4 |
| C5 / C7 attribution | 23 / 17 |
| Intended learning outcome / no identified success measure | 4 / 10 |
| GPT / primary, exact matches | 159/372 (42.7%) |
| Gemini / primary, exact matches | 136/372 (36.6%) |
| GPT / Gemini, exact matches | 261/372 (70.2%) |
| Merged reversal agreement (same comparisons) | 195/372; 166/372; 270/372 |
| Articles with a coded C5/C7 reversal | 0 / 31 |
| Updated disposition of the original 21-cell audit | 19 primary; 1 models; 1 ambiguous |

Reproduce the three historical versions without overwriting the final outputs:

```bash
python analysis/reproduce.py --coding v7
python analysis/reproduce.py --coding v8.1
python analysis/reproduce.py --coding v8.2
```

## Scope and limits of public reproducibility

The 908-record corpus table contains metadata in its original deduplicated order (JLA before LAK), the original filter-hit flags, abstract-presence flags and SHA-256 digests of the archived abstract strings. The public script reproduces the candidate and seeded control-sample membership **from the saved flags**, not by reconstructing abstracts. The original filter pattern and harvesting/enrichment code are supplied. Database contents and abstract text may change. The removed journal catalogue entry explains the difference between 909 harvested and 908 screened records.

To check what can be recovered today, set `OPENALEX_API_KEY` in your environment if you have one and run:

```bash
python corpus/check_abstracts.py --out local_abstracts/recovery_report.csv
```

The command reads the public manifest, queries OpenAlex by work ID or DOI, and tries Crossref by DOI when needed. It reports exact SHA-256 matches, different or missing abstracts, request errors, and the filter flag for recovered text. It writes identifiers, hashes and statuses only. Use `--limit 5` for a short trial and `--mailto` if you want to supply a provider contact. A nonzero exit indicates an unresolved check. Current databases may return different versions, so retain the frozen filter decisions for reproducing the published numbers.

If you have lawfully obtained the exact original snapshots `jla.json` and `lak.json`, the optional command below checks each abstract digest, record order and regex outcome independently. Keep these snapshots outside the public repository. This optional mode was tested against the private archival inputs before packaging.

```bash
python analysis/reproduce.py --abstract-dir /path/to/private/snapshots --out /tmp/lak27-filter-check
```

The original GPT and Gemini code labels, run metadata, and numeric page locators are available; the complete original response bodies and evidence passages are not redistributed. The archived per-item four-gram overlap scores allow reaggregation of the reported text-match percentages, not a fresh verification against the source text. The early failed notebook run is represented by its archived triage decisions, not a complete raw rerunnable export. The optional API notebook preserves the original experimental code with outputs removed; it uses lawfully accessed source PDFs and local credentials. A new run can differ and incur charges. Never commit its raw outputs or source PDFs. The bibliographic index identifies the input articles. Source-PDF paths and digests are omitted from this public export.

The final primary coding is an author-adjudicated reference, not an independent gold standard. Agreement does not establish validity. The API prompt's contextual-attribution rule and OPEN wording differ from, or are in tension with, other decision rules; the exact historical prompt is retained rather than retrospectively corrected. See the article and `docs/REVISION_HISTORY.md` for the limitations of the directional, non-blinded adjudication, timing/authority inferences and reversal examples. The earlier protocol describes the planned study, including registration and calibration arrangements that were not carried out as planned; consult the final manuscript for the actual procedure.

## Contents

| Path | Purpose |
|---|---|
| `coding/primary_coding_final.csv` | Canonical final v8.3 labels; one row per retained article |
| `coding/screening_decisions.csv`, `coding/control_sample.csv` | Screening and control judgments |
| `coding/data_layer_audit.csv` | Original and checked C1/C2 codes, sample flags |
| `coding/coding_changes.csv`, `coding/decision_register.csv` | 22 changed labels across v7 → v8.1 → v8.2 → v8.3, with a record of adjudications and paraphrased rationales |
| `coding/protocol_v1.2.md` | Historical written protocol, with original note that it was not registered |
| `corpus/records.csv`, `corpus/filter_spec.json`, `corpus/korpus.py` | Metadata, archived filter outcomes, exact regex/seed and harvesting implementation |
| `model_coding/` | Exact API prompt, output-free notebook, bibliographic index, model labels and run metadata |
| `human_validation/` | Historical human coding and adjudication labels, original coder instrument and search guide |
| `historical/` | Frozen v7/v8.1/v8.2 labels, numerical quote audit and failed-run triage |
| `analysis/` | Public offline replay and figure generation |
| `results/final/` | Generated tables, summary and charts |
| `docs/` | Data dictionary, history, private input checksums and public integrity manifest |

## Citation and rights

Cite the associated paper and the archived repository release (see `CITATION.cff`). Article abstracts and verbatim evidence excerpts are not publicly redistributed due to copyright considerations. Bibliographic metadata retain their source identifiers. This distribution does not grant a blanket licence to third-party material. No general reuse licence for the authors' materials has been selected in this package; contact the rights holders for permissions beyond applicable law. See `RIGHTS.md`.
