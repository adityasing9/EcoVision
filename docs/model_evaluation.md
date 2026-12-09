# EcoVision AI/ML Methodology & Evaluation Report

## 1. Deep Learning Vision Architecture

EcoVision runs the published, fine-tuned checkpoint **`chriamue/bird-species-classifier`** — an **EfficientNet-B2** trained on 525 avian species — via its ONNX export `onnx/model.onnx` (260 x 260 input, dynamic batch axis), executed by ONNX Runtime on CPU. The graph carries its own fine-tuned 525-way classifier head, so EcoVision adds no layers and trains no head of its own:

```
Input Image (3 x 260 x 260)
            │
            ▼
EfficientNet-B2 Convolutional Trunk (MBConv stages, fine-tuned)
            │
            ▼
Global Pooling + 525-way Classifier Head (inside the graph)
            │
            ▼
Raw Logits (525 species)
            │
            ▼
Softmax (numpy) -> Top-5 Candidates
```

The graph declares `pixel_values` as `[batch, 3, 260, 260]` and returns `logits` as `[batch, 525]`. Because the batch axis is dynamic, the mirror-flip TTA pair and each occlusion chunk are scored in a single session call instead of one image at a time. Inputs are built by nearest-neighbour resize to 260 x 260 (the training resolution), scaling to `[0, 1]`, and normalizing with the ImageNet mean/std used during training — the one contract both the server and the browser ONNX path implement.

The runtime is deliberately small: `onnxruntime`, `numpy`, and Pillow only, with no training or model-conversion framework installed. Measured peak RSS is about 345 MB, which keeps the service inside a 512 MB instance.

---

## 2. Occlusion-Sensitivity Explainability Implementation

To prevent black-box machine learning and foster scientific trust, EcoVision produces a **gradient-free occlusion-sensitivity map** (`app/ml/attention.py`). Gradient-based class activation methods require backpropagation, which an ONNX Runtime inference session does not provide, so importance is measured by perturbing the input instead:

1. **Grid Partition**: The normalized 260 x 260 tensor is divided into a $6 \times 6$ grid of cells.
2. **Cell Masking**: For each cell $i$, a patch covering roughly $32\%$ of the cell edge is filled with the normalized dataset mean (that is, $0.0$ in normalized space), yielding the perturbed tensor $\tilde{x}_i$.
3. **Probability Drop**: The perturbed tensors are scored in chunks of 6 grid cells — never a full 36-cell batch — to keep the runtime's activation arena bounded, and the sensitivity of the top predicted class $c$ is recorded:
   $$\Delta_i = \max\left(p_c(x) - p_c(\tilde{x}_i),\; 0\right)$$
4. **Map Normalization**: Drops are min-max scaled into $[0, 1]$; a flat map (no cell mattering) is returned as zeros rather than amplified noise.
   $$S_i = \frac{\Delta_i - \min_j \Delta_j}{\max_j \Delta_j - \min_j \Delta_j}$$
5. **Colormap Rendering**: The $6 \times 6$ map is upsampled bilinearly to the photograph's resolution, blended with a thermal palette at $45\%$ alpha, capped at 640 px, and returned as a base64 PNG.

In the API the overlay is `attention_heatmap`, and `explanation_method` reports `"occlusion"` so clients never mistake it for a gradient-based map.

---

## 3. Checkpoint Provenance & Evaluation Scope

- **Source Checkpoint**: `chriamue/bird-species-classifier` on the Hugging Face Hub — EfficientNet-B2 fine-tuned on the 525-class Kaggle "Birds 525 Species" dataset and released under the MIT license. EcoVision consumes the author's `onnx/model.onnx` export (260 x 260 input, dynamic batch, 525 logits) via `hf_hub_download`; it neither trains nor re-tunes the model, and no custom weights file is involved.
- **Reported Performance**: 96.8% top-1 accuracy on the checkpoint's own validation split, as published by the model author.
- **Evaluation Scope**: EcoVision has not run an independent held-out evaluation of the checkpoint, so this report claims no precision, recall, F1-score, or confusion-matrix figures.
- **Label Integrity**: At startup the graph's output width is checked against the bundled 525-entry label map (`app/ml/model_labels.py`). A mismatch aborts loading instead of serving mislabelled predictions.
- **Curated Coverage**: Only six of the 525 classes have a curated natural-history monograph (`PEACOCK` -> `indian-peafowl`, `BARN OWL` -> `barn-owl`, `INDIAN VULTURE` -> `indian-vulture`, `OSPREY` -> `osprey`, `INDIAN ROLLER` -> `indian-roller`, `HOUSE SPARROW` -> `house-sparrow`). The other 519 classes are identifiable but return no monograph.
- **Legacy Scaffold**: The `training/` directory still contains the earlier transfer-learning scaffold. It is not part of the serving path and does not produce the shipped ONNX graph.

---

## 4. Scientific Disclaimer

Model predictions provide observational decision-support and visual pattern matching. They do not constitute molecular or certified taxonomical verification. Conservation and ecological policy decisions must be based on validated scientific fieldwork.
