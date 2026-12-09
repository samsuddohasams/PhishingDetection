# Running `01_generate_dataset.ipynb`

Builds the matched-pair phishing / legitimate email corpus: four arms, four
open-weight generators, subject and body only.

---

## Before you start — three things that matter

**Running this does not reproduce the released dataset.** Generation samples
at temperature 0.8. A re-run produces different text and therefore a different
content hash. The released corpus is pinned at `126026391b2b78ae`, and every
number in the paper is tied to that value. Use this notebook to understand how
the corpus was built, or to build your own on the same design — not to
regenerate ours. If you want our exact data, download it; don't rebuild it.

**Generation ran in 4-bit NF4 quantisation**, float16 compute. This is not a
detail you can ignore: the paper reports that the same quantisation choice
shifts an LLM judge's verdicts by about 0.065. Generating at full precision
will give you a materially different corpus.

**Do not regenerate `grounding.json`.** Every pair identifier is tied to the
personae in that file. `REGEN_GROUNDING=True` rebuilds them and invalidates
every identifier, every split and every result downstream. The default is
`False`; leave it there unless you are deliberately starting a new corpus.

---

## Prerequisites

| | |
|---|---|
| GPU | 16 GB minimum, 24 GB comfortable. Batch size auto-scales. |
| Disk | ~250 MB for the JSONL output |
| Hugging Face | an account, plus **accepted licences for Llama 3.1 and Gemma 2** — both are gated and the run fails at model load without them |
| Runtime | Colab with Drive mounted, or adapt `OUT_DIR` for a local run |

Batch size comes from `auto_batch()`: 8 below 18 GB, 16 below 30 GB, 32 above.
A 24 GB card gets 16, which is what our run used.

---

## Configuration reference

Everything is in **cell 3**. The defaults reproduce our run's structure.

### What to run

| Setting | Default | Effect |
|---|---|---|
| `PILOT` | `False` | `True` runs a ~60-email smoke test per arm. Use it first. |
| `PILOT_N` | `60` | Size of that smoke test. |
| `RESET` | `False` | `True` **deletes existing JSONL** and starts over. Leave `False`; the runners resume by skipping identifiers already written. |
| `RUN_ALL` | `True` | `False` runs only `ACTIVE_GENERATOR`, useful for splitting the job across sessions. |
| `ACTIVE_GENERATOR` | `'llama'` | Which single generator, when `RUN_ALL=False`. |
| `BATCH_OVERRIDE` | `None` | Force a batch size instead of auto-scaling. Lower it if you hit OOM. |
| `REGEN_GROUNDING` | `False` | See the warning above. |
| `ARMS` | all four | Drop entries to build a subset. |

### Sizes

| Setting | Default | Produces |
|---|---|---|
| `UNMATCHED_N` | 3000 | total A2 emails across all generators |
| `SHARED_PAIRS` | 500 | total A3 *pairs*, so 1000 emails |
| `CONFOUNDED_N` | 2000 | total diagnostic-arm emails |
| `COMPANIES_PER_ORG` | 3 | × 5 org types = 15 companies, × 5 roles = 75 personae |

The matched arm has no size knob: it is the full cross-product of 20 scenarios
× 5 org types × 3 companies × 5 roles = **1500 pairs per generator**, 3000
emails. Four generators gives 12,000 matched emails before cleaning.

### Models

Revisions are pinned to the Hugging Face commits recorded at generation time.
The original run requested `main`, which moves; the SHAs make the config
reproducible.

| Key | Repository | Revision |
|---|---|---|
| `llama` | `meta-llama/Llama-3.1-8B-Instruct` | `0e9e39f2…` |
| `qwen` | `Qwen/Qwen2.5-7B-Instruct` | `a09a3545…` |
| `mistral` | `mistralai/Mistral-7B-Instruct-v0.3` | `c170c708…` |
| `gemma` | `google/gemma-2-9b-it` | `11c9b309…` |

