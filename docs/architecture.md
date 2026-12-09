# EcoVision System Architecture & Technical Design

EcoVision is an AI-assisted biodiversity and environmental monitoring platform that bridges deep-learning image classification with ecological research workflows.

---

## 1. Architectural Overview

EcoVision follows a modular, decoupled architecture consisting of a React + Vite TypeScript frontend, a FastAPI Python ML backend, a CPU-only ONNX Runtime inference service running the ONNX export of the fine-tuned EfficientNet-B2 checkpoint (525 species) with gradient-free occlusion attention mapping, and Supabase managed PostgreSQL, Storage, and Authentication services.

```
                    ┌────────────────────────────┐
                    │      Observer / User       │
                    │ (Desktop, Tablet, Mobile)  │
                    └─────────────┬──────────────┘
                                  │
                                  ▼
                    ┌────────────────────────────┐
                    │   React 18 + Vite + TS     │
                    │  (Tailwind CSS + Leaflet)  │
                    └─────────────┬──────────────┘
                                  │ HTTPS / REST
                                  ▼
                    ┌────────────────────────────┐
                    │      FastAPI Backend       │
                    │   (Uvicorn ASGI Server)    │
                    └───┬────────────────────┬───┘
                        │                    │
          ┌─────────────▼──────┐      ┌──────▼─────────────┐
          │ EfficientNet-B2    │      │ Supabase Client    │
          │ + Occlusion Map    │      │ (PostgREST / HTTP) │
          └────────────────────┘      └──┬──────────────┬──┘
                                         │              │
                                         ▼              ▼
                              ┌──────────────┐   ┌─────────────┐
                              │  PostgreSQL  │   │   Storage   │
                              │ (RLS + SQL)  │   │  (Buckets)  │
                              └──────────────┘   └─────────────┘
```

---

## 2. Core Subsystems

