# Department classifier evaluation: north-telecom

- Layer version: `north-telecom-token-hashing-20261124T212446Z`
- Encoder: `token-hashing`
- Trained on: synthetic
- Texts: 72 for training, 24 held out for this test
- Measured: 2026-11-24 21:24 UTC

> Trained and measured on **synthetic** texts, not on the tenant's labelled complaints.
> Encoder `token-hashing` is not AraBERT: this measures the pipeline, not the AraBERT classifier.

**Accuracy: 100.0%**. Macro F1: 1.000. The 85% target applies to AraBERT on the tenant's labelled complaints, not to this run.

| Department | Precision | Recall | F1 | Test texts |
|---|---|---|---|---|
| billing | 1.000 | 1.000 | 1.000 | 12 |
| technical_support | 1.000 | 1.000 | 1.000 | 12 |

Confusion matrix (rows: true department, columns: predicted):

| | billing | technical_support |
|---|---|---|
| billing | 12 | 0 |
| technical_support | 0 | 12 |
