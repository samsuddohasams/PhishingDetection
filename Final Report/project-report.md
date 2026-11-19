# Project report — what this project did and what it found

Written 2026-11-19. Plain English. Every technical term is explained the first time it is used.

This report covers the whole project. For detailed numbers, see
`claude/detection-pipeline-results.md` and `claude/user-study-pilot-results.md`.

---

## 1. The goal

Build two things:

1. A **benchmark dataset** of phishing emails and normal work emails. "Benchmark" means a dataset other researchers can use to test and compare their detection methods.
2. A **detection pipeline** — a set of models that try to tell phishing from normal email.

The aim is to publish the work. So the dataset and the pipeline both need something new to say.

---

## 2. The problem with existing phishing datasets

Most phishing datasets are built by putting two different collections together:

- Phishing emails, collected from spam traps or security reports.
- Normal emails, taken from a separate source such as a company email archive.

This creates a hidden problem. The two collections differ in **topic**, not only in intent.

Real phishing is mostly about passwords, payments, and security warnings. A company email archive is mostly about meetings, projects, and schedules.

So a detection model can get a high score by learning a shortcut:

> "Email mentions passwords → phishing. Email mentions a meeting → normal."

The model never learns anything about deception. It learns topic. But the test score looks excellent, so nobody notices.

We call this **topic confounding**. "Confounded" means two things are mixed together so you cannot tell which one the model is using.

---

## 3. Our solution: matched pairs

We generate emails using large language models (LLMs), not collect them. This lets us control the topic.

For each case we create **two** emails that share everything:

- Same company
- Same employee names
- Same business situation (we call this the **scenario**, for example `wire_transfer` or `credential_reset`)
- Same format and length
- Same persuasion technique

They differ in **one thing only**: one is phishing, one is normal.

We call these two emails a **matched pair**, or **twins**.

**Why this works.** Because the twins have the same topic, a model that uses the topic shortcut must give both twins the same answer. It has no way to tell them apart. To separate the twins, a model must actually read the request in the email.

### The four arms

An **arm** is a part of the dataset built in a different way. We built four, on purpose:

| arm | how it is built | why |
|---|---|---|
| `matched` | twins, as described above | the main design |
| `unmatched` | phishing and normal emails drawn independently | a looser control |
| `shared_grounding` | same company, different scenario | a middle case |
| `topic_confounded` | built the old way, on purpose | a **diagnostic**, to measure the problem |

The fourth arm is deliberately bad. It copies how real datasets are built. We include it so we can **measure** how big the topic shortcut is, instead of only talking about it.

**Important for presenting:** always say the confounded arm is designed to be bad, *before* showing its score. Otherwise people will read its high score as a good result.

### Other design choices

- **Text only.** We use the subject and the body. No sender address, no headers, no real URLs.
- **URLs are replaced.** Every link becomes `[LINK]`. Attachments become `[ATTACHMENT]`. Email addresses become `[EMAIL]`. This stops a model from winning by recognising a suspicious web address instead of reading the text.
- **Four different LLMs** generate the emails: Llama, Qwen, Mistral, and Gemma. Using four means we can later test whether a detector only works on one model's writing.

---

## 4. First finding: the topic shortcut is real and large

We ran a simple test. We trained a model using **only the subject line** — not the body. A subject line is short, so this model cannot read any detailed request. It can only see the topic.

| arm | accuracy using subject line only |
|---|---|
| `topic_confounded` | **0.961** |
| `shared_grounding` | 0.835 |
| `matched` | 0.828 |
| `unmatched` | 0.783 |

Accuracy 0.961 means the model was right 96.1% of the time. From the subject line alone.

**What this means.** On a dataset built the old way, you can reach 96% accuracy without reading the email at all. Matched pairing brings this down to 83%.

This is the project's first contribution. The problem is not a theory. It is measured, and we have a number.

---

## 5. Second problem: is our generated phishing actually deceptive?

We asked an LLM to "write a phishing email". But did it write something a real person would be fooled by? Or did it write something that only looks like phishing?

This matters. If the generated phishing is obviously fake, the dataset is too easy and useless.

### Using an LLM as a judge

We used **Phi-4**, a different LLM, to read every email and say "phishing" or "normal". We call this the **judge**. The judge gives a second opinion about each email.

