# Cleaning, gating and judge validity (notebooks 03, 05a–05c, 13)

The notebooks between generation and freezing, plus the two that establish
whether the labels mean anything. These produce §6 and §10 of the paper.

---

## 03 — Clean and gate

**The step that was missing from an earlier release.** `06_freeze.ipynb`
opens `dataset_v3_clean.csv`; this notebook is what writes it.

**CPU, ~10 min.** Input `dataset_v3_textonly.csv` (18,000 rows) → output
`dataset_v3_clean.csv` (15,555 rows) + `validation_report.json`.

| dropped | n |
|---|---|
| status not `ok` | 3 |
| residual `[PLACEHOLDER]` scaffolding | 1,522 |
| outside 20–400 words | 0 |
| exact duplicate text | 0 |
| matched twins orphaned by the above | 920 |

**The orphan rule is the one that matters.** If a twin is dropped for any
reason, its partner goes too. A half-pair is an unmatched email wearing a
matched label, and every pair-level measurement downstream would then be
computed over a pool that is not actually paired.

### Neutralisation happens here, and it is not absolute

Cell 4 replaces URLs with `[LINK]` and addresses with `[EMAIL]` by regular
expression. Afterwards the statistics report **5 of 15,555 rows still
matching a URL-or-address pattern** — fragments the expressions miss. Report
the count; do not claim the corpus is free of them.

### One thing deliberately switched off

`pair_token_normalized` reads `skipped`. The commented-out block would have
stripped `[LINK]` from a twin when only one of the pair carried it, so token
presence could not become a label cue. We left it off after measuring the
cue: the gate scores token presence at **0.531**. `[LINK]` sits in 59% of
phishing and 50% of legitimate emails; `[ATTACHMENT]` in 28% versus 29%.

The normalisation would have altered generated text to remove almost
nothing. **If you re-run this on another corpus, check the gate first** and
uncomment the block if token presence clears 0.6.

### Reading the two tables

The gate (cell 6) runs three nuisance probes on the matched arm. All should
sit near 0.5: token presence 0.531, length 0.527, generator identity 0.500.
Anything above 0.6 means the corpus needs fixing, not reporting.

Cell 7 measures the topic shortcut. The arms differ in size by more than
tenfold, so the final cell repeats it at equal size — **quote the equal-size
figures**, since the full-size matched number benefits from five times the
training data:

| arm | subject only (equal size, n=909, 5 draws) |
|---|---|
| `topic_confounded` | 0.951 |
| `matched` | 0.842 |
| `shared_grounding` | 0.837 |
| `unmatched` | 0.787 |

`topic_confounded` is built the conventional way on purpose. Its score is
the measurement the benchmark exists to make, not a result.

One number worth noticing in the output: **`urgent` appears in 33% of
phishing subjects and 1% of legitimate ones.** Topic is controlled and that
asymmetry is still there. It is register, and it is why the probes later in
the pipeline find what they find.

---

## 05a — Calibration attempt 1, phishing_pot (WITHDRAWN)

Released because the paper reports the attempt as a finding, **not because
its numbers should be used.** Result: recall 0.742, FPR 0.062. Withdrawn.

The labels do not mean what the comparison needs. In phishing_pot,
"phishing" means *arrived unsolicited at a honeypot address*, which lumps
deception with bulk marketing: **62% of the phishing-labelled messages carry
an unsubscribe footer and only 18% contain credential-seeking language.**

The inspection cell makes it concrete. The "phishing the judge called
legitimate" samples are a hearing-aid advertisement, a weight-loss promotion
and a cat-food discount. The judge was right about all of them; it was
scored wrong because the label was wrong.

What survives the withdrawal: the Enron side, FPR 0.062, where the false
positives are largely *justified* — a genuine internal access-request
notification carrying a corporate link, a real email containing plaintext
passwords. **Real business mail contains text that reasonably reads as
phishing.** That observation matters for interpreting every false-positive
rate in the paper.

---

## 05b — Calibration attempt 2, Nazario vs Enron

**GPU, ~35 min**, resumable. Replaces 05a on a corpus whose labels mean what
they say: curated credential-harvesting phishing (brand impersonation,
2005–2007) against real Enron business mail.

**Result: Phi-4 recall 0.841, FPR 0.061.**

It establishes that Phi-4 recognises unambiguous phishing and does not
over-flag real business mail. It does **not** establish anything about
subtle targeted phishing, which is what our corpus contains. This is brand
impersonation, not BEC — a floor check.

### The caveat that turns this into a finding

A **source probe** — logistic regression over function-word frequencies
only, no content words — separates the two collections at **0.968**.
Harmonising casing, punctuation and URL handling does not reduce it.

A judge scored on this pairing is rewarded partly for identifying which
corpus a message came from. Both judges' absolute numbers here are inflated
by an unknown amount, so the attempt cannot calibrate a judge in absolute
terms. It *can* rank two judges, because a style shortcut available to one
reader is available to both — which is what 05c does.

### Configuration

`BATCH = 10`, `MAXLEN = 896`: these emails are roughly twice the length of
the synthetic ones and 10 fits a 22 GB L4. The run aborts if more than 2% of
verdicts come back blank, catching a bad batch size in the first 200 emails
rather than an hour in.

