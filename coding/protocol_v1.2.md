> **Nota dodana 22 września 2026 (przed złożeniem LAK27).** Protokół nie został zarejestrowany na OSF, mimo statusu podanego niżej. Treść poniżej jest wersją v1.2 spisaną przed pierwszą decyzją screeningową i nie była później zmieniana. Odstępstwa od niej — jednostka analizy (artykuł zamiast projektu), zawężenie pełnego kodowania do C5 i C7 z kodem binarnym dla pozostałych zobowiązań oraz model jako koder pierwotny — są opisane w sekcji metody artykułu.

# Coding Protocol

## When Was the Design Decided? A Provenance Test for Human-Centred Learning Analytics

**Target venue:** LAK27 Research Track (full paper, 10–14 pp, JLA template)
**Submission deadline:** 28 September 2026, 11:59pm AOE
**Protokół version:** v1.2 — for OSF registration
**Status:** register before screening begins
**Changes v1.0 → v1.1:** added Block G (§5.7) to capture design-principle instances during the main coding pass, plus additions to §1, §7, §10, §11.
**Changes v1.1 → v1.2 (22 August 2026, after corpus assembly, before screening):** §3.2 rewritten to record the access routes actually used (DBLP, OpenAlex, Semantic Scholar, Crossref) and the sources dropped; §3.3 replaced — exhaustive venue harvest instead of Boolean database search; §3.4 added — automated I3 pre-filter with a controlled random sample; §3.5 given a graded procedure for an undersized corpus; §8 limitations extended. **All changes were made before any screening decision was recorded.**

---

## 1. Purpose and research questions

This protocol governs a systematic review of published learning analytics (LA) work that self-describes as human-centred, participatory, co-designed, or learner-centred.

The review supplies the empirical warrant for the paper's constructive contribution: a set of **heuristic design principles**, in the form specified by van den Akker (1999), for making the ranking or reward criterion of a learning-analytics or generative tutoring system an explicit, construct-referenced, and owned design commitment.

Principles are stated as: *If you want to design [intervention] for [purpose] in [context], then you are best advised to give it [characteristics] via [procedures], because of [arguments].* The final clause carries the warrant, which is what the review must supply.

**RQ1.** At what point in the design process do published human-centred LA accounts report first substantive stakeholder involvement, relative to a defined set of irreversible design commitments?

**RQ2.** Which commitments do stakeholders hold reported authority over, and in how many cases is a commitment reported as *reversed or abandoned* as a result of stakeholder input?

**RQ3.** Where an outcome proxy is specified, is it a pedagogically grounded intended learning outcome or an administrative proxy?

**RQ4.** In the subset of systems using generative AI, what ranking or reward criterion is specified, and is its relation to a learning construct stated?

**RQ5.** What documented instances — positive or negative — does the corpus provide to illustrate and constrain each candidate design principle?

RQ5 is deliberately weaker than a validation question. Principles require *warrant*, not multiple confirmed instances; the instances illustrate, and where they contradict a principle, they revise it. See §5.7 and the caution in §7.8.

### 1.1 The central epistemic caution — read before coding anything

This review codes **published accounts of design processes**, not the design processes themselves. Absence of reported stakeholder authority is *not* evidence that stakeholders held none.

Therefore the primary claim of the paper must be about **reporting practice**, with any inference to underlying practice explicitly hedged as secondary. This is not a weakness to be minimised — it is the logical basis of the contribution. If the field cannot currently distinguish deep from shallow participation *from what is published*, then the label lacks discriminating power, and a reporting instrument is the appropriate remedy.

Every coder must internalise this. `NOT REPORTED` is a substantive, informative code, never a proxy for `DID NOT HAPPEN`. Conflating them invalidates the study.

---

## 2. Reporting standard

The review follows **PRISMA 2020** for search, screening, and flow reporting. Where PRISMA items presuppose effect-size synthesis they are marked not applicable and the deviation is stated. **PRISMA-ScR** items are used for the mapping elements.

A PRISMA flow diagram is a required figure in the paper.