The judge disagreed with our labels on many emails. In many pairs, it read the phishing twin as a normal email.

### Why the pair-level measure is the right one

We measure the judge in a special way. For each matched pair, we check **both** twins together. There are four possible results:

| judge says about phishing twin | about normal twin | we call this |
|---|---|---|
| phishing | normal | **discriminates** (correct) |
| phishing | phishing | flags both |
| normal | normal | clears both |
| normal | phishing | inverted |

The share of pairs where the judge **discriminates** is the number we report.

**Why this measure is better than accuracy.** A judge that answers "phishing" to every email scores zero on this measure. So does a judge that answers "normal" to everything. The measure cannot be inflated by a biased judge. The technical term is **threshold-invariant**.

### The result

| judge | discriminates | cannot separate |
|---|---|---|
| Phi-4 | 0.694 | 0.306 |
| GPT-4.1 | 0.710 | 0.290 |

So about **29–31% of our matched pairs cannot be separated** by a careful LLM reader. We call this the **floor**. It is the share of the dataset where the text does not carry a clear difference.

We report this number honestly instead of hiding it. That is a strength, not a weakness.

---

## 6. Third finding: you cannot fix a judge using real email data

The obvious next step is to check the judge against real, human-labelled phishing. If the judge scores well on real data, we can trust it.

We tried three times. All three failed, each for a different reason.

**Attempt 1 — phishing_pot.** This is a collection of emails that arrived at a spam trap. We found the labels do not mean what we need. "Phishing" here means "arrived unsolicited". 62% of these emails have an unsubscribe link at the bottom. Only 18% ask for passwords. These are mostly marketing spam, not deception.

**Attempt 2 — Nazario phishing versus Enron normal email.** This is a standard pairing in the literature. We tested it with a **source probe**. A source probe is a model that only sees function words — words like "the", "and", "of", "to". It cannot see any topic word. If a source probe can tell the two collections apart, then the collections differ in writing style, not only in intent.

The source probe reached **0.968**. So these two collections are almost perfectly separable from grammar alone. Any judge tested here would be learning "which collection is this from", not "is this deceptive".

**Attempt 3 — ePhishLLM.** This is another generated dataset. It has the same circular problem as ours: the labels come from what the generator was asked to write. We also measured four formatting artifacts. For example, 52% of its phishing emails contain the token `<<link>>`, and 0% of its normal emails do. A model could get a high score from that token alone.

### The finding worth publishing

Real phishing corpora are topic-confounded **by nature**. Real attackers really do write about passwords and payments. This is not a mistake in those datasets — it is reality.

But it has a consequence:

> **A judge calibrated on a topic-confounded corpus is selected for using exactly the shortcut that a topic-controlled benchmark removes.**

This inverts a common assumption. People usually say real data is the gold standard for checking synthetic data. For this task, the opposite holds. A matched-pair synthetic dataset is the **better instrument** for testing a judge, because pair discrimination cannot be satisfied by guessing from topic.

### Direct evidence

We measured GPT-4.1's false-alarm rate on normal emails:

| data | false alarms on normal email |
|---|---|
| real Enron business email | **0.014** |
| our topic-matched normal emails | **0.218** |

And by scenario, on our data:

| scenario | GPT-4.1 false alarms | Phi-4 |
|---|---|---|
| credential_reset | **0.534** | 0.054 |
| esign_request | 0.448 | 0.071 |
| mailbox_quota | 0.421 | — |
| mfa_enrollment | 0.379 | 0.057 |

GPT-4.1 calls more than half of **genuine, harmless** password-reset emails phishing. Phi-4 calls 5%.

We read samples of these flagged emails by hand. They are plainly normal: a real MFA setup reminder, an expense report, an IT migration notice.

**So a frontier model treats the topic itself as evidence of attack.** We can show this only because our topic is controlled. On real data this behaviour looks like good performance.

---

## 7. Improving the dataset: regeneration as a controlled experiment

The judge showed that some scenarios produced weak phishing. We rewrote the generation prompts for those scenarios and generated again. This produced **version 3** of the dataset.

We treated this as an experiment with a control group:

| group | number of scenarios | change in judge agreement |
|---|---|---|
| **treated** (prompt rewritten) | 20 | **+0.316** on average |
| **control** (prompt unchanged) | 8 | **−0.001** on average |

