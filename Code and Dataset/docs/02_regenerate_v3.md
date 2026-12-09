# Running the regeneration (notebook 02)

Version 2 of the corpus produced emails the two judges frequently disagreed
with, concentrated in particular scenarios. This notebook applies three prompt
fixes and rebuilds only the affected emails.

**Prerequisite:** run cells 1–9 of `01_generate_dataset.ipynb` first, with
`REGEN_GROUNDING = False`, so the same grounding world is reused. Then run the
cells here, which override the prompt builders.

**Runtime:** ~2 h on an L4 for the ~3,900 regenerated emails. Resumable — rows
are written incrementally and completed `email_id`s are skipped.

---

## The three fixes

**1. The lure is always present.** `surface()` assigned `has_link` by a coin
flip, so roughly half of every link-lure phishing email had no link to click.
The link is now forced on **both twins** of a pair. Forcing it on the phishing
side alone would have made `[LINK]` a label cue — the exact confound the corpus
exists to avoid.

**2. The deceptive request must be explicit in the body.** The old phishing
prompt named a deceptive goal but never required it to appear in the text, so
generators wrote a believable ordinary email and left the harm implicit in the
link. The new instruction says so directly, and states that a link alone does
not satisfy it.

**3. The legitimate `security_alert` twin no longer asks for identity
confirmation.** It agreed with the judge only 0.350 — the benign version was
asking the reader to confirm their identity through a link, which reads as
phishing to any competent reader. It now reports a handled event and says no
action is needed.

---

## What is regenerated, and what that does and does not show

The **phishing** side of every scenario below 0.70 judge agreement (20 of 28),
plus the **legitimate** side of `security_alert`. Everything at or above 0.70
is left alone and re-measured as a control.

Judge agreement rose +0.316 on the treated scenarios. The controls moved
±0.012, which bounds measurement drift.

**That +0.316 cannot be attributed wholly to the prompt rewrite.** Treatment was
assigned *on the outcome* — scenarios were selected because their agreement was
low — and the controls were not regenerated at all, only re-measured. A group
selected for a low score tends to rise on regeneration even with an unchanged
prompt, through sampling alone. The controls rule out instrument drift; they do
not separate the prompt change from the act of regenerating.

Isolating it would need a third arm: low-agreement scenarios regenerated with
the **original** prompts. We did not run one. The paper states this in
Limitations rather than claiming the prompt fix caused the whole gain.

**Deliberately included even though they may be unfixable:** `meeting_invite`,
`document_share`, `shared_drive` and the everyday topics are "pose as someone
and lure a click" by definition, so there may be no deceptive request to make
explicit. They are regenerated anyway so the data decides. Whatever stays low
after a genuine attempt to fix it is a demonstrated floor case rather than an
untested assumption — which is a result worth having.

---

## Known asymmetry

The v3 prompts are **not symmetric** between the two intents. The phishing
prompt gains an explicitness requirement; the legitimate prompt gains a
no-credentials clause. Both were added to fix label validity, and both plausibly
sharpen the register difference between the twins.

This is a candidate source of the register signal the paper measures, and it is
stated as such in Limitations. A corpus built to test register as a confound
should ideally hold prompt structure fixed across intents. Ours does not.

---

## After it finishes

New rows replace old ones by `email_id`; `pair_id`, company, employee and
technique are preserved so matched pairs stay aligned. Then:

1. re-run the two judge notebooks (`04`, `05`) over the regenerated rows
2. re-run `06_freeze.ipynb`

The freeze produces a **new content hash**. Every result carrying the old hash
is no longer comparable. Re-run 07–12 from scratch.
