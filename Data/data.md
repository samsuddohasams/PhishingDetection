# Dataset Collection

The dataset was collected from **three sources**, with **5,005 emails in total**:

- **2,502 legitimate emails**
- **2,503 phishing emails**

## Data Sources

### 1. EPhishLLM
EPhishLLM contains AI-generated emails created using **GPT-4o-mini**.

We selected **3,055 emails** from this dataset:

- **1,505 legitimate emails**
- **1,550 phishing emails**

### 2. Enron
The Enron dataset contains real corporate emails.

We sampled **997 legitimate emails** and rewrote them using **Gemini**.

### 3. Nazario
The Nazario dataset contains real phishing emails.

After filtering, we obtained **953 phishing emails**. These emails were first cleaned using **Gemini** and then rewritten.

## Dataset Summary

| Source | Legitimate | Phishing | Total |
|---|---:|---:|---:|
| EPhishLLM | 1,505 | 1,550 | 3,055 |
| Enron | 997 | 0 | 997 |
| Nazario | 0 | 953 | 953 |
| **Total** | **2,502** | **2,503** | **5,005** |

## Dataset Overview

<!-- Replace the path below with the actual image filename/path in your repository. -->

![Dataset Overview](../images/dataset_overview.png)
