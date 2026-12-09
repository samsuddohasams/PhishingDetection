# Running the judging notebooks

`04_judge_phi4.ipynb` and `05_judge_gpt41.ipynb` label every email in the
corpus blind — subject and body only — using two independent models with a
byte-identical prompt.

Run them in order: Phi-4 first, GPT-4.1 second. The second reads the first's
verdicts to build the consensus annotation.

---

## What these produce, and what depends on it

| Output | Used by |
|---|---|
| `judge_v3_bf16_verdicts.jsonl` | the GPT notebook, and every judge figure in the paper |
| `judged_v3.csv` | per-scenario agreement, the regeneration experiment |
| `judge_gpt_verdicts.jsonl` | the consensus tag |
| `dataset_v3_tagged.csv` | **`text_decidable`** — the stratification the central result rests on |

If you only run one, run Phi-4: it is the primary judge, it is open-weight,
and its verdicts can be reproduced indefinitely. GPT-4.1 is corroboration and
costs about $10.

---

## Three constraints you cannot relax

**The prompt is frozen.** `SYSTEM` and `ASK_LABEL` are byte-identical across
both judges *and* both zero-shot detectors elsewhere in the project. Every
cross-model comparison assumes it. Change one character and nothing is
comparable.

**Precision changes the verdicts.** Phi-4 in 4-bit rather than bfloat16 shifts
agreement by roughly 0.065 — large enough that we first mistook it for a real
change in the data. Notebook 04 makes precision explicit and **raises rather
than falling back** on a small GPU. Every judge number in the paper is
bfloat16.

**GPT-4.1 cannot also be a zero-shot detector here.** It helped define the
decidability tag, so scoring it against that tag is circular. The detector
slot goes to models that took no part in labelling.

---

## 04 — Phi-4

| | |
|---|---|
| GPU | **40 GB for bfloat16.** The notebook refuses to run bf16 below ~35 GB rather than silently using 4-bit |
| Runtime | ~22 min for 15.5k emails on an A100 at batch 32 |
| Resumable | yes — re-run cell 6 |

### Configuration

| Setting | Default | Notes |
|---|---|---|
| `VERSION` | `'v3'` | `'v2'` is the pre-regeneration corpus |
| `PRECISION` | `'bf16'` | `'4bit'` only to reproduce the precision experiment |
| `JUDGE` | `microsoft/phi-4` | |
| `REVISION` | `None` | we did not pin one; set a commit SHA to do better than we did |
| `BATCH` | 32 | halves automatically on OOM |
| `MAXLEN` | 1024 | the longest email is ~700 tokens with the system prompt, so nothing truncates |
| `RESET` | `False` | discards earlier verdicts *for this exact version+precision* |
| `MAX_UNPARSED` | 0.02 | aborts if more than 2% of the first 200 come back blank |

Filenames derive from `VERSION` and `PRECISION`, so the four combinations
never overwrite each other. That is what made the precision experiment
possible: judging v2 at both precisions isolates the effect from any change
in the data.

### Process

1. Cells 1–4, then **cell 5** — an eight-email check. If the verdicts look
   arbitrary, stop; something is wrong with the prompt or the load.
2. **Cell 6** is the full pass. It sorts longest-email-first so an OOM
   surfaces in the first minute rather than the twentieth, and it aborts if
   answers start coming back blank.
3. Cells 7–8 report agreement overall, by arm, by generator and per scenario.
4. Cell 9 asks the judge *why* it disagreed, then saves.
5. **Cell 10 prints four disagreements in full. Read them.** The numbers tell
   you how many; only reading tells you whether the label or the email is at
   fault. That is how all three v3 prompt fixes were found.

### Reading cell 8

`FIXED` is agreement ≥ 0.75, `PARTIAL` ≥ 0.50, `FLOOR` below. A `FLOOR`
scenario flagged `lure_only` is one whose phishing intent is "pose as X and
invite a click" — there may be no harmful request to state, so a low score is
a measured property of the scenario rather than a defect to fix. A `FLOOR`
scenario that is *not* lure-only is worth reading: it usually means the prompt
is producing emails whose deception is not in the words.

