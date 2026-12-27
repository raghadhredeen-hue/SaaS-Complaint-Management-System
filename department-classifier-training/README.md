# department-classifier-training

Trains one department classifier layer per tenant on the shared AraBERT encoder (FR-12, ADR-006, D9),
measures it, and registers it for the AI Microservice.

```bash
pip install -e "department-classifier-training[arabert,test]"   # torch + transformers for AraBERT
cd department-classifier-training
python train_arabert_department_classifier.py --tenant-config tenant_training_configs/north-telecom.yaml \
    --register-in ../ai_microservice/tenant_classifier_model_registry.yaml
```

- The first AraBERT run downloads `aubmindlab/bert-base-arabertv02` from Hugging Face (about 540 MB).
- `--text-encoder token-hashing` runs the same pipeline without the download (it checks the pipeline,
  not AraBERT); the report says so.
- The layer goes to `ai_microservice/tenant_classifier_layers/<tenant_slug>/` (not in git), the report to
  `evaluation_reports/<tenant_slug>.md`.
- `python evaluate_department_classifier.py --tenant-config ... --layer ...` measures a layer again.
- Tests: `python -m pytest -q` (no AraBERT needed).