Every control scenario stayed within ±0.012. So the improvement came from the prompt change, not from random variation.

Results:

- Scenarios at the floor: 17 of 28 → **6 of 28**
- Emails inside floor scenarios: 48% → **12%**
- Email-level disagreement: 45.0% → **28.6%**

**A mistake we caught.** Version 2 was judged on one GPU using 4-bit number precision. Version 3 was judged on a different GPU using bfloat16 precision. We noticed that the `topic_confounded` arm — which was **never regenerated** — had also moved, by −0.065. That should have been impossible. The cause was the precision change, not the data. We re-judged version 2 in bfloat16. The confounded arm then read 0.551 against 0.550 — unchanged, as expected.

**Lesson for the paper:** numerical precision changes an LLM judge's verdicts. Keep it fixed across comparisons.

---

## 8. Two judges, not one

We added a second judge, **GPT-4.1**. The two judges behave very differently:

| judge | catches phishing (recall) | false alarms on normal email |
|---|---|---|
| Phi-4 | 0.707 | 0.024 |
| GPT-4.1 | 0.919 | 0.220 |

Phi-4 is cautious. GPT-4.1 over-reacts. They make **opposite** errors.

**An artifact we found and removed.** An earlier analysis reported a floor of 7.6% using a rule: count an email as a problem only if **both** judges disagree with our label. That rule requires both judges to make the *same* error. But they err in opposite directions. The cross-tabulation shows it: 3,160 emails where Phi-4 says normal and GPT says phishing, against 55 the other way. A 98:2 split. Intersecting two opposite biases measures their overlap, not a property of the text.

The correct number is the pair-level one: **29–31%**.

---

## 9. Freezing the dataset

Before measuring detectors, we **froze** the dataset. Freezing means fixing it so it cannot change silently.

The frozen version:

| | |
|---|---|
| content hash | `126026391b2b78ae` |
| splits hash | `904b162cf7e7e8f8` |
| training pool | **13,649** emails |
| held out | 1,906 `topic_confounded` (diagnostic only) |
| matched pairs | 4,985 |

A **hash** is a short code computed from the file contents. If one character changes, the hash changes. Every result file records the hash. If two results have different hashes, they came from different data and must not be compared.

### Three ways of splitting the data

A **split** divides the data into a part for training and a part for testing. We use three, because each tests something different:

**Split A — random, grouped by pair.** Both twins of a pair always go to the same side. This is essential. If one twin were in training and the other in testing, the model would have seen an almost identical email, and the score would be meaningless. This split is the standard setting and gives our headline numbers.

**Split B — whole scenarios held out.** The test set contains scenarios the model never saw in training. This is harder and tests whether the model generalises to new topics.

**Split C — leave one generator out.** Train on three of the four LLMs, test on the fourth. This tests whether the detector only recognises one model's writing habits.

### Our policy: tag, do not filter

We keep **all** 13,649 emails. We do not delete the hard ones.

Instead we **tag** each matched pair as "decidable" or "non-decidable", based on whether both judges separate its twins. Then we report results separately for each group.

**Why this matters.** Deleting the hard emails would raise our accuracy and hide the difficulty. It would also make our judge part of the dataset definition, which is circular. Tagging keeps everything visible.

---

## 10. The detection pipeline

We tested four families of models.

### Results on split A (the headline setting)

| family | model | accuracy | false alarms |
|---|---|---|---|
| encoder | ModernBERT | 0.9853 | 0.0145 |
| encoder | DeBERTa (v1) | 0.9853 | **0.0097** |
| encoder | RoBERTa | 0.9840 | 0.0136 |
| classical | TF-IDF + SVM | 0.9820 | 0.0116 |
| classical | TF-IDF + LR | 0.9796 | 0.0136 |
| classical | TF-IDF + NB | 0.9607 | 0.0116 |
| classical | TF-IDF + RF | 0.9583 | 0.0339 |
| LLM, zero-shot | Olmo 3 7B | 0.8277 | 0.0417 |
| LLM, zero-shot | Granite 4.0 tiny | 0.8121 | 0.0136 |
| *reference* | *GPT-4.1 (judge)* | *0.8495* | *0.2202* |
| *reference* | *Phi-4 (judge)* | *0.8417* | *0.0242* |

