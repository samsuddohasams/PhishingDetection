# Phishing Detection

**A benchmark dataset and detection pipeline for LLM-generated phishing email**

Course project submission.

---

## Team

| Name | Role | Affiliation | Email |
|---|---|---|---|
| *Md Samsuddoha* |*Department of Computer Science, University of Alabama* | *msamsuddoha@crimson.ua..edu* |
| *Md Safayat Hossen* | *Department of Computer Science, University of Alabama* | *mhossen11@crimson.ua..edu* * |

*Supervisor:* *Dr. Tu Le, Assistant Professor, Department of Computer Science, University of Alabama*

---

## What this project is about

Phishing-detection datasets have a hidden problem. In almost all of them the
phishing emails and the legitimate emails are about **different things** —
phishing talks about passwords, invoices and account suspensions; legitimate
mail talks about meetings and project updates. A model trained on such a
dataset can score very highly without learning anything about deception. It
just learns the topics.

We built a dataset designed to remove that shortcut, and then measured what a
detector learns once the shortcut is gone.

### The core idea: matched pairs

Every phishing email has a **twin**. The two emails share the same company,
the same people, the same scenario, the same format and the same persuasion
technique. **The only difference is intent** — one is trying to deceive the
reader, the other is not.

If topic were the only signal, a detector should be unable to tell the twins
apart. So any accuracy it still achieves must come from something else, and
finding out *what* is the point of the project.

### What we found

**Removing the topic shortcut works, but is not enough.** On a deliberately
topic-confounded version of the data, a classifier reaches 0.961 accuracy
**from the subject line alone**. Matched pairing drops that to 0.828.

**A second shortcut survives: register.** We tested this with probes that
delete content progressively. A probe that keeps only the grammatical skeleton
— **every content word deleted** — still reaches 0.873. That is 77% of the
signal available from the full text. What the detectors are reading is
*style*: sentence shape, punctuation, urgency markers. Not deception.

A concrete example from the data: the word *urgent* appears in **33% of
phishing subject lines and 1% of legitimate ones**, even though the topics are
matched.

**On genuinely ambiguous pairs, detectors succeed where readers cannot.** We
used two independent LLM judges (Phi-4 and GPT-4.1) to find pairs where the
text does not carry the intended distinction. On the 88 test pairs that
*neither* judge can separate:

- supervised detectors: **0.72 – 0.90**
- two uncontaminated LLMs that took no part in building the data: **0.25 – 0.28**

0.25 is the ceiling for reading nothing at all, so the second group performs at
the level of a coin flip while the first group still separates the twins. That
gap is the project's central result.

**The style signal is removable by an attacker.** We had a separate model
rewrite held-out emails in a neutral corporate register, preserving every
factual claim and every request, and never telling it the label. Detector
**recall fell 9 to 14 points** across every architecture. A real attacker who
runs their phishing through a rewriter would defeat these detectors.

**Humans find the same pairs hard.** In a pilot with 11 blind readers,
clear-label accuracy was 0.693, and people called 37% of legitimate email
phishing.

---

## The dataset

| | |
|---|---|
| Total emails | 15,555 |
| Trainable pool | 13,649 |
| Matched pairs | 4,985 |
| Generators | Llama 3.1 8B, Qwen2.5 7B, Mistral 7B v0.3, Gemma 2 9B |
| Scenarios | 28 |
| Companies / recipients | 15 / 75 |
| Persuasion techniques | 6 |
| Content | subject and body only — no headers, no sender address |

**Four arms**, each answering a different question:

| Arm | n | What it is for |
|---|---|---|
| `matched` | 9,970 | the twins — the main instrument |
| `unmatched` | 2,770 | same generator, no pairing |
| `shared_grounding` | 909 | same company, different scenario |
| `topic_confounded` | 1,906 | built the *conventional* way, as a control |

`topic_confounded` is **deliberately bad**. It exists to measure the shortcut
that other datasets contain, and it must never be used to train a detector.
It is flagged `diagnostic_only=True` in the data.

**The dataset is frozen.** Every result carries two hashes, and the analysis
code refuses to mix them:

| Hash | Value |
|---|---|
| content | `126026391b2b78ae` |
| splits | `904b162cf7e7e8f8` |