`GROUNDING_MODEL = 'qwen'` generates the companies and personae.

### Decoding

```python
GEN        = dict(temperature=0.8, top_p=0.9,  max_new_tokens=400, do_sample=True)
GEN_GROUND = dict(temperature=0.9, top_p=0.95, max_new_tokens=300, do_sample=True)
```

`SEED_BASE = 20261115` seeds each batch deterministically from a hash of the
first email identifier in it. This makes a *resumed* run consistent with
itself; it does not make two fresh runs identical, because sampling still
differs.

---

## Process

**1. Smoke test first.** Set `PILOT=True` and `RUN_ALL=False`, run every cell.
Five minutes, and it catches the two failures that otherwise waste an hour:
a gated-model refusal and an OOM at the chosen batch size.

**2. Check the grounding.** Cell 8 prints `grounding: 15 companies, 75
employees`. If it says *using existing* and you expected a rebuild, that's the
cache — correct behaviour.

**3. Full run.** Set `PILOT=False`, `RUN_ALL=True`, `RESET=False`. Run cell 10.
Progress prints per batch as `[gen] n/total | rate em/s`.

**4. Resume after a disconnect.** Re-run cell 10. Each runner reads the
existing JSONL and skips identifiers already present, so you lose at most the
batch in flight. Do not set `RESET=True` to "clean up" — that discards
completed work.

**5. Health check.** Cell 11. See below for what to look for.

**6. Merge.** Cell 12 writes `dataset_raw_generated.csv`. This is **raw
generation output, not the released dataset** — cleaning, neutralisation,
deduplication, the length filter and the balancing of the diagnostic arm all
happen afterwards in `N1_freeze`, which is also where the content hash is
computed.

---

## Runtime

Measured on a 24 GB L4 at batch 16, for the full 4,500 emails per generator:

| Generator | Throughput | Time |
|---|---|---|
| Qwen 2.5 7B | 1.27 em/s | ~60 min |
| Gemma 2 9B | 0.86 em/s | ~87 min |
| Llama 3.1 8B | 0.72 em/s | ~104 min |
| Mistral 7B v0.3 | 0.55 em/s | ~136 min |
| **Total** | | **≈ 6.5 GPU-hours** |

Split it across sessions with `RUN_ALL=False` and one generator at a time if
your runtime limit is shorter than that.

---

## Output

```
OUT_DIR/
  grounding.json                    15 companies, 75 personae (cached)
  emails_<gen>.jsonl                matched
  emails_unmatched_<gen>.jsonl      unmatched
  emails_shared_<gen>.jsonl         shared_grounding
  emails_confounded_<gen>.jsonl     topic_confounded
  dataset_raw_generated.csv         merged, pre-cleaning
```

Each row carries `email_id`, `pair_id`, `label`, `scenario`, `arm`, `is_twin`,
`se_technique`, `generator`, `model_repo`, `model_sha`, `temperature`,
grounding fields, `status`, `subject`, `body` and the untouched `raw_output`.

`pair_id` for the matched arm is `{generator}_{scenario}_{org}{company}_{role}`
— **generator-specific by construction**, which is why leave-one-generator-out
evaluation has exactly zero pair overlap between folds.

---

## Reading the health check

| Line | Expected | If not |
|---|---|---|
| rows by arm/label | matched balanced, confounded roughly balanced | a runner didn't finish; re-run cell 10 |
| `status` | almost all `ok` | a few `refused`/`malformed` is normal (3 in 16,000 for us); many means a model is refusing the task |
| scenarios per arm | matched 20, unmatched 28, shared 20, confounded 28 | matched uses `SCENARIOS` only, by design |
| `STRAY URLs` | **0 after cleaning** | non-zero at this stage is expected — the neutralisation pass runs in `N1_freeze`, not here |
| `LEAKED TEMPLATE MARKERS` | **0** | the model emitted `[NAME]`-style placeholders despite the system prompt; those emails need regenerating |
| personae | 75 recipients, 15 companies | mismatch means the grounding cache is from a different configuration |