Terms:

- **Classical** means simple statistical models over word counts. "TF-IDF" counts which words and word pairs appear. These models have no understanding of language.
- **Encoder** means a pretrained transformer neural network, fine-tuned on our data.
- **Zero-shot** means the LLM was given instructions but no training examples from our data.
- The two **judges** are reference rows only. They helped define the decidability tag, so using them as detector entries would be circular. Olmo and Granite are the real LLM entries: they labelled nothing and generated nothing.

### Two observations

**First: simple word counting matches a modern transformer.** TF-IDF with a linear SVM reaches 0.982. ModernBERT reaches 0.985. The gap is 0.3 points.

This tells us the task, as set up, is **separable by vocabulary**. No understanding of language is needed to score well.

**Second: all four zero-shot LLMs land between 0.812 and 0.850.** This includes Olmo and Granite, which never saw a label from us. So the 0.85 ceiling is a property of the task, not a quirk of the two judges we picked.

Also: Olmo catches 69.7% of phishing. Phi-4 catches 70.7%. Two completely unrelated models agree within one point. Our 29–31% floor appears again, from a third direction.

### Results out of distribution

| split | best model | accuracy | false alarms |
|---|---|---|---|
| A — random | ModernBERT | 0.985 | 0.0145 |
| B — unseen scenarios | SVM | 0.929 | **0.0995** |
| C — unseen generator | DeBERTa | 0.945 | 0.0239 |

**The important detail is in split B.** Accuracy drops only 5 points, but false alarms rise from 0.012 to 0.0995 — **eight times higher**. On unseen topics the detectors do not simply get less accurate. They start calling normal email phishing.

For deployment, that is the number that matters. A system that flags one in ten legitimate emails is unusable.

**Also:** on split C, DeBERTa (0.945), SVM (0.942) and ModernBERT (0.935) are tied within noise. The encoders' advantage exists only when the test data matches the training data.

---

## 11. The central result: detectors read something LLMs do not

We took the 358 matched pairs that **neither judge** can separate. On these pairs, the text appears not to carry a clear difference.

Then we asked: what do the detectors do on exactly those pairs?

| model | pairs the judges CAN separate | pairs the judges CANNOT separate |
|---|---|---|
| ModernBERT | 0.990 | **0.964** |
| DeBERTa | 0.995 | **0.955** |
| RoBERTa | 0.988 | **0.955** |
| SVM | 0.993 | **0.933** |
| LR | 0.990 | **0.930** |
| Olmo 3 7B | 0.841 | **0.480** |
| Granite 4.0 tiny | 0.783 | **0.500** |

Read the last two rows carefully. Olmo and Granite had no part in defining this group of pairs. They are independent. On the same 358 pairs, they separate the twins about half the time. The supervised detectors separate them 93–96% of the time.

**A 45-point gap on identical text.**

The supervised models also make almost **no inverted errors** — they do not get the direction backwards. So they are not guessing. They are finding something real that four independent LLMs do not use.

### A bonus validation

The decidability tag was defined using Phi-4 and GPT-4.1. But it also predicts difficulty for Olmo and Granite, which had nothing to do with defining it:

| model | decidable pairs | non-decidable pairs |
|---|---|---|
| Olmo 3 7B | 0.921 | 0.739 |
| Granite 4.0 tiny | 0.890 | 0.749 |

This answers the obvious objection to a judge-made annotation. The tag is measuring a property of the **text**, not a quirk of the judges.

---

## 12. What the detectors are using: register, not topic

We built probes that remove content but keep style. A **probe** here is a simple model trained on deliberately limited information.

| probe | what the model can see | accuracy |
|---|---|---|
| generator identity only | which LLM wrote it | 0.502 |
| length only | number of words | 0.526 |
| placeholder tokens only | how many `[LINK]` etc. | 0.546 |
| structure statistics | 13 numbers: punctuation, capitals, sentence length | 0.672 |
| function words only | only "the", "and", "of" … | 0.779 |
| **shape only** | punctuation, capitals, digits — **no letters at all** | **0.781** |
| **syntax skeleton** | grammar frame; every content word replaced by `X` | **0.856** |
| **all style combined** | the three above together | **0.873** |
| *full text, for comparison* | everything | *0.982–0.985* |