`gen_safe` retries **outside** the `except` block so the failed batch's
tensors are released before the halved retry allocates; retrying inside the
handler frees nothing and the OOM cascades. A single email that still fails
raises rather than returning a blank — a silent blank would be counted as a
disagreement later.

---

## 05c — Head-to-head: GPT-4.1 vs Phi-4

**CPU + network, ~3 min, ~$2.60.** The run §6.6 of the paper rests on.

GPT flags 22% of our *synthetic* legitimate emails where Phi-4 flags 2%. Is
GPT detecting deception Phi-4 misses, or over-flagging? Synthetic data
cannot answer it — the labels are what is in question. So both judges are
compared on **real email with externally assigned labels**: the same 2,995
Nazario/Enron emails, byte-identical prompt, per-email.

| | recall | FPR | balanced |
|---|---|---|---|
| Phi-4 | 0.844 | 0.061 | 0.892 |
| GPT-4.1 | **0.987** | **0.014** | **0.987** |

The decisive number: they disagree on **306** of the 2,995, and because the
labels are external each disagreement has a known answer — **GPT-4.1 is
right on 96.4%, Phi-4 on 3.6%.**

05b's source-probe caveat still applies to the absolute figures. It does not
explain the disagreement split: a shortcut available to both readers cannot
produce 27-to-1. Inter-judge κ is **0.796** here against 0.599 on our
synthetic corpus, which locates the ambiguity in our emails rather than in
the readers.

### What follows for the corpus

GPT's FPR is 0.014 on real business mail and 0.218 on our legitimate class.
Sixteenfold, concentrated by scenario: `credential_reset` 0.534,
`esign_request` 0.448, `mailbox_quota` 0.421, `vpn_reconfig` 0.393,
`mfa_enrollment` 0.379.

GPT does not over-flag *real* link-bearing benign mail — 21 of 1,500 Enron
emails, with Phi-4 agreeing on 16 of those. So something separates our
legitimate emails from real benign mail on the same topics.

Two things are true at once, and the gap is the paper's point. Our labels
are right about **intent**: these were generated with a benign goal. GPT is
right about the **text**: stripped of headers, sender and destination URL, a
benign MFA reminder and a credential-harvesting attack are near-identical
artifacts — both name a security measure, supply a link, ask the reader to
act. The distinguishing evidence is exactly what the threat model removes.

In security-adjacent scenarios **intent is not recoverable from text**.
Better prompting cannot fix that; it is a property of the scenarios.

### The final cells

The pair-level outcome breakdown for both judges shows **opposite failure
modes**: Phi-4 clears both twins 28.3% of the time, GPT flags both 22.5%.
And the human-audit three-way gives agreement with our assigned labels of
GPT 0.638, human auditor 0.569, Phi-4 0.466 on 58 comparable emails —
**the human audit is not a gold standard for adjudicating the judges
either.**

---

## 13 — User study pilot

**CPU, ~5 min** for Part A. Part B runs once responses are collected.

Part A picks 20 emails and writes `items_key.csv` (the answer key — keep
private), `form_items.json` and `exclude_clusters.csv`. Part B reads the
downloaded responses and prints the tables.

6 judge-confirmed phishing, 4 **disputed** phishing (label says phishing,
judge said legitimate), 10 legitimate — each matched to a phishing scenario
at a *different company*. No two items from the same pair; each phishing item
a different scenario; generators rotated.

The disputed four are the point. If blind readers separate them and detectors
do too, the labels are fine. If readers sit near chance while detectors score
1.00, the detectors are using something readers cannot see.

**Twins are never shown to the same participant**, so this yields flagging
rates, not pair discrimination. The paper's 0.545 is a flagging rate; a
pair-level figure is not computable from this instrument.

### Two exclusions, both in the form

An attention-check item (`E00`, answer: definitely legitimate) and a direct
question about AI-tool use. Part B drops anyone failing the first or
answering yes to the second. Thirteen responded; eleven remain. At n=11 the
per-group intervals span roughly 20 points — every number is a pilot point
estimate.

### `exclude_clusters.csv` matters downstream

The 20 items' company+scenario combinations are written out so the detector
compared against humans is never trained on those topics. The user-study
detector was refit on 5,307 rows after applying it. **Its numbers are not
the paper's headline figures.** That file is generated, not audited — the
paper lists this as a limitation.

### Provenance

Part A reads `judged.csv`, built from the **cleaned pre-freeze corpus**
(15,729 rows at the time) plus the Phi-4 verdicts — not from the split-A test
set and not from the post-regeneration corpus. Reuse it after a re-freeze and
the items will differ.

Cell A3 also excludes emails with a **deleted-link gap** — where a URL was
removed outright rather than replaced by `[LINK]`, leaving "visit  to
continue". Those read as broken rather than suspicious and would have
measured the wrong thing.

---

## A note on saved outputs

Three inspection cells in 05a, 05b and 05c print real Enron email bodies
verbatim, including named individuals' addresses and, in one message,
plaintext passwords. **Their outputs are cleared in the released
notebooks.** The corpus is public and widely used, but republishing those
excerpts in a repository is not needed to reproduce anything — re-run the
cells locally to read them. Every other cell keeps its output, because the
printed diagnostics are part of the evidence.