---

## Repository layout

Everything is inside `Code and Data/`.

```
PhishingDetection/
└── Code and Data/
    ├── notebooks/
    │   ├── 01_generate_dataset.ipynb    generation: 4 models, 4 arms
    │   ├── 02_regenerate_v3.ipynb       prompt fixes for weak scenarios
    │   ├── 03_clean_and_gate.ipynb      cleaning + the shortcut gate
    │   ├── 04_judge_phi4.ipynb          judge 1 (open-weight, local)
    │   ├── 05_judge_gpt41.ipynb         judge 2 (API)
    │   ├── 05a_judge_calibration_phishingpot.ipynb   attempt 1 (withdrawn)
    │   ├── 05b_judge_calibration_nazario.ipynb       attempt 2
    │   ├── 05c_judge_headtohead.ipynb   comparing the two judges
    │   ├── 06_freeze.ipynb              pool, splits, manifest
    │   ├── 07_baselines.ipynb           TF-IDF + LR / SVM / NB / RF
    │   ├── 08_encoders.ipynb            DeBERTa, ModernBERT, RoBERTa
    │   ├── 09_llm_detectors.ipynb       zero-shot: Olmo 3, Granite 4.0
    │   ├── 10_analysis.ipynb            the probe ladder and pair diagnostic
    │   ├── 11_paraphrase_attack.ipynb   the attack on the register signal
    │   ├── 12_statistics.ipynb          confidence intervals, significance
    │   └── 13_user_study.ipynb          item selection + response analysis
    │
    ├── data/
    │   ├── dataset_v3_full_tagged.csv   15,555 rows, all arms + judge tags
    │   ├── dataset_v3_pool.csv          13,649 rows, trainable pool
    │   ├── dataset_v3_clean.csv         input to 06
    │   ├── dataset_v3_textonly.csv      raw generation output, input to 03
    │   ├── splits_v3.json               the three split schemes
    │   ├── freeze_v3_manifest.json      hashes, composition, policies
    │   └── validation_report.json       the cleaning + gate report
    │
    ├── results/
    │   ├── stats/        confidence intervals and significance tests
    │   ├── metrics/       per-model, per-split metrics
    │   ├── tables/        the analysis tables
    │   └── preds/         per-email predictions (70 files)
    │
    ├── docs/
    │   ├── 01_generate_dataset.md   generation configuration and process
    │   ├── 02_regenerate_v3.md      what was regenerated, and the caveat
    │   ├── 03_05_validity.md        cleaning, the gate, judge calibration
    │   ├── 04_05_judging.md         the judge prompt and agreement
    │   └── 06_11_experiments.md     running the experiments end to end
    │
    ├── scripts/
    │   ├── phish_common.py          shared module — metrics, loaders, checks
    │   ├── make_strict_stratum.py   adds the strict difficulty tag
    │   └── make_figures.py          regenerates the report figures
    │
    ├── figures/                     fig1 … fig6
    │
    └── user_study/
        ├── instrument.md            the questionnaire
        ├── items_key.csv            the 20 items and answer key
        ├── results_summary.md       aggregate results
        └── per_item.csv             per-item rates
```

> **Note on the folder name.** `Code and Data` contains spaces, which breaks
> naive shell commands. Quote the path (`cd "Code and Data"`) or rename it to
> `code_and_data` if you hit problems.

---

## How to run it

Everything runs in **Google Colab**. Each notebook opens with one line to edit:

```python
DRIVE = '/content/drive/MyDrive/phishing_v2'   # change to your folder
```

### To reproduce the results from the released dataset

Run **06**, then **07 / 08 / 09** in any order, then **10**, **11**, **12**.

Read [`docs/06_11_experiments.md`](docs/06_11_experiments.md) first. It covers
the hash discipline, the three splits, and four configuration flags that change
results.

### To rebuild the dataset from scratch

Run **01, 02, 03, 04, 05**, then **06**. Budget about **6.5 GPU-hours** for
generation on an L4.

### Runtimes