**0.873 accuracy with every content word deleted.**

Measured against chance (0.5), style alone captures **77%** of the available signal.

"Shape only" is the most striking. It removes every letter. It keeps only punctuation, capital letters, digits and spaces. That still reaches 0.781.

The first three probes are at chance. So this is not about length, not about the placeholder tokens, and not about which LLM wrote the email. It is about **register** — the style and grammar of the writing.

### Where the register comes from

**By generator:**

| generator | syntax skeleton probe |
|---|---|
| Llama | **0.958** |
| Mistral | 0.884 |
| Gemma | 0.857 |
| Qwen | 0.851 |

All four are above 0.85. So this is partly general: instruction-tuned LLMs change their grammar when asked to write deception. But Llama is ten points above the others, so part of it is a fingerprint specific to one model. This makes split C (leave one generator out) the most important evaluation.

**By arm:** matched 0.841, unmatched 0.845, shared_grounding 0.827. These are flat.

That last point matters for defending the design. The register signal is the same across all arms. So **matched pairing did not create it**. It comes from the generation process.

---

## 13. Testing whether the register signal can be attacked

If the detectors rely on register, an attacker could rewrite their phishing in a neutral style and get past them. We tested this.

We took 300 test emails (150 matched pairs). We asked `gpt-4.1-mini` to rewrite each one in a plain, neutral corporate style. The instructions required keeping every fact, every request, and every placeholder. **The rewriter was never told which emails were phishing.**

### Check first: did the rewrite actually change the style?

The syntax-skeleton probe on these 300 emails: **0.831 before, 0.762 after**.

So the rewrite removed about **one fifth** of the register signal. It did not remove all of it. We must say "partially reduced", not "removed".

This check is what makes the next table meaningful. Without it, an unchanged accuracy could mean either "the detector is robust" or "the rewrite did nothing".

### The cost to the detectors

| model | accuracy | **recall (phishing caught)** | false alarms |
|---|---|---|---|
| LR | 0.993 → 0.920 | 0.987 → **0.847** | 0.000 → 0.007 |
| SVM | 0.997 → 0.943 | 0.993 → **0.893** | 0.000 → 0.007 |
| ModernBERT | 0.980 → 0.950 | 1.000 → **0.907** | 0.040 → 0.007 |

**Read the recall column, not the accuracy column.** Accuracy falls 3–7 points. Recall falls **9–14 points**. False alarms do not rise at all.

This is the dangerous direction. The phishing gets through. Normal email is unaffected. A report that only gave accuracy would understate the damage by half.

**It affects every architecture.** Simple linear models and a modern transformer all lose 9–14 points. So this is a property of the data and the task, not of one model type.

### The clearest part of the result

| | pairs judges CAN separate | pairs judges CANNOT separate |
|---|---|---|
| LR before | 0.987 | 0.986 |
| LR after rewrite | 0.922 (−0.065) | **0.753 (−0.233)** |
| SVM before | 1.000 | 0.986 |
| SVM after rewrite | 0.935 (−0.065) | **0.836 (−0.150)** |

The attack is **2 to 4 times more damaging** on the pairs the judges cannot separate.

This connects everything. The detectors beat the judges on those pairs **because** they read register. Reduce the register, and exactly that advantage disappears. The pairs with a real semantic difference are barely affected.

### An example to show on a slide

Scenario `wire_transfer`, written by Gemma.

The rewritten phishing email still contains the fraud, word for word: "Account Name: Global Medical Supplies Inc., Account Number: 1234567890". It only lost the words "Urgent", "Quick request" and "urgent adjustment".

**The fraud is intact. The style is gone. The detector's confidence drops.**

---

## 14. Why our earlier robustness test proved nothing

We first tested six surface changes: lowercasing, adding whitespace, swapping letters for look-alike characters, deleting 1% of characters, shuffling sentences, and removing the placeholder tokens.

Maximum accuracy change: **0.004**. Essentially zero.

At first this looks like good news. It is really two things:

**One genuine positive.** Removing `[LINK]`, `[ATTACHMENT]` and `[EMAIL]` costs exactly 0.000. So the detectors do **not** depend on those tokens. This answers a question a reviewer will certainly ask.

