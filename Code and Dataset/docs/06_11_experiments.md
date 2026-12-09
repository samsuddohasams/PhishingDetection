# Running the experiments (notebooks 06–11)

Everything from the frozen dataset to the numbers in the paper. Written for
Google Colab; nothing here is Colab-specific except the Drive mount and the
secrets manager.

---

## The one rule

**Notebook 06 is the only notebook that may create the pool, the splits or the
manifest. Everything else reads them and verifies both hashes on load.**

Two hashes identify a corpus:

| Hash | Covers | Value for the released corpus |
|---|---|---|
| content | the emails themselves | `126026391b2b78ae` |
| splits | the train/val/test assignment | `904b162cf7e7e8f8` |

Every metrics row carries both. A result whose hash does not match these two is
not comparable to anything in the paper, and the analysis notebook refuses to
average across hashes rather than quietly mixing them.

If you re-run 06, you get a new content hash and **every downstream result is
invalidated**. Re-run it only if the dataset genuinely changed.

---

## Order and cost

Run 06 first and 10 last. 07, 08, 09 and 11 are independent of each other.

| # | Notebook | Runtime | Needs | Writes |
|---|---|---|---|---|
| 06 | `06_freeze.ipynb` | ~3 min | CPU | pool, splits, manifest, `phish_common.py` |
| 07 | `07_baselines.ipynb` | ~25 min | CPU | `metrics_N2_*`, `preds_classical_*` |
| 08 | `08_encoders.ipynb` | 2–7 min per fold per encoder | **GPU** | `metrics_N3_*`, `preds_encoder_*` |
| 09 | `09_llm_detectors.ipynb` | ~1 h per open model | **GPU** | `metrics_N4_*`, `preds_llm_*` |
| 10 | `10_analysis.ipynb` | ~3 min | CPU | every `TABLE_*.csv` |
| 11 | `11_paraphrase_attack.ipynb` | ~10 min + API time | CPU (GPU optional) | `TABLE_paraphrase_attack.csv` |
| 12 | `12_statistics.ipynb` | ~8 min | CPU | `STATS_*.csv` |

07 and 08 can run side by side on one GPU runtime — 07 never touches the GPU
and they write to different files. 09 and 08 cannot: they will fight for VRAM.

**Hardware matters more than you expect.** The same encoder fold took 2.6 min
and then 6.7 min in one of our runs; the cause was an L4 in place of an A100,
not anything about the data. If your timings differ from the table by a factor
of two or three, check what GPU you were actually assigned before looking for
a bug.

---

## Setup, once per runtime

```python
DRIVE = '/content/drive/MyDrive/phishing_v2'   # change to your own folder
```

Every notebook opens with that line and nothing else needs editing. Notebook
06 writes `phish_common.py` into `DRIVE`; the others add it to `sys.path` and
import from it.

Two notebooks want API keys (11, and 09 only if you enable Group C):

**Never paste a key into a cell.** Cell contents persist in the saved notebook
and in its revision history, so a key pasted once and deleted later is still
in the file you push to GitHub. Use Colab's key icon → Secrets, add
`OPENAI_API_KEY`, and switch on notebook access. The notebooks fall back to
`getpass.getpass()`, which lives in memory only, if no secret is found.

If you have ever pasted a key into a cell: revoke it at the provider and
create a new one. Deleting the cell does not undo it.

---

## `phish_common.py` — why there is a shared module

Notebook 06 cell 2 writes it. It owns every definition the notebooks share:
the metric function, the data loaders, the leakage assertions, the
prediction-file contract.

No other notebook defines a metric of its own. That is what makes "four model
families agree within three tenths of a point" a sentence about the models
rather than an accident of four scripts each computing F1 its own way.

Note `metrics()` returns the recall key as **`rec`**, not `recall`. Reaching
for `m['recall']` raises `KeyError` several cells into a long run.

---

## The three splits, and what each one answers

| Split | Held out | Folds | Question |
|---|---|---|---|
| A `A_pair_random` | random pairs | single 70/15/15 | in-distribution ceiling |
| B `B_cluster_cv` | whole scenarios | 5 | does it generalise to new content? |
| C `C_logo` | whole generators | 4 | is it a generator fingerprint? |

Both twins of a pair always land in the same side of every split. A matched
pair split across train and test would put a near-duplicate of a test email in
training.

**Split B drops one arm, on purpose.** `cluster` is the unit B holds out; with
no `company` column present, 06 falls back to `scenario` and says so. But
`shared_grounding` twins sit in two different scenarios by design, so grouping
on scenario alone chains the corpus into one enormous block — 9 blocks with the
largest holding 93.8% of the pool, which is not cross-validation in any useful
sense. Cell 7 measures block sizes, detects that, and excludes
`shared_grounding` from split B only: 28 blocks, largest 5.4%. The arm stays in
A and C and in every per-arm breakdown.

Watch for that printout. The failure it catches is silent — the folds would
still have been produced and would still have looked fine.

**The LOGO caveat is measured, not assumed.** Whether `pair_id` is shared
across generators is a property of how the corpus was built. If each model
wrote its own version of the same `pair_id`, a LOGO fold leaves the others in
training and LOGO is optimistically biased. In this dataset `pair_id` is
generator-specific and the measured overlap is **0 in all four folds**, so LOGO
is a clean test. Cell 8 computes the overlap and writes the real number into
the manifest. An earlier version of this notebook asserted the pessimistic
version without measuring it, and the false claim reached the manifest and the
draft — which is why the check now runs.

---

## Notebook 07 — one configuration flag worth knowing

