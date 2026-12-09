# User-study pilot results

Responses: 13; passed attention check: 11 (analysed).

## Human performance by email group

| Group | Judgements | Called phishing | 95% CI | Per-person mean ± SD |
|---|---|---|---|---|
| Legitimate (correct = called legitimate) | 110 | 0.37 | 0.29–0.47 | 0.37 ± 0.22 |
| Phishing, judge-confirmed (correct = called phishing) | 66 | 0.80 | 0.69–0.88 | 0.80 ± 0.18 |
| Phishing, disputed (share called phishing) | 44 | 0.55 | 0.40–0.68 | 0.55 ± 0.29 |

**Accuracy on clear-label emails (legit + confirmed phishing):** pooled 0.69; per person 0.69 ± 0.10 (range 0.50–0.81).

## Confidence vs accuracy (clear-label emails)

| Answer type | Judgements | Accuracy |
|---|---|---|
| Definitely ... | 90 | 0.78 |
| Probably ... | 86 | 0.60 |

**Agreement between participants (Fleiss' kappa, 11 raters):** 0.23

## By security training (clear-label accuracy)

| Training | People | Accuracy |
|---|---|---|
| No | 5 | 0.71 |
| Not sure | 1 | 0.81 |
| Yes | 5 | 0.65 |

Self-rated skill vs actual accuracy: Pearson r = -0.12 (n = 11; descriptive only).

## Humans vs detectors on the same emails (share called phishing)

| Group | Humans (pooled) | Human majority | TFIDF-LR | TFIDF-SVM |
|---|---|---|---|---|
| Legitimate (correct = called legitimate) | 0.37 | 0.40 | 0.20 | 0.20 |
| Phishing, judge-confirmed (correct = called phishing) | 0.80 | 0.83 | 1.00 | 1.00 |
| Phishing, disputed (share called phishing) | 0.55 | 0.50 | 1.00 | 1.00 |

On disputed emails, a detector that calls them phishing while people do not may be reacting to generator wording habits rather than a deceptive request.