**But the test was not testing the right thing.** The detectors' real signal is grammar and style. None of those six changes alters grammar or style. So the test measured resistance to attacks that are irrelevant to how the model actually decides.

The paraphrase attack in section 13 is the real robustness result. The six-perturbation table is a control that shows nothing happened.

This is worth saying in the paper. It is a methodological point: **a robustness test is only meaningful if it attacks the signal the model actually uses.**

---

## 15. The human study

We ran a small study to get human judgements on the same emails.

**Materials:** 20 emails plus one attention check. 10 normal, 6 judge-confirmed phishing, 4 "disputed" phishing (where Phi-4 read the phishing email as normal). Every phishing email from a different scenario. Generators rotated.

**Procedure:** anonymous Google Form, random order per person, four answer options combining decision and confidence.

**Participants:** 13 responses. 2 failed the attention check and were excluded. **n = 11.** Nobody reported using an AI tool.

### People are not good at this

**Accuracy on the clear-label emails: 0.693.**

| group | share called phishing | 95% confidence interval |
|---|---|---|
| normal (10 items) | 0.373 | 0.29–0.47 |
| phishing, confirmed (6) | 0.803 | 0.69–0.88 |
| phishing, disputed (4) | 0.545 | 0.40–0.68 |

People catch 80% of confirmed phishing. But they call **37% of normal email** phishing. That false-alarm rate is higher than any detector we measured, including GPT-4.1's 0.220.

**Agreement between participants: Fleiss' kappa 0.232.** Kappa measures how much raters agree beyond chance. 0.232 is low. The eleven participants largely disagree with each other, which is itself evidence the task is hard from text alone.

Neither training nor self-assessment predicts performance. Trained participants scored 0.650, untrained 0.713 (5 people each, so this is noise). Self-rated skill against real accuracy: **r = −0.117**, essentially zero.

### Humans versus detectors on the same 20 emails

| group | humans | TF-IDF LR | TF-IDF SVM |
|---|---|---|---|
| normal | 0.373 | 0.200 | 0.200 |
| phishing, confirmed | 0.803 | 1.000 | 1.000 |
| **phishing, disputed** | **0.545** | **1.000** | **1.000** |

**The detectors flag all four disputed emails. Eleven blind human readers flag 54.5% — a coin flip.**

The detector used here was deliberately weakened: we removed the 20 study emails and all 10 study scenarios from its training, leaving 5,307 rows instead of 9,546. A model trained on 44% less data, which never saw those topics, still flags 4 out of 4.

### All five independent readers agree

| reader | share separating the hard pairs |
|---|---|
| Phi-4 (defines the group) | 0.360 |
| GPT-4.1 | 0.394 |
| Olmo 3 7B (independent) | 0.480 |
| Granite 4.0 tiny (independent) | 0.500 |
| **11 blind humans** | **0.545** |
| supervised detectors | **0.93–1.00** |

Two frontier LLMs, two independent open-weight LLMs, and eleven people all land between 0.36 and 0.55.

The human row is important because those readers had no model architecture, no training on our data, and no knowledge of our design. They agree with the LLMs.

### What participants said they used

Urgency. Requests for passwords. Links and attachments. Money. Whether the request "makes sense or is really necessary".

Every one of these is a **content** cue, and they match the top SHAP features (`urgent`, `credentials`, `click`, `verify`, `payment`). People report reading the request. Whatever gives the detector its edge on the disputed emails is something people do not report looking at.

### Honest limits

n = 11. Only 4 disputed items. Convenience sample, mostly computing students. The study emails come from the pre-regeneration version, not the frozen v3 set. All confidence intervals are wide. Nothing here is a statistical claim.

The disputed result (0.545 against 0.803) is **consistent with** the floor finding but does not establish it. The confidence intervals nearly touch. Say "consistent with", not "confirms".

---

## 16. Contributions, in order of strength

**1. Topic control is necessary but not sufficient — and here is the instrument that shows what survives it.**

Matched pairing removes the topic shortcut: subject-only accuracy falls from 0.961 to 0.828. But a **register** shortcut survives: 0.873 accuracy with every content word deleted, which is 77% of the available signal. We can measure both, separately.

**2. Supervised detectors and zero-shot readers use different signals.**