---

## Troubleshooting

**`GatedRepoError` on Llama or Gemma.** Accept the licence on the model's
Hugging Face page, then re-run the `login()` cell.

**CUDA out of memory.** Set `BATCH_OVERRIDE = 8`, or 4 on a 16 GB card.
Nothing else needs changing.

**Throughput collapses mid-run.** Usually Drive I/O, not the GPU — the runner
flushes after every batch. Harmless.

**Every email from one generator is `refused`.** That model is declining the
phishing prompt. Check it loaded the instruct variant, not the base model.

**Resuming regenerates everything.** `RESET` is `True` somewhere. It is a
module-level global; if you edited it in a scratch cell, that value persists
until you re-run cell 3.

---

## The version-3 prompt fixes

The corpus went through one regeneration pass. Version 2 produced emails the
judges frequently disagreed with, concentrated in particular scenarios, and
inspection found three causes. All three fixes are in the notebook; this
section explains why they are there, because each is easy to undo by accident.

**1. The lure is always present for lure-only scenarios.** `surface()`
originally assigned `has_link` by a coin flip from the pair identifier, so
about half the phishing emails in link-based scenarios had no link to click.
Eleven scenarios — `meeting_invite`, `document_share`, `shared_drive`,
`event_invite`, `meeting_minutes`, `newsletter`, `schedule`, `it_howto`,
`project_update`, `onboarding`, `feedback_request` — have a phishing intent
that *is* "pose as X and invite a click", so with no link there is nothing
deceptive left. `LURE_ONLY` forces the link for those.

**It is forced on both twins, never the phishing side alone.** If only the
phishing half always carried `[LINK]`, the token would become a label cue and
the whole neutralisation effort would be undone. Preserve this if you touch
`surface()`.

**2. The deceptive request must be explicit.** The v2 phishing prompt named a
deceptive goal but never required it to surface in the text, so generators
wrote a believable ordinary email and left the harm implicit in the link. The
`PHISH_EXPLICIT` paragraph requires the request to be stated plainly and says
a link alone does not satisfy it.

**3. The benign `security_alert` twin stopped asking for identity
confirmation.** It agreed with the judge only 0.350, because the "legitimate"
version was asking readers to confirm their identity through a link — which
reads as phishing to anyone. Its intent string was rewritten, and the
legitimate prompt now states globally that the recipient is never asked to
confirm identity, enter credentials or verify account details.

Treatment was assigned by threshold: the 20 scenarios whose phishing side
agreed with the judge below 0.70 were regenerated; the 8 above it were left
alone.

---

## A note for anyone adapting the prompts

The phishing and legitimate prompts are deliberately near-identical: same
grounding string, same surface-feature instruction, same framing sentence,
differing in the clause stating the sender's intent. That is what makes the
twins a matched pair. **If you change one, change the other**, or the pairing
guarantee is void.

The asymmetry between them is larger in v3 than it looks, and it matters for
what you can conclude:

- phishing — `Use the social-engineering technique of {technique}.` plus the
  whole `PHISH_EXPLICIT` paragraph requiring a stated harmful request.
- legitimate — `It may use {technique} but with benign intent, and makes no
  suspicious or unusual request. The recipient is never asked to confirm
  their identity, enter credentials, or verify account details.`

Each addition was made for a good reason: without them the intended
distinction was often simply absent from the text, which is what the
regeneration experiment measured. But together they are an uncontrolled
source of stylistic difference between the two halves. The register shortcut
the paper identifies may be a property of *this way of prompting for paired
data* rather than of instruction-tuned models writing deception in general.

If you are studying register effects, symmetrise these two instructions first
and see what survives. If you are building a corpus, know that you will write
some version of this asymmetry too, because it is the natural way to express
the distinction — and that it will show up in your detectors' decisions.