`RF_CV_FOLDS = 1`. The random forest runs on **one fold** of splits B and C,
not all of them, because it is two orders of magnitude slower to fit than the
linear models and adds little. Every other model runs all five B folds and all
four C folds.

So the random forest's out-of-distribution rows rest on a single fold and are
indicative only. Set it to `5` to put them on the same footing, and expect the
notebook's runtime to be dominated by it.

**The perturbation battery in cell 5 is a null control, not a robustness
result.** Six surface perturbations, maximum accuracy change ≈ 0.004. None of
them alters grammar or register, which is what these models actually decide on.
The one genuine positive is `strip placeholders` at 0.000 — the detectors do
not lean on the neutralisation tokens. For a real robustness test, see 11.

---

## Notebook 09 — model choice is the argument

Excluded by design: the four **generators** (Llama, Qwen, Mistral, Gemma),
because a model scoring text it wrote is not an independent reader; and both
**judges** (Phi-4, GPT-4.1), because they define the decidability tag and
scoring them against it is circular.

Olmo 3 and Granite 4.0 share neither laboratory nor role with anything else in
the pipeline. That is what licenses the strong reading of the gap between
supervised detectors and zero-shot readers: it is not an artifact of the two
judges we happened to pick.

`USE_4BIT = False`, and leave it there. Running an LLM reader in 4-bit rather
than bfloat16 shifted judge agreement by roughly 0.065 elsewhere in this
project. Every LLM number in the paper is bfloat16. Quantisation is not a free
speed-up when the output is a verdict.

Group C (an API detector) ships as `PROVIDER = 'none'`. Enable it only with a
provider that is not already a judge or a generator.

---

## Notebook 10 — how to read the two cells that matter

### Cell 4, the twin-splitting diagnostic

This is the paper's central result and it reads backwards from the usual
convention.

On matched pairs that two independent judges cannot separate, the text does not
carry the intended distinction. A detector that separates them anyway is using
something other than deception. **High accuracy in the "judges cannot
separate" row is a red flag, not a good result.** The cell prints that warning
itself, and on our data every supervised model triggers it.

### Cell 8, the register probe ladder

The probes are ordered by how much structure they keep and how little content:

- **shape** — every letter collapsed to a case marker; no word survives
- **syntax skeleton** — grammatical frame kept, every content word deleted
- **function words only** — the closed-class vocabulary

Whatever these reach is reachable without reading a single topic word. On our
data the syntax skeleton alone reaches 0.873 — 77% of the signal available from
full text.

The per-generator rows separate two explanations. Roughly equal values across
the four means this is how instruction-tuned models write deception in general;
one standing out means that model has a fingerprint and split C is the one that
matters most.

Cell 2 refuses to mix freeze hashes. If it warns that more than one is present,
filter before reporting anything.

---

## Notebook 11 — run cell 6 before you believe cell 5

Two outcomes would both be publishable, and they are indistinguishable in cell
5 alone:

- accuracy collapses → the style signal is adversarially removable, and an
  attacker who runs phishing through a rewriter defeats these detectors;
- accuracy holds → either the signal is robust, **or the rewrite simply failed
  to neutralise register**.

Cell 6 tells them apart by re-running the style probe on the rewritten text. On
our data it fell 0.831 → 0.762, about a fifth of the signal above chance, so the
rewrite partly worked and cell 5 is a valid test. Had the probe not moved, cell
5 would have measured nothing at all.

Two things make this an attack rather than a different email. The rewriter is
**never told the label**, so it cannot shift content toward either class; and
cell 4 verifies the placeholders and the length survived, because an attack
that deletes the request is not an attack. Placeholder retention was LINK 0.987,
ATTACHMENT 0.977, EMAIL 0.933; median length ratio 0.77.

**Read the recall column, not accuracy.** A detector that keeps its
false-positive rate while losing recall is failing in the direction that
matters: the phishing gets through and legitimate mail is untouched. On our data
accuracy fell 3–7 points while recall fell 9–14.

Cell 7 retrains ModernBERT from scratch, because 08 retains no weights. Its row
is a comparably-trained model, not literally the fitted model from the split-A
table.

---

## Troubleshooting

| Symptom | Cause |
|---|---|
| `KeyError: 'recall'` | the key is `rec`; see `phish_common.metrics()` |
| hash mismatch on load | 06 was re-run, or `DRIVE` points at an older folder |
| cell 2 of 10 warns about multiple hashes | results from two different freezes are present; filter |
| split B has 9 blocks, largest >90% | the `shared_grounding` exclusion did not apply — check cell 7's printout |
| LOGO overlap > 0 | your corpus shares `pair_id` across generators; the LOGO numbers are then optimistically biased and must be reported that way |
| encoder folds 3× slower than the table | check which GPU you were assigned |
| `CUDA out of memory` in 08 or 09 | lower `LLM_BATCH` / the encoder batch size; do not enable 4-bit to fix it |
| LLM verdicts shifted by ~0.06 | `USE_4BIT` was left on |
| random forest B/C look noisy | `RF_CV_FOLDS = 1`; it is one fold |

## Reproduction checklist

1. `06` → confirm content hash `126026391b2b78ae`, splits hash `904b162cf7e7e8f8`
2. `06` → confirm 28 blocks, largest 5.4%, and LOGO overlap 0
3. `07`, `08`, `09` in any order
4. `10` → confirm one hash only, then read cells 4 and 8
5. `11` → cell 6 before cell 5
6. `12` → intervals and tests

Outputs are retained in the released notebooks on purpose: the printed
diagnostics are part of the evidence, not noise to be cleared.