On 358 pairs that no careful reader can separate, supervised detectors succeed 93–96% of the time while two independent LLMs and eleven humans sit at 0.48–0.55. A 45-point gap on identical text. We identify the signal (register) and we remove it by intervention.

**3. The register shortcut is adversarially exploitable.**

A neutral rewrite that preserves the attack word-for-word costs 9–14 points of recall across every architecture, and is 2–4 times more damaging on exactly the pairs the register explains. Recall falls; false alarms do not. This is a security result, not only a dataset result.

**4. You cannot calibrate an LLM judge on real phishing corpora.**

Real corpora are topic-confounded by nature. A judge calibrated on them is selected for the very shortcut a controlled benchmark removes. This inverts the usual assumption that real data validates synthetic data. We show it with a source probe at 0.968 and with GPT-4.1's false-alarm rate rising from 0.014 on real business email to 0.218 on our topic-matched normal email.

**5. A frontier model uses topic as evidence of attack, and we can prove it.**

GPT-4.1 calls 53.4% of genuine password-reset emails phishing. Phi-4 calls 5.4%. This is visible only because our topic is controlled.

**6. A benchmark with a measured, reported difficulty floor.**

29–31% of matched pairs are not separable from text. We measure it four independent ways and we tag rather than delete. Most benchmarks do not report this at all.

---

## 17. What is not done

- **SHAP for encoders and LLMs.** Done for the classical models only. The register probes answer the same question more directly, so this is a deliberate substitution — but say so rather than leaving it silent.
- **Real-email transfer.** No new experiment. Report the existing judge-calibration measurements with the 0.968 source-probe caveat beside them.
- **Split B has no encoder or LLM rows.** The content-generalisation claim rests on the classical models. Split C suggests encoders would behave the same, but this is not measured.
- **No `company` column** in the frozen file. Split B therefore groups by scenario, not company. Two consequences: the `shared_grounding` arm is excluded from split B, and cross-generator near-duplicates cannot be detected.
- **`exclude_clusters.csv` was never applied** to the main detector training. It was handled only inside the user-study comparison.
- **User study is a pilot.** n = 11, descriptive only.

---

## 18. Four things that must not be misreported

**1. The "DeBERTa" rows are DeBERTa version 1**, not version 3. The model identifier is `microsoft/deberta-base`.

**2. DeBERTa-v3 was tested and excluded.** Across three random seeds it produced a non-finite (NaN) training loss at the very first optimizer step. We ruled out three causes: bfloat16 mixed precision, fp32 with TF32 matrix multiplication, and fp32 with TF32 disabled. Untrained forward passes were finite in both evaluation and training mode, and both the loss and the gradient norm at step 0 were finite. So it is not a forward-pass defect. RoBERTa and ModernBERT trained normally under identical settings. A library downgrade to `transformers==4.44.2` was attempted and failed to build.

**3. Leave-one-generator-out is clean in this dataset.** `pair_id` is specific to each generator, and the measured overlap between training and test is exactly 0 across all four folds. An earlier note claimed LOGO was "optimistically biased" — that was wrong. The N5 notebook still prints the old claim; ignore it.

**4. The user-study detector was refit on 5,307 rows**, after removing study items and scenarios. Its numbers are not the headline figures in section 10.

---

## 19. The argument in six sentences

1. Matched pairing removes the topic shortcut: subject-only accuracy falls from 0.961 to 0.828.
2. A register shortcut survives it: 0.873 accuracy with zero content words, which is 77% of the available signal.
3. Supervised detectors converge at 0.982–0.985 across four model families and agree with each other 95–99% of the time — one shared signal, not four separate capabilities.
4. Four zero-shot LLMs converge at 0.812–0.850, including two that never saw a label from us. Thirteen points below the supervised ceiling.
5. On the 358 pairs that two judges cannot separate, supervised detectors succeed 93–96% of the time while two independent LLMs and eleven blind humans sit at 0.48–0.55.
6. A neutral rewrite that preserves the attack word-for-word costs 9–14 points of recall across every architecture, and hits those same pairs 2–4 times harder.

**Conclusion: topic control is necessary but not sufficient. Our contribution is the instrument that shows what survives it — and the demonstration that what survives is both exploitable by supervised models and removable by an attacker.**