---

## 05 — GPT-4.1

| | |
|---|---|
| Runtime | ~13 min at 12 workers. **CPU runtime — no GPU** |
| Cost | ~$10; the notebook estimates before spending and refuses to start until you confirm |

### Before you run

Put your key in Colab's secrets manager — the key icon in the left sidebar —
as `OPENAI_API_KEY`, and enable notebook access for it.

**Do not paste a key into a cell.** Cell contents persist in the saved
notebook *and* in its revision history, so a pasted key is a published key
even after you delete the line. If you have already done this, revoke that
key and issue a new one; deleting the cell is not enough.

### Configuration

| Setting | Default | Notes |
|---|---|---|
| `MODEL` | `gpt-4.1-2025-04-14` | a pinned snapshot, never the floating `gpt-4.1` alias |
| `WORKERS` | 12 | lower if you see 429s |
| `SEED` | 20261118 | with `temperature=0`, this is what makes the run reproducible |
| `CONFIRM_SPEND` | `False` | cell 6 refuses to start until you set it `True` and re-run cell 2 |
| `PHI_CKPT` | `judge_v3_bf16_verdicts.jsonl` | must match what notebook 04 wrote |

### Process

1. Cells 1–3. Cell 3 confirms the snapshot is still served and lists
   alternatives if it is not.
2. **Cell 5** prints the cost estimate and judges eight emails for about half
   a cent. Read the estimate.
3. Set `CONFIRM_SPEND = True` in cell 2, re-run cell 2, then cell 6.
4. Cells 7–9 produce the comparison and the tag.

### Reading cell 8 — the one that matters

Three outputs, in order of importance.

**Judge-vs-judge reliability.** Raw agreement and Cohen's $\kappa$. This is
the reliability figure for `text_decidable`, and it is the number to quote
when someone asks how trustworthy a two-judge annotation is. Ours is
$\kappa = 0.599$ — moderate, not near-unanimous, which is itself evidence the
task is hard from text.

**The cross-tab.** Check its symmetry. Ours is 3,160 against 55 — the two
judges err in opposite directions almost entirely. That matters because of
what comes next.

**`text_decidable`.** yes / no / ambiguous. The assigned label never changes;
decidability is a separate annotation.

> **Do not report the "both judges disagree" rate as the text-only floor.**
> That rule requires both judges to err in the *same* direction, and the
> cross-tab shows they do not. On our data it gives 7.6%, which measures the
> overlap of two opposite biases rather than any property of the text. The
> paper uses the pair-level measure instead — a matched pair is decidable if a
> judge assigns phishing to the phishing twin and legitimate to its partner —
> which is threshold-invariant and gives 29–31%. The notebook prints the
> both-disagree figure with this warning attached so nobody quotes it by
> accident.

---

## Troubleshooting

**`RuntimeError: PRECISION="bf16" needs ~40 GB`.** Working as intended. Use a
bigger GPU or set `PRECISION='4bit'` knowing your numbers will not match the
paper.

**OOM part-way through.** `gen_safe` halves the batch and retries, so this
usually self-heals. If it fails on a single email, restart the runtime and
lower `BATCH`.

**More than 2% blank answers.** The run aborts by design. Delete the
checkpoint, restart the runtime, lower `BATCH`.

**429s from OpenAI.** Lower `WORKERS`. The retry already backs off
exponentially.

**The snapshot is no longer served.** Cell 3 lists what your key can see.
Pick a dated snapshot and record which one you used — the paper's numbers are
specific to `gpt-4.1-2025-04-14`.

---

## What comes next

`dataset_v3_tagged.csv` feeds the freeze notebook, which computes the content
hash and the splits. From there the decidability tag travels with every
prediction file and makes the stratified analysis possible.
