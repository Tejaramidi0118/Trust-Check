# Community Forensics — focused replacement evaluation

Primary research: [Community Forensics, CVPR 2025](https://arxiv.org/abs/2411.04125). [Official code](https://github.com/JeongsooP/Community-Forensics). We selected it because the work explicitly studies generator diversity, addressing the generalization gap measured in our earlier tests. Its published results are not substituted for our own evaluation.

## Reproduction

Use a separate Python 3.11 environment so the app's dependencies are unchanged:

```sh
python3.11 -m venv /private/tmp/trustcheck-commfor311
/private/tmp/trustcheck-commfor311/bin/python -m pip install torch==2.7.1 torchvision==0.22.1 timm==1.0.15 safetensors requests
# From the project root, use the existing environment for authenticated downloads:
backend/.venv/bin/python evaluation/community/download.py
/private/tmp/trustcheck-commfor311/bin/python evaluation/community/evaluate.py
/private/tmp/trustcheck-commfor311/bin/python evaluation/community/evaluate384.py
```

The 384 run requires the checkpoint in provenance384.json; its pinned HF model ID/revision and SHA-256 are recorded there. Download that exact `model.safetensors` into the same readiness/model-cache and update only its local checkpoint path when reproducing on another machine. Original source references and license are retained. The model files/data are gitignored and not bundled with the application.

## Fidelity and scope

We use the official timm model architecture and test transforms. The 224 variant resizes the shorter edge to 256 and center-crops 224; the 384 variant uses 440/384. Both use ImageNet normalization and a sigmoid single-output head, with real=0 and fake=1. All checkpoint keys are loaded strictly. Instantiating with `pretrained=False` avoids downloading redundant initial ImageNet weights because the complete fine-tuned checkpoint supplies every parameter. No head, threshold or learned weights are changed.

This harness runs on local CPU, saves per-image scores, and uses no hosted API or personal-media uploads. `environment.json` records the actual runtime. PLAN.md preserves the selection protocol, including the decision to check the second official resolution after the smaller version narrowly missed the regression gate. The held-out set is never used to choose between these variants.

The 800-image regression set and 400 reserved examples remain GenImage-derived viewer representations, with clustering and unknown publisher-training overlap. A passing result would not certify all images, face manipulations, videos or a production service. Robustness variants are paired views of 100 examples, not new independent images. Browser/runtime validation is a separate step.