| Notebook | Time | Hardware |
|---|---|---|
| 01 generation | ~6.5 h | GPU (L4) |
| 02 regeneration | ~2 h | GPU |
| 03 clean and gate | ~10 min | CPU |
| 04 / 05 judging | ~1 h / ~5 min | GPU / CPU + API |
| 06 freeze | ~3 min | CPU |
| 07 baselines | ~25 min | CPU |
| 08 encoders | 2–7 min per fold | GPU |
| 09 LLM detectors | ~1 h per model | GPU |
| 10 analysis | ~3 min | CPU |
| 11 attack | ~10 min + API | CPU |
| 12 statistics | ~15 min | CPU |

### Important

**Do not re-run 06 unless the dataset actually changed.** It is the only
notebook allowed to create the pool and splits. A new freeze produces a new
content hash, and every earlier result becomes incomparable.

**API keys go in Colab's secrets manager**, never in a cell. Open the key icon
in the left sidebar, add `OPENAI_API_KEY`, and switch on notebook access. Cell
contents are saved in the notebook file and its revision history, so a key
pasted once and deleted later is still in the file.

---

## Things a reader should know

We think these matter more than the headline numbers.

**High accuracy on hard pairs is a defect, not a score.** Notebook 10 prints
this warning itself. If a model separates pairs that independent readers
cannot, it is using something other than deception. Anyone building on this
dataset who tops that row has found the same confound, not beaten it.

**The legitimate class is the weaker side in security scenarios.** GPT-4.1
reads 53% of our legitimate `credential_reset` emails as phishing. It is not
wrong about the text: once you remove headers, sender and the destination URL,
a genuine multi-factor-authentication reminder and a credential-harvesting
attack are nearly the same artifact. Both name a security measure, supply a
link, and ask the reader to act. In these scenarios intent is simply not
recoverable from text.

**Our prompts are not symmetric between the two intents.** The phishing prompt
requires an explicit deceptive request; the legitimate prompt forbids asking
for credentials. Both were added to fix label quality, and both probably sharpen
the style difference we then measure. This is a real candidate explanation for
part of the register signal.

**The regeneration improvement is not cleanly attributable.** We regenerated
the scenarios that scored worst, which means they were selected *because* they
scored badly — such a group tends to improve on any re-run. The controls bound
measurement drift but do not isolate the prompt change.

**The random forest ran one fold** of splits B and C, not all of them. Its
out-of-distribution numbers are indicative only.

**The decidability tags are easy to misread.** `pair_decidable_both` is true
when **both** judges separate a pair, so its negation means *at least one*
judge failed — not *neither*. For the strict version run
`scripts/make_strict_stratum.py`, which adds `pair_neither_discriminates`. We
misread our own column for several weeks; the analysis code now asserts that
every judge scores 0.000 on the strict stratum.

---

## Data not included here

Three notebooks (`05a`, `05b`, `05c`) read **real** email — the Enron corpus,
the Nazario phishing corpus and `phishing_pot` — to check whether our judges
work on genuine mail. Those corpora are not redistributed in this repository.
Download them from their original sources if you want to re-run those
notebooks.

Raw per-respondent user-study answers are also not included. With 11
participants from one social circle, individual answer patterns are
identifiable. The aggregates are in `user_study/`.

> **If this repository is public on GitHub**, check that none of the following
> ended up inside `Code and Data/`: `typeB_*_vs_enron.csv`,
> `judge_nazario_judged.csv`, `judge_typeB_judged.csv`,
> `judge_realemail_headtohead.csv`, or `user_study/responses.csv`. The first
> four contain real email bodies, including one message with plaintext
> passwords; the last contains the raw study responses.

---

## Ethics

Every email in the dataset is generated. No real person or organisation is the
subject of any of them, and company and staff names are invented. Links,
attachments and addresses are replaced by the placeholders `[LINK]`,
`[ATTACHMENT]` and `[EMAIL]`. The substitution is pattern-based and not
perfect — 5 of the 15,555 emails still contain a URL-like fragment.

The project is defensive in aim: the point is to show that detectors trained on
this kind of data learn a shallow signal, and that the signal can be removed by
an attacker. The generation code is included because the label quality cannot
be checked without seeing the prompts, and because the capability it
demonstrates is already available to anyone with an API key.