---

## 3. Corpus definition

### 3.1 Date range

**January 2019 – August 2026.**

Rationale: the lower bound is the publication of the *Human-Centred Learning Analytics* special section in the *Journal of Learning Analytics* 6(2), which established the term as a field-level construct. Coding earlier work would assess authors against a standard not yet articulated.

### 3.2 Sources

**As executed (August 2026).** The corpus was assembled by API harvest, not manual database search, and the access routes below are what actually worked after ACM Digital Library rate-limited bulk export.

| # | Source | Access route as executed | Records |
|---|---|---|---|
| 1 | LAK conference proceedings, LAK19–LAK26 | **DBLP** table-of-contents API (`toc:db/conf/lak/lak{year}.bht:`), full volume listings | 648 |
| 2 | *Journal of Learning Analytics*, vols. 6–13 | **OpenAlex**, filtered by ISSN 1929-7750 | 261 |

Total harvested: 909. One record (`10.18608/jla`, the journal's own catalogue entry, not an article) was removed before screening, leaving **908**.

Abstracts were not supplied by DBLP and were absent from ACM's EndNote export. They were retrieved by DOI from **OpenAlex**, **Semantic Scholar** (batch endpoint), and **Crossref**, in that order, with the residue filled manually from publisher pages. Final coverage: **908/908 abstracts (100%)**; 896 records with no completeness flags of any kind.

Report all three enrichment sources in the paper. Abstract provenance is part of the audit trail, and a reviewer who checks a DOI against OpenAlex and finds no abstract there should be able to see why.

**Sources dropped from the original plan.** *British Journal of Educational Technology*, *Computers & Education*, and the backward citation chase were **not** searched. This narrowing was foreseen in the original protocol and is declared as a limitation (§8.5). Revisit only if the post-screening corpus falls below the floor in §3.4.

### 3.3 Search strings

Applied to title, abstract, and keywords:

**As executed.** No keyword search was run against the databases. Both venues were harvested **exhaustively** — every article in every LAK volume 2019–2026 and every JLA article in the same window — and the topical restriction was then applied as a documented text filter over title and abstract (§3.4). This is a stronger design than keyword search at the database, because the denominator is the complete venue output rather than whatever the database's relevance ranking returned, and because the filter is reproducible from the published pattern.

The originally planned Boolean strings are retained here for the record but were **not** used:

```
("human-centred" OR "human-centered" OR "human centred design"
 OR "participatory design" OR "co-design" OR "codesign"
 OR "co-creation" OR "value-sensitive" OR "value sensitive design"
 OR "learner-centred" OR "learner-centered" OR "student-centred"
 OR "stakeholder involvement" OR "user-centred" OR "user-centered")
AND
("learning analytics" OR "educational data" OR "learning dashboard"
 OR "early warning" OR "learning analytics dashboard")
```

Record databases and dates of execution for each harvest. Re-run the harvest once, ≤7 days before submission, to catch late-indexed items.

### 3.4 Automated pre-filter and its control (added v1.2)

Criterion I3 is textual by construction, so it was applied as a **reproducible regular-expression filter** over title plus abstract, rather than by reading all 908 records. Pattern:

```
human[- ]cent(?:red|ered)|participatory design|participatory|co[- ]?design|
co[- ]?creat|value[- ]sensitive|learner[- ]cent(?:red|ered)|
student[- ]cent(?:red|ered)|user[- ]cent(?:red|ered)|
stakeholder (?:involve|engage|participat)
```

The filter **does not decide inclusion**. It partitions the corpus into:

- **Candidates** — screened manually in full against I1–I4 and E1–E5.
- **Control sample** — 100 records drawn at random from those the filter rejected (`random.Random(20260828).sample`), screened manually and blind, to estimate what the filter misses.

**Reporting requirement.** The pattern, the seed, the candidate count, the control size, and the number of I3-eligible records found in the control must all appear in the method section. Without the control figure the filter is an undocumented shortcut; with it, it is a measured procedure.

**Decision rule on the control result.** 0–1 hits: proceed unchanged. 2–4: proceed, declare the estimated miss rate as a limitation. 5 or more: the pattern is too narrow — extend it using the wording found in the control hits, re-run over the whole corpus, and draw a fresh control sample.

Records without an abstract are assessed by the filter on title alone and are therefore under-detected; these must be screened manually regardless of which partition they fall into. In this corpus that risk is now negligible (100% abstract coverage), but the rule stands if the corpus is extended.

### 3.5 Target corpus size

**60–80 records for full coding**, capped at 100. If screening yields more, apply the priority rule in §4.3.

**If screening yields fewer than 40**, take these steps in order, documenting each: (a) widen the I3 pattern per the control result; (b) add *British Journal of Educational Technology* and *Computers & Education* (§3.2); (c) relax I3 to admit claims made in the body text rather than title/abstract/keywords/headings only. Do **not** relax I4 — a corpus of papers that report nothing cannot answer RQ1 or RQ2.

A small corpus is not by itself a problem for this study. If only a few dozen papers in eight years of the field's two flagship venues make an explicit human-centred design claim, that scarcity is itself a reportable finding and should be stated as one.

---

## 4. Eligibility criteria

### 4.1 Inclusion

A record is included if **all** of the following hold:

- **I1.** Published 2019–2026 in a source listed in §3.2, peer-reviewed, in English.
- **I2.** The work concerns a learning analytics system, tool, dashboard, model, indicator set, or LA-driven intervention. Position papers, frameworks, and methodological pieces with no referent system are excluded (see E3).
- **I3.** The paper makes an **explicit self-claim** of human-centred, participatory, co-design, co-creation, value-sensitive, or learner/student-centred design *applied to its own design process*. The claim must appear in title, abstract, keywords, or a section heading — not merely in a passing sentence of related work.
- **I4.** The paper reports enough of its design process that at least three of the eight commitments in §5.2 can be coded as something other than `NOT REPORTED`. Records failing I4 are logged separately and counted; the count is itself a finding.

### 4.2 Exclusion

- **E1.** Editorials, prefaces, book reviews, abstracts, posters, extended abstracts under 4 pages.
- **E2.** Papers where "human-centred" refers solely to the *analysed phenomenon* (e.g. human-centred pedagogy as a topic) rather than to the authors' design process.
- **E3.** Purely conceptual or theoretical contributions with no system, prototype, or deployment as referent.
- **E4.** Duplicate reporting of one project. Retain the **most complete account**; log the others as linked records and code the project once. Multi-paper projects are common in this literature and must be de-duplicated at project level, not paper level.
- **E5.** Full text unobtainable after two documented attempts.

### 4.3 Priority rule for over-yield

If eligible records exceed 100, retain in this order: (a) all LAK and JLA records; (b) records reporting deployment with real learners; (c) most-cited remainder. Document the rule and the cut point.

---

## 5. Codebook

Every variable takes one of the listed values, or `NOT REPORTED`, or `NOT APPLICABLE`. Coders record a **verbatim page/line locator** for every non-`NOT REPORTED` code. No code without a locator.

### 5.1 Block A — Bibliographic and contextual

| Var | Name | Values |
|---|---|---|
| A1 | Record ID | `LAK27-001` … |
| A2 | Year | 2019–2026 |
| A3 | Venue | LAK / JLA / BJET / C&E / other |
| A4 | Project ID (for E4 de-duplication) | free text |
| A5 | Educational sector | HE / K-12 / vocational / workplace / informal / mixed |
| A6 | Self-claim term used | verbatim, as it appears |
| A7 | Stakeholder groups named | learners / teachers / institutional staff / designers / other (multi-select) |
| A8 | System maturity | concept / prototype / pilot deployment / production deployment |
| A9 | Uses generative AI | yes / no |

### 5.2 Block B — Design commitments (core)

The eight commitments. For **each**, code three sub-variables.

| ID | Commitment | Pedagogical question it silently decides |
|---|---|---|
| C1 | Event schema, granularity, retention | What can count as evidence of learning |
| C2 | Instrumentation points | Which activities are visible at all |
| C3 | Construct operationalisation | What "engagement", "progress", "risk" mean |
| C4 | Unit of analysis | Whether learning is individual or joint |
| C5 | Outcome proxy | What counts as success |
| C6 | Interface recipient and timing | Whose agency is supported |
| C7 | Governance / veto authority | Who may refuse deployment |
| C8 | Ranking or reward criterion (GenAI systems) | What counts as a good pedagogical act |

**Sub-variable 1 — `Cn_open`: Was the commitment still open at first reported substantive stakeholder involvement?**

- `OPEN` — text states or unambiguously implies the commitment was undecided when stakeholders entered
- `FIXED` — text states or unambiguously implies it was already settled (by prior funding, procurement, platform choice, ethics approval, existing infrastructure, or a prior study)
- `AMBIGUOUS` — discussed but timing indeterminate
- `NOT REPORTED`

**Sub-variable 2 — `Cn_auth`: Who held decision authority?**

- `STAKEHOLDER` — non-researcher stakeholders decided or held veto
- `SHARED` — explicit joint decision procedure described
- `RESEARCHER` — research/design team decided
- `EXTERNAL` — vendor, platform, regulation, or institutional policy fixed it
- `NOT REPORTED`

**Sub-variable 3 — `Cn_rev`: Was the commitment reported as reversed, abandoned, or substantially altered because of stakeholder input?**

- `REVERSED` — explicit account of a change to a prior decision
- `ADJUSTED` — refinement within an unchanged commitment
- `NONE`
- `NOT REPORTED`

`REVERSED` is the strongest available evidence of genuine authority and is expected to be rare. Where present, extract the passage verbatim into a separate file — these become the paper's positive exemplars, which materially improves reviewer reception.

### 5.3 Block C — Participation depth

**D1. Arnstein rung** (Arnstein 1969), assigned to the *highest* level evidenced anywhere in the process:

| Code | Rung | Band |
|---|---|---|
| 1 | Manipulation | Non-participation |
| 2 | Therapy | Non-participation |
| 3 | Informing | Tokenism |
| 4 | Consultation | Tokenism |
| 5 | Placation | Tokenism |
| 6 | Partnership | Citizen power |
| 7 | Delegated power | Citizen power |
| 8 | Citizen control | Citizen power |

Coders assign the rung from **reported decision authority**, not from the intensity or duration of activities. A twelve-week workshop series with no decision authority is rung 4.

**D2. Phase of first involvement:** problem framing / requirements / architecture & data design / model design / interface design / evaluation only / post-deployment / `NOT REPORTED`

**D3. Method used:** interview / focus group / survey / co-design workshop / participatory prototyping / think-aloud / usability test / advisory board / other (multi-select)

**D4. Involvement continuity:** single episode / multiple episodes one phase / sustained across ≥2 phases / `NOT REPORTED`

### 5.4 Block D — Outcome proxy (RQ3)

**E1. Proxy type:**
- `ILO` — an articulated intended learning outcome, competency, or construct-referenced measure
- `ASSESSMENT` — grade, mark, test score
- `ADMINISTRATIVE` — completion, retention, persistence, progression, attendance
- `BEHAVIOURAL` — clicks, time-on-task, logins, posts
- `SELF-REPORT` — satisfaction, perceived learning
- `NONE` / `NOT REPORTED`

**E2. Is alignment between proxy and stated learning goals argued in the text?** yes / asserted without argument / no

**E3. Is the proxy's construct validity addressed?** yes with evidence / asserted / no

### 5.5 Block E — GenAI ranking criterion (RQ4; A9 = yes only)

**F1. Ranking/reward basis:** human preference rating / LLM-as-judge / rubric-referenced / learning-outcome-referenced / accuracy-referenced / not specified

**F2. If rubric-referenced, is the rubric's provenance given?** published instrument / locally developed with validation / locally developed without validation / not stated

**F3. Is the inference from ranking criterion to learning construct stated?** yes / partially / no

**F4. Are preference–learning divergence risks acknowledged?** yes / no

### 5.6 Block F — Reporting quality

**G1.** Number of the eight commitments codeable as other than `NOT REPORTED` (0–8, derived)
**G2.** Is a design timeline or process diagram provided? yes / no
**G3.** Are stakeholder numbers and recruitment reported? yes / partially / no
**G4.** Is any negative or null participation outcome reported? yes / no

### 5.7 Block G — Design principle instances (RQ5)

Coded on the **same pass** as Blocks A–F. Re-reading the corpus later is not affordable within the timeline, so this block must be live from the first main-coding record.

Coders hold the eight candidate principles (§5.7.2) in view throughout and, for each record, complete the instance grid below. Most cells will be `NONE` — that is expected and is itself reportable as evidence of how rarely criterion design is documented.

#### 5.7.1 Instance grid

For each candidate principle P1–P8, code:

**`Pn_inst`: Does the record provide a usable instance?**

- `POSITIVE` — the system instantiates the principle, or something close to it, with enough detail to describe
- `PARTIAL` — instantiated in part, or asserted without procedural detail
- `NEGATIVE` — the record documents the failure the principle is meant to prevent, or an explicit decision against it
- `CONTRARY` — the record supplies evidence that the principle is wrong, harmful, or infeasible
- `NONE` — no bearing

**`Pn_ev`: Strength of what backs the instance**

- `EMPIRICAL` — outcome or process data reported
- `DESCRIPTIVE` — described, no evidence
- `ASSERTED` — claimed in passing

**`Pn_force`: Does the record document a cost, tension, or trade-off relevant to this principle?** free text + locator, or `NONE`

**`Pn_quote`: Verbatim passage + page/line locator** for every code other than `NONE`

#### 5.7.2 Candidate principles

Provisional; expected to be revised by coding. Version any change and log it.

| ID | Working name | Design commitment addressed |
|---|---|---|
| P1 | Rubric-referenced reward | C8 ranking criterion |
| P2 | Construct-referenced judge | C8 |
| P3 | Productive-struggle guard | C8 |
| P4 | Outcome-deferred signal | C5 + C8 |
| P5 | Divergence audit | C5 + C8 |
| P6 | Criterion ownership | C7 governance |
| P7 | Negative exemplar set | C8 |
| P8 | Criterion provenance | C7 + reporting |

P8 subsumes the participation provenance statement. It is a principle, not a separate contribution — see §7.8.

#### 5.7.3 Handling `CONTRARY`

`CONTRARY` codes are the most valuable output of this block and the easiest to suppress unconsciously. A principle contradicted by corpus evidence must be **revised or dropped**, and the revision reported. Extract all `CONTRARY` passages verbatim into a dedicated file alongside the `REVERSED` exemplars, and review that file before finalising the principle set.

#### 5.7.4 Scope discipline

Instances are recorded only where they bear on a **learning construct** or on **who holds authority over the criterion**. Records describing model behaviour, benchmark scores, or optimisation technique alone are coded `NONE`, however technically relevant they appear. This mirrors the CFP's out-of-scope rule and prevents the principle set drifting into ML methodology.

---

## 6. Screening and coding procedure

1. **De-duplicate** across databases; then de-duplicate at project level per E4.
2. **Title/abstract screening** — two independent screeners, all records. Liberal inclusion at this stage: when in doubt, advance to full text.
3. **Full-text screening** — two independent screeners against §4.
4. **Pilot coding** — 15 records, both coders, full codebook. Discuss all discrepancies. Revise codebook; **version it and record the changes**. Pilot records are re-coded under the final version.
5. **Main coding** — primary coder codes all records; second coder independently double-codes a random **20%** (minimum 15 records).
6. **Adjudication** — a third reader resolves unreconciled disagreements; if unavailable, disagreements are recorded and reported rather than forced.

### 6.1 Reliability

Report **Cohen's κ per variable block**, not a single pooled figure. Thresholds:

- κ ≥ 0.80 — proceed
- 0.60 ≤ κ < 0.80 — clarify the definition, re-pilot that variable
- κ < 0.60 — the variable is not reliably codeable; either drop it or report it descriptively with the κ disclosed

For skewed variables (`Cn_rev` will be heavily skewed toward `NONE`/`NOT REPORTED`), also report **percentage agreement and prevalence-adjusted bias-adjusted kappa (PABAK)**, since κ is unstable under extreme marginals. Reviewers at LAK will notice if this is omitted.

---

## 7. Analysis plan

Specified in advance; deviations to be reported as post hoc.

1. **Descriptive distribution** of `Cn_open` across C1–C8 — the headline figure. Stacked bar, commitments on the x-axis.
2. **Count of `REVERSED` codes** across the corpus. This single number is the paper's rhetorical centre.
3. **Cross-tabulation** of D1 (Arnstein rung) × D2 (phase of first involvement).
4. **Distribution of E1** outcome proxy types; proportion coded `ILO`.
5. **Temporal trend** 2019–2026: is reported depth increasing? Report as description only — the corpus does not support causal inference.
6. **RQ4 subset** — descriptive only; expect n < 20.
7. **Reporting-quality distribution** (G1) — establishes the case for the provenance principle.
8. **Principle warrant table** (see §7.8) — the bridge from review to contribution.

No inferential significance testing. The corpus is a purposive sample of a bounded literature, not a probability sample; state this explicitly.

### 7.8 From coded instances to stated principles

Each principle is assembled into van den Akker form, with the *because* clause drawing on two distinct warrant sources:

- **External warrant** — the learning-science evidence (preference–learning divergence, feedback effects, desirable difficulties, Goodhart drift). This is the primary basis and is independent of the corpus.
- **Corpus warrant** — `POSITIVE` and `NEGATIVE` instances from Block G, illustrating that the problem occurs in published LA practice and showing what an instantiation looks like.

Produce a summary table for the paper: principle × instance counts by code × external warrant citations × documented forces. This table is the single most efficient way to show reviewers that the principles are derived rather than asserted.

**Labelling decision rule, applied after coding:**

- ≥3 `POSITIVE` instances across independent projects for most principles → *design patterns* is defensible; consider upgrading the framing
- Sparse or mixed instances → retain **design principles**; state that instances illustrate rather than validate
- Predominantly `NEGATIVE` instances → still defensible as principles; the negative cases become the problem statement, and this is a legitimate and common outcome

Do not decide the label before coding. Choosing "patterns" and then failing to evidence known uses is the main foreseeable route to rejection.

---

## 8. Limitations to declare in the paper

1. Coding of accounts, not practices (§1.1) — state prominently, in both abstract and discussion.
2. Page limits constrain what authors can report; short papers are structurally disadvantaged. Report G1 separately for full vs. short papers.
3. Publication norms may discourage reporting reversals and failures, biasing `Cn_rev` downward.
4. English-language and predominantly Global North corpus — worth flagging explicitly given LAK27 is hosted in Brazil and the theme foregrounds equity and inclusion.
5. Single-discipline corpus; adjacent HCI and CSCW participatory work is excluded by scope. *BJET*, *Computers & Education* and the backward citation chase were planned but not searched (§3.2), so the corpus represents the field's two flagship venues rather than the whole literature.
6. **Automated pre-filter.** Candidates were identified by regular expression rather than by reading every record (§3.4). The control sample bounds what this misses, but it does not eliminate the risk: a paper that describes a participatory process without using any of the pattern's vocabulary would be missed by both the filter and, if unlucky, the sample. Report the control figure and treat it as an estimate, not a guarantee.
7. **Venue coverage is uneven at the boundaries.** JLA 2026 contributes only partial-year output (the volume was incomplete at harvest, August 2026). Do not read the 2026 figures as a trend.
8. **Metadata provenance is mixed.** Bibliographic records come from DBLP (LAK) and OpenAlex (JLA); abstracts come from OpenAlex, Semantic Scholar, Crossref and manual entry. Abstract wording is therefore as supplied by the indexing service, which is normally the publisher's own text but is not guaranteed to be byte-identical to it. Where an abstract is quoted or coded verbatim, verify against the publisher page.
9. The eight-commitment framework is the authors' own construction; it is argued, not empirically derived. State the argument for its completeness and invite challenge.
7. The design principles are **warranted but not validated**. No expert walkthrough or empirical trial is conducted within this study. Name prospective validation — expert walkthrough with LA designers, then a design experiment — as planned future work, and do not overclaim in the abstract.
8. Block G coding is interpretive: judging whether a system "instantiates" a principle involves more inference than the factual codes in Blocks A–F. Report Block G reliability separately and expect lower κ; if κ < 0.60, present instances as illustrative examples with both coders' readings rather than as counts.

---

## 9. Open materials

Deposit on OSF before screening: this protocol, search strings, codebook with version history, screening decisions with exclusion reasons, the anonymised coded dataset, and the analysis script. Cite the DOI in the paper.

**Blinding note:** LAK27 review is double-blind. Use an anonymised OSF view-only link in the submitted version and de-anonymise at camera-ready.

---

## 10. Timeline to 28 September 2026

| Dates | Task | Output |
|---|---|---|
| 20–22 Aug | ✅ **Done.** Corpus harvested (908 records, 100% abstracts), completeness checked, pre-filter run | `jla.json`, `lak.json`, `raport.csv`, `kandydaci.csv`, `kontrola.csv` |
| 23–24 Aug | Register v1.2 on OSF; **decide second-coder arrangement**; screen the 100-record control sample | OSF DOI; control result and miss-rate estimate |
| 25–29 Aug | Title/abstract screening of candidates; widen pattern and re-run if control says so | Screened set |
| 30 Aug – 3 Sept | Full-text screening; pilot code 15 **including Block G**; fix candidate principle set | Final corpus; codebook v2 |
| 4–14 Sept | Main coding, Blocks A–G; 20% double-coding | Coded dataset, κ per block |
| 8–16 Sept | Draft framework and background sections in parallel; assemble external warrant citations | §§1–3 of paper |
| 15–17 Sept | **Labelling decision point** (§7.8): principles or patterns; review `CONTRARY` file and revise the set | Final principle set |
| 15–20 Sept | Analysis, figures, findings section, principle warrant table | §§4–5 |
| 21–24 Sept | Principles in van den Akker form, notes for practitioners, limitations | §§6–8 |
| 25–26 Sept | JLA template compliance, blinding check, reference verification | Submission candidate |
| 27 Sept | Native-speaker language pass | Final |
| 28 Sept | Submit via EasyChair, well before 11:59pm AOE | — |

**Slack:** none. Corpus assembly finished on schedule despite the ACM export block. If coding overruns, do not reduce the double-coded fraction — reliability is load-bearing for reviewers, corpus breadth is not.

---

## 11. Pre-coding checklist

- [ ] Protocol registered on OSF with timestamp
- [ ] Search strings recorded verbatim with execution dates
- [ ] Both coders have read §1.1 and can articulate why `NOT REPORTED` ≠ `DID NOT HAPPEN`
- [ ] Codebook versioned; pilot revisions logged
- [ ] Locator requirement understood: no code without a page/line reference
- [ ] Positive exemplar file created for `REVERSED` passages
- [ ] Separate file created for `CONTRARY` passages (§5.7.3), and a calendar reminder set to review it before the labelling decision point
- [ ] Candidate principles P1–P8 fixed and versioned before main coding begins — the set may be revised by coding, but not silently
- [ ] Both coders can state the §5.7.4 scope rule: no instance without a learning construct or an authority question
- [ ] External warrant citations located and verified (Deslauriers et al. 2019; Kluger & DeNisi 1996; Bjork & Bjork; sycophancy literature; van den Akker 1999) — verify all before drafting
- [ ] JLA template downloaded and confirmed working before drafting begins