### A. AI Inference Engine (`backend/app/ml/`)
- **Model Wrapper (`BirdSpeciesClassifier`)**: Opens the `onnx/model.onnx` export of `chriamue/bird-species-classifier` — EfficientNet-B2, 525 species, MIT licensed — as an ONNX Runtime `InferenceSession` on the `CPUExecutionProvider` and returns float32 logits aligned with the bundled 525-entry label map (`app/ml/model_labels.py`). Input size and class count are read from the graph, and startup fails loudly if the graph's class count disagrees with the label map. The export's batch axis is dynamic, so the session accepts whole batches without splitting them. The model label set — not the curated monograph catalog — defines what EcoVision can identify.
- **Model Lifecycle**: The `onnx/model.onnx` graph is fetched with `hf_hub_download` and the session is created once during FastAPI application startup (`@asynccontextmanager lifespan`), eliminating per-request cold-start penalties. The production image bakes the graph into `/models` at build time, so a cold start never waits on the Hub.
- **Runtime Footprint**: Inference needs only `onnxruntime`, `numpy`, and Pillow. Nothing heavier is installed, which keeps the service inside a 512 MB instance — a full framework build of the same checkpoint would not fit. Measured peak RSS is about 345 MB.
- **Probability Calibration & Top-5 Candidates**: Logits are passed through a numerically stable Softmax function, ranking the top 5 class candidates (`TOP_K_PREDICTIONS=5`): one top prediction plus four alternatives, formatted with confidence percentages. Optional mirror-flip test-time augmentation averages the probability distribution over the original and mirrored image before ranking.
- **Preprocessing (one shared 260 px contract)**: Both inference paths load the same `onnx/model.onnx` export, so both use one contract: nearest-neighbour resize to 260 x 260 (the checkpoint's training resolution), scale to `[0, 1]`, then normalize with the ImageNet mean/std used during training. The graph declares `pixel_values` as `[batch, 3, 260, 260]` with a dynamic batch axis, so mirror-flip TTA pairs and occlusion batches go through as a single session call. The server implements the contract in `app/ml/preprocessing.py`; the browser mirrors it in `frontend/src/services/inferenceMath.ts`.
- **Uncertainty Tiers**:
  - `Likely identified` ($\ge 80\%$ confidence)
  - `Possible identification` ($50\% - 79\%$ confidence)
  - `Identification uncertain` ($< 50\%$ confidence)
  - Strict gating rejects ambiguous matches before the tiers apply: a top-1 score below $70\%$, or a lead over the runner-up below $15$ points, reports no exact species match; a top-1 score below $25\%$ reports no bird detected.
- **Occlusion Attention Maps (`app/ml/attention.py`)**: Backpropagation is unavailable in an ONNX Runtime session, so visual importance is measured without gradients. The image is divided into a 6 x 6 grid, each cell is masked in turn (a patch roughly a third of a cell, filled with the normalized dataset mean), the graph is re-run, and the drop in the predicted class probability is recorded — cells whose removal hurts the prediction most are the cells the model relied on. The 36 perturbed copies are scored in chunks of 6 grid cells, because a full grid in one pass would inflate the runtime's activation arena beyond what a 512 MB instance allows. The normalized map is blended over the photograph with a thermal palette at 45% alpha and capped at 640 px. The API returns it as `attention_heatmap` with `explanation_method: "occlusion"`.
- **On-device Fallback (`frontend/src/services/clientInference.ts`)**: Runs the same `onnx/model.onnx` through ONNX Runtime Web, fetching the graph from the Hugging Face Hub once and caching it in browser Cache Storage so identification keeps working when the API is unreachable. It reuses the identical 260 px nearest-resize + ImageNet normalization contract, so a client prediction and a server prediction see the same pixels. Attention maps stay server-side; the browser path returns none rather than inventing one.

### B. Persistence Layer (`Supabase PostgreSQL`)
- **`species` Table**: Stores ornithological taxonomy (IOC standards), family, order, dietary niche, habitat typologies, geographical distribution, conservation status (IUCN Red List), and plumage identification notes.
- **Curated Subset of Model Classes**: The catalog holds 20 hand-authored monographs, a subset of the 525 classifier classes. Only six model labels resolve to a curated entry — `PEACOCK` -> `indian-peafowl`, `BARN OWL` -> `barn-owl`, `INDIAN VULTURE` -> `indian-vulture`, `OSPREY` -> `osprey`, `INDIAN ROLLER` -> `indian-roller`, `HOUSE SPARROW` -> `house-sparrow`. The remaining 519 classes are still identifiable: they are labelled with a slug and display name derived from the model label, with no scientific name, monograph, or catalog row attached.
- **`observations` Table**: Stores geolocated field sightings, predicted species, confidence score, individual bird count, behavioral dynamics (foraging, nesting, courtship display), weather conditions, and observer notes.
- **Row-Level Security (RLS)**: Enforces access control at the database engine level. Public/demo observations are universally readable, while user-submitted observations can only be updated or deleted by their verified creator (`auth.uid() = user_id`).

### C. Storage Service (`Supabase Storage`)
- Dedicated `bird-observations` bucket stores uploaded specimen imagery.
- Server-side validation restricts uploads to valid JPEG, PNG, and WebP media under 10MB.
- Files are saved with unique UUID hashes to prevent collisions and path traversals.

### D. Geospatial Mapping (`Leaflet + OpenStreetMap`)
- Zero paid API dependencies.
- Custom colored SVG map pins categorized by ecological habitat (Forest, Wetland, Coastal, Urban, Mountain, Garden).
- Coordinate safety: Coordinates can be fuzzed or rounded to avoid publishing precise nest locations of vulnerable taxa.

---

## 3. Data Flow Diagram

```
User uploads / captures image
              │
              ▼
FastAPI `/api/predict` validates file format & size
              │
              ▼
Nearest resize to 260px & ImageNet normalization (`app/ml/preprocessing.py`)
              │
              ▼
EfficientNet-B2 ONNX graph computes logits for 525 species
              │
              ▼
Softmax (mirror-flip TTA averaged) ranks the Top-5 candidates
              │
              ▼
Occlusion attention masks grid cells & re-runs the graph -> renders attention heatmap
              │
              ▼
Inference response sent to client with confidence tier & natural-history data
              │
              ▼
User logs observation with GPS, habitat, bird count & notes
              │
              ▼
FastAPI `/api/observations` persists record to Supabase PostgreSQL & Storage
              │
              ▼
Dashboard metrics and Leaflet map instantly reflect updated field sightings
```
