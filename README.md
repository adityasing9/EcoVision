# EcoVision — AI-Powered Bird Biodiversity & Environmental Monitoring Platform

[![Live Demo](https://img.shields.io/badge/Live%20Demo-Vercel-000000?style=for-the-badge&logo=vercel&logoColor=white)](https://ecovision-525.vercel.app/)
[![GitHub Repository](https://img.shields.io/badge/GitHub-EcoVision-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/adityasing9/EcoVision)

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat&logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.111-009688?style=flat&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![OpenAI Vision](https://img.shields.io/badge/OpenAI%20Vision-gpt--6--luna-412991?style=flat&logo=openai&logoColor=white)](https://platform.openai.com/docs/api-reference/responses)
[![ONNX Runtime](https://img.shields.io/badge/ONNX%20Runtime-1.20+-005CED?style=flat&logo=onnx&logoColor=white)](https://onnxruntime.ai)
[![React](https://img.shields.io/badge/React-18.3-61DAFB?style=flat&logo=react&logoColor=black)](https://reactjs.org)
[![Vite](https://img.shields.io/badge/Vite-5.4-646CFF?style=flat&logo=vite&logoColor=white)](https://vitejs.dev)
[![Supabase](https://img.shields.io/badge/Supabase-PostgreSQL%20%26%20Storage-3ECF8E?style=flat&logo=supabase&logoColor=white)](https://supabase.com)
[![PWA](https://img.shields.io/badge/PWA-WebAPK%20Ready-3ECF8E?style=flat&logo=pwa&logoColor=white)](https://ecovision-525.vercel.app/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

> **"See. Identify. Understand Biodiversity."**  
> *EcoVision is an AI-assisted biodiversity monitoring platform that identifies bird species from images and transforms wildlife observations into structured ecological data for biodiversity awareness, environmental education, and preliminary environmental monitoring.*
>
> Classification is served by **OpenAI's vision model [`gpt-6-luna`](https://platform.openai.com/docs/api-reference/responses)** through the Responses API, bound to a strict JSON schema and authenticated with a server-side key that never reaches the browser. The fine-tuned [**`chriamue/bird-species-classifier`**](https://huggingface.co/chriamue/bird-species-classifier) checkpoint — **EfficientNet-B2 over 525 species** — remains the server-side fallback provider and the browser's offline engine, where the same ONNX graph runs directly in the page.

🌐 **Live Web Application:** [https://ecovision-525.vercel.app/](https://ecovision-525.vercel.app/)  
📦 **GitHub Repository:** [https://github.com/adityasing9/EcoVision](https://github.com/adityasing9/EcoVision)  
🔌 **Deployed API:** `POST https://ecovision-api-iota.vercel.app/api/predict`

---

## 1. Project Overview

**EcoVision** is a production-quality environmental intelligence platform. Unlike standard computer vision demos that conclude with an isolated classification label, EcoVision bridges deep learning with ornithological field science. It empowers naturalists, researchers, students, and citizens to:

- Capture or upload bird photographs directly from browsers and mobile devices.
- Identify species with the **OpenAI vision model (`gpt-6-luna`) as the primary provider**, falling back to the local **EfficientNet-B2 (ONNX)** graph over 525 species when the hosted provider is not configured.
- Inspect model confidence across standardized certainty tiers with the ranked candidate distribution.
- Understand model visual focus through an **occlusion-sensitivity attention map** (ONNX provider).
- Enrich raw sightings with IUCN conservation status, dietary niches, behavioral dynamics, and ecological services.
- Record structured field observations with GPS coordinates, habitat categories, bird counts, and observer field notes into a **Supabase PostgreSQL** database.
- Visualize geospatial patterns on an interactive **Leaflet + OpenStreetMap** map.
- Track real-time biodiversity trends on a scientific analytics dashboard.

---

## 2. Environmental Problem

Biodiversity is collapsing worldwide at an unprecedented rate, yet tracking avian populations remains labor-intensive and difficult to standardize:
- Amateur wildlife sightings often lack taxonomical precision and structured metadata.
- Images taken by birders remain siloed on local phone galleries or social media without scientific utility.
- Casual observers lack immediate access to authoritative IUCN threat data and habitat context.
- Most machine learning classifiers operate as black boxes, providing zero visibility into why a species was selected.

---

## 3. The EcoVision Solution

EcoVision solves this by creating a continuous observational workflow:

$$\text{Field Photograph} \longrightarrow \text{Vision Model Inference} \longrightarrow \text{Confidence and Attention Map} \longrightarrow \text{Ecological Context} \longrightarrow \text{Structured Journal Record} \longrightarrow \text{Geospatial Map and Analytics}$$

```mermaid
flowchart LR
    A["📷 Field Photograph"] --> B["🧠 Vision Model Inference"]
    B --> C["🎯 Confidence & Attention Map"]
    C --> D["🌿 Ecological Context"]
    D --> E["📓 Structured Journal Record"]
    E --> F["🗺️ Geospatial Map & Analytics"]
```

By grounding image classification in ecological taxonomy, behavioral notes, and habitat classifications, sightings transform into structured datasets suitable for preliminary environmental monitoring and biodiversity education.

---

## 4. Key Features

- **Dual-Provider Identification Engine (one response contract, two providers)**:
  - **Primary — OpenAI vision (`gpt-6-luna`)**: The Responses API is called with a strict JSON schema, so every answer arrives as machine-parseable fields (`is_bird`, `species`, `scientific_name`, `confidence`, `alternatives`) instead of prose. The API key lives only in Vercel environment variables and is never shipped to the browser.
  - **Fallback — local EfficientNet-B2 (ONNX)**: If `OPENAI_API_KEY` is missing while `MODEL_PROVIDER=openai`, the service logs a warning and switches to the bundled `onnx/model.onnx` graph, so identification degrades instead of failing.
  - **In-Browser Edge ML**: The full EfficientNet-B2 graph (525 species) runs client-side through ONNX Runtime Web, cached in the browser's Cache Storage for instant reuse and privacy-preserving camera identification that keeps working when the API is unreachable.
  - **No fabricated fallbacks**: every number shown comes from a model — the hosted vision model or the neural network; the previous MobileNet-plus-colour-heuristic matcher was removed because it could not name more than 20 hand-tuned species and invented its confidence values.
- **Out-of-Distribution (OOD) & Junk Data Rejection Filter**: The vision model is asked to set `is_bird: false` for non-avian subjects (food, tableware, household objects, furniture, background scenery), and the shared score floor rejects anything below 0.25 — a solid-colour frame is reported as "No Bird Detected" instead of being forced into a species.
- **Progressive Web App (PWA) & WebAPK Native Installation**: Installable directly from the browser on Android, iOS, and Desktop. Android WebAPK minting provides a dedicated standalone app with adaptive maskable icons and zero browser badges. Includes service worker caching (`sw.js`) and in-app install prompt integration.
- **Occlusion Attention Maps**: Interactive toggle revealing which regions of the photograph most influenced the prediction (gradient-free, so it runs on the exported ONNX graph). The local ONNX provider produces this overlay; the OpenAI provider returns no map rather than a fabricated one.
- **Ranked Candidate Distribution**: Exposes classification uncertainty as an ordered candidate list — authentic softmax probabilities across all 525 classes on the ONNX path, and the vision model's own calibrated confidence plus up to four alternatives on the OpenAI path.
- **Confidence Tiers**: Configurable thresholds categorizing results into *Likely identified* ($\ge 80\%$), *Possible identification* ($50\%-79\%$), and *Identification uncertain* ($< 50\%$).
- **Digital Field Journal**: Full field notebook with search, habitat filtering, specimen detail modals, and personal record curation.
- **Interactive Biodiversity Map**: Powered by Leaflet and OpenStreetMap with custom habitat-coded SVG pins and coordinate protection.
- **Environmental Analytics Dashboard**: Real-time breakdown of habitat distributions, top-recorded species, temporal observation timelines, and confidence metrics.
- **Species Natural History Explorer**: Digital compendium of avian species detailing family, order, dietary niche, behavior, geographic range, and IUCN Red List statuses.
- **In-Browser Field Camera**: Mobile-responsive camera capture using HTML5 MediaDevices with front/rear lens switching.
- **Responsible AI Warnings**: Explicit reminders that AI predictions assist rather than certify scientific truth, emphasizing that recorded observation $\ne$ proof of ecosystem health.

---

## 5. System Architecture

```
                    ┌────────────────────────────┐
                    │      Observer / User       │
                    │  (Android, iOS, Desktop)   │
                    └─────────────┬──────────────┘
                                  │
                                  ▼
                    ┌────────────────────────────┐
                    │   EcoVision PWA / WebAPK   │
                    │    React 18 + Vite + TS    │
                    │  (Tailwind CSS + Leaflet)  │
                    ├────────────────────────────┤
                    │  • Service Worker (sw.js)  │
                    │  • Cache Storage (Offline) │
                    │  • ONNX Runtime Web Engine │
                    │    - EfficientNet-B2       │
                    │    - 525 species classes   │
                    │    - Cached ONNX graph     │
                    │    - Strict OOD gating     │
                    └───────┬────────────┬───────┘
                            │            │ Direct PostgREST
              HTTPS / REST  │            ▼
                    ┌───────▼────┐   ┌────────────────────────────┐
                    │  FastAPI   │   │      Supabase Cloud        │
                    │  Backend   │   │  • PostgreSQL DB (RLS)     │
                    ├────────────┤   │  • Storage (Image Buckets) │
                    │ OpenAI     │   │  • Auth (JWT Tokens)       │
                    │ gpt-6-luna │   └────────────────────────────┘
                    │ fallback:  │
                    │ ONNX B2    │
                    └────────────┘
```

---

## 6. Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React 18, Vite, TypeScript, Tailwind CSS, React Router DOM, Lucide Icons |
| **PWA & Mobile** | Web App Manifest, Service Worker (Cache API), WebAPK, Maskable PNG Icons |
| **Client Edge ML** | ONNX Runtime Web (EfficientNet-B2, 525 classes), Cache Storage model caching, HTML5 Canvas preprocessing |
| **Mapping** | Leaflet, OpenStreetMap (Zero paid API keys required) |
| **Backend API** | Python 3.12+, FastAPI, Uvicorn, Pydantic V2 |
| **Model Serving** | Provider switch (`MODEL_PROVIDER=openai\|onnx`), OpenAI Responses API (`gpt-6-luna`), server-side API key, 768 px JPEG downscale |
| **Machine Learning**| OpenAI vision model (primary), EfficientNet-B2 (ONNX fallback), ONNX Runtime, NumPy, Pillow, Hugging Face Hub |
| **Explainability** | Occlusion-sensitivity attention maps (gradient-free, ONNX provider) |
| **Database** | Supabase Managed PostgreSQL with Row-Level Security (RLS) |
| **Storage** | Supabase Storage (`bird-observations` public bucket) |
| **Authentication** | Supabase Auth (JWT Bearer Token verification) |
| **Testing** | Pytest, FastAPI TestClient |
| **DevOps & Cloud** | Multi-stage Dockerfile, Docker Compose, Vercel Production Deployment |

---

## 7. Repository Directory Structure

```
EcoVision/
├── backend/
│   ├── app/
│   │   ├── api/endpoints/       # REST endpoints (predict, observations, species, map, auth, dashboard)
│   │   ├── core/                # Settings, security, and CORS configuration
│   │   ├── db/                  # Supabase database client and initial seed data
│   │   ├── ml/                  # Provider switch (OpenAI vision + ONNX fallback), occlusion maps, 525-species labels
│   │   ├── schemas/             # Pydantic V2 validation schemas
│   │   └── services/            # Observation service and image storage management
│   ├── tests/                   # Pytest test suite & end-to-end acceptance tests
│   ├── Dockerfile               # Deployment image (ONNX Runtime, no torch)
│   └── requirements.txt
├── frontend/
│   ├── public/                  # Manifest, service worker (sw.js), species photos, PWA PNG icons
│   ├── src/
│   │   ├── components/          # Reusable UI components (Navbar, ConfidenceBadge, GradCamViewer, Map, etc.)
│   │   ├── pages/               # IdentifyPage, JournalPage, MapPage, DashboardPage, SpeciesPage, AboutPage
│   │   ├── services/            # Client-side inference, Supabase client, REST API client
│   │   └── types/               # TypeScript interfaces and domain taxonomy types
│   └── package.json
├── training/                    # Standalone PyTorch training pipeline, data augmentations & evaluation
├── docker-compose.yml           # Full-stack container orchestration
└── README.md                    # Platform documentation
```

---

## 8. AI Methodology & Provider Architecture

EcoVision serves identification through **one response contract and two interchangeable providers**, so a deployment can trade the hosted model's open-ended species knowledge against a self-contained local graph without changing the API, the confidence tiers, or the UI.

### Provider Selection
| Environment variable | Default | Role |
| :--- | :--- | :--- |
| `MODEL_PROVIDER` | `openai` | Serving provider: `openai` calls the hosted vision model, `onnx` runs the local EfficientNet-B2 graph. |
| `OPENAI_API_KEY` | *empty* | Server-side credential for the OpenAI provider, set in Vercel environment variables (or a local `.env`). It never reaches the browser and never appears in an API response. |
| `OPENAI_MODEL` | `gpt-6-luna` | Model name sent with each identification request. |
| `MODEL_ID` | `chriamue/bird-species-classifier` | Checkpoint behind the `onnx` provider. |
| `MODEL_ONNX_PATH` | *empty* | Optional local `model.onnx` override; by default the graph is fetched from the Hub. |

**Fallback behaviour**: `MODEL_PROVIDER=openai` with an empty `OPENAI_API_KEY` does not take the service down. Startup logs `MODEL_PROVIDER=openai but OPENAI_API_KEY is empty; falling back to the local ONNX model.` and serves the `onnx` provider for that instance. `GET /api/health` names the live provider in `ml_system.runtime`.

### 1. Primary Provider — OpenAI Vision (`gpt-6-luna`)
- `app/ml/openai_classifier.py` posts one image plus an ornithologist instruction to the **Responses API** (`https://api.openai.com/v1/responses`); the key is read server-side and attached to that request only.
- **Structured answer, not prose**: the request sets a strict JSON schema (`type: "json_schema"`, `strict: true`, `additionalProperties: false`) requiring `is_bird` (boolean), `species` (string), `scientific_name` (string), `confidence` (number, 0–1) and `alternatives` (array of `{ species, confidence }`, up to four). The reply is parsed as JSON, so a prose answer cannot reach the ranking step.
- **Token cost bounded at upload**: the photograph is converted to RGB, thumbnailed to a **768 px longest edge** (LANCZOS), re-encoded as **JPEG quality 80** and sent as a base64 `data:` URL. Larger uploads add cost and latency without improving identification.
- **Latency**: 4–8 s per image through the deployed function `POST https://ecovision-api-iota.vercel.app/api/predict`.
- **Not restricted to the 525 classes**: free-text species names are resolved against the curated monographs first, then the 525 model labels, then slugified. A species outside the label set keeps the model's own name and simply has no monograph row.
- **No attention map**: the OpenAI path returns `attention_heatmap: null` and `explanation_method: null`; the provider states no spatial evidence, so none is invented.
- **No accuracy claim**: the provider's only observed evidence is the spot checks in §10 — no benchmark, precision, or recall has been measured.

### 2. Fallback Provider — Local EfficientNet-B2 (ONNX)
The properties below describe the `onnx` provider and the in-browser engine, which share one graph and one preprocessing contract.

| Property | Value |
| :--- | :--- |
| Checkpoint | [`chriamue/bird-species-classifier`](https://huggingface.co/chriamue/bird-species-classifier) (MIT) |
| Architecture | EfficientNet-B2, fine-tuned on the 525-class Kaggle "Birds 525 Species" dataset |
| Reported accuracy | 96.8% top-1 on the author's validation split (not re-measured here) |
| Graph | `onnx/model.onnx` — input `pixel_values [batch, 3, 260, 260]`, output `logits [batch, 525]` |
| Preprocessing | Nearest-neighbour resize to 260×260, scale to [0,1], ImageNet mean `[0.485, 0.456, 0.406]` / std `[0.47853944, 0.4732864, 0.47434163]` |
| Label map | `backend/app/ml/model_labels.py` and `frontend/src/services/modelLabels.ts`, pinned to the checkpoint's `id2label` and validated at import |

- `app/ml/model.py` opens the ONNX session once during the FastAPI lifespan; `onnxruntime` is imported lazily, so an OpenAI deployment never pays for it. When the session does open, it refuses to start if the graph's class count disagrees with the bundled 525-entry label map.
- Mirror test-time augmentation averages the softmax of the photograph and its horizontal flip; passes are batched into the single session call.
- Preprocessing lives in `app/ml/preprocessing.py`, deliberately byte-identical in behaviour to the browser implementation.
- **Runtime footprint**: ~345 MB peak RSS with attention maps, versus ~642 MB for the equivalent PyTorch build — which is what makes a 512 MB instance viable.
- Requests are decoded under a **30 MP budget** and served from the threadpool, so one large upload cannot exhaust memory or stall the health probe.

### 3. Shared Confidence Gating & Species Resolution
Both providers feed the same gate, so switching providers never changes what counts as a confident record.
- **Provider-declared non-bird**: `is_bird: false` short-circuits to `is_non_bird: true`, "No Bird Detected", before any candidates are ranked.
- **No bird**: top probability below 0.25 → `is_non_bird: true`, "No Bird Detected".
- **Ambiguous**: below the 0.70 strict threshold, or a top-1/top-2 margin under 0.15 → `is_non_bird: true`, "No Exact Species Match". EcoVision refuses to guess rather than logging a species it cannot separate.
- **Confidence tiers**: *Likely identified* (≥ 0.80), *Possible identification* (0.50–0.79), *Identification uncertain* (< 0.50).
- **Species resolution**: a returned name is matched against the curated monographs (common or scientific name, normalised), then the 525 model labels, then slugified. Only the first two steps carry taxonomy, so a slug-only species is identifiable but has no local monograph.
- Non-bird results cannot be journaled from the UI, and the backend rejects them again at the service layer.

### 4. In-Browser Offline Engine (client-side ONNX)
- Runs the full graph with **ONNX Runtime Web** (single-threaded WASM; no cross-origin isolation headers required) and remains the identification path when the API is unreachable.
- The ~34 MB graph is fetched once from the Hugging Face Hub and stored in **Cache Storage**, so later sessions start instantly and the app still works offline after the first run.
- `frontend/src/services/inferenceMath.ts` holds the DOM-free preprocessing/softmax/top-k maths so it is unit-checkable against the Python reference.

### 5. Explainability (ONNX Provider Only)
- Grad-CAM needs backpropagation, which an ONNX session cannot provide, so the server produces an **occlusion-sensitivity map** instead: a 6×6 grid, each cell masked with the dataset mean and re-scored in chunks of six to bound the activation arena, then blended over the photograph at 45% and capped at 640 px.
- The API exposes it as `attention_heatmap` with `explanation_method: "occlusion"`. The OpenAI path and the browser path report no map rather than inventing one.

---

## 9. Supported Bird Species Catalog

The local **525-class** model defines the explorer's catalog. The Species Explorer lists all of them: six carry a full curated monograph, and every remaining class is presented by the name derived from its model label.

The OpenAI provider is **not confined to those 525 classes**. It returns free-text species names, which resolve against the curated monographs first — so a returned "White-throated Kingfisher" or "Sarus Crane" maps onto a real monograph — and fall through to a slug with no monograph only when no curated entry and no model label match. The local 525-class graph cannot represent such a species at all: asked for a White-throated Kingfisher it answered *Rudy Kingfisher* at 92.9%.

**Curated monographs that are also classifier classes (6):**
- **Indian Peafowl** (*Pavo cristatus*) — model class `PEACOCK`
- **Barn Owl** (*Tyto alba*)
- **Indian Vulture** (*Gyps indicus*) — Critically Endangered
- **Osprey** (*Pandion haliaetus*)
- **Indian Roller** (*Coracias benghalensis*)
- **House Sparrow** (*Passer domesticus*)

**Reference monographs (14, nameable only by the OpenAI provider):** White-throated Kingfisher, Great Hornbill, Red Junglefowl, Brahminy Kite, Black-crowned Night Heron, Purple Sunbird, Black-rumped Flameback, Spot-billed Pelican, Red-vented Bulbul, Sarus Crane, Oriental Magpie-Robin, Painted Stork, Eurasian Spoonbill, and Spotted Owlet are kept in the explorer as field reference. The 525-class ONNX graph has no matching class and cannot predict them; the OpenAI provider can name them, and the name then resolves to the monograph above.

Species ids are derived deterministically from the model labels (`MODEL_LABELS[i]` → slug, with the six curated mappings above), guarded against duplicates in both runtimes.

---

## 10. Model Provenance & Evaluation Scope

EcoVision **does not train a classifier** and **publishes no accuracy figure for the OpenAI provider**. Two different provenance stories sit behind the same endpoint.

**Primary provider — OpenAI `gpt-6-luna`**
- **Method**: a hosted vision model called through the Responses API under a strict JSON schema. EcoVision does not fine-tune, cache, or ship its weights; they are not part of this repository.
- **Accuracy**: none measured. No validation split, precision/recall/F1, or confusion matrix has been computed for this provider, so no metric is quoted.
- **Spot checks through the deployed function** (single photographs, `POST https://ecovision-api-iota.vercel.app/api/predict`, 4–8 s per image): Indian Peafowl 99%, House Sparrow 97%, White-throated Kingfisher 99%, and a solid-colour frame correctly rejected as "No Bird Detected". These are spot checks, not a benchmark: they show the contract, the out-of-set naming and the rejection path work end to end, nothing more.

**Fallback provider — `chriamue/bird-species-classifier` (EfficientNet-B2, ONNX)**
- **Source**: `chriamue/bird-species-classifier`, MIT licensed, trained on the Kaggle "Birds 525 Species" dataset (84,635 train / 2,625 validation images).
- **Reported metric**: 96.8% validation top-1, loss 0.1379 — quoted from the model card, *not* independently reproduced here. No precision/recall/F1 or confusion matrix is claimed for the 525-class label set.
- **Label integrity**: `backend/app/ml/model_labels.py` and `frontend/src/services/modelLabels.ts` are generated from the checkpoint's own `config.json` and asserted against its 525 outputs at runtime.
- **Spot checks during the ONNX migration** (single photographs, CPU): Indian Peafowl 99.0%, House Sparrow 89.5%, White-throated Kingfisher → *Rudy Kingfisher* 92.9%. The kingfisher case is a genuine limitation: the dataset has no White-throated Kingfisher class, so the closest class wins.

The legacy `training/` scripts remain for reference but describe a different (20-class, ResNet-era) experiment and are **not** the pipeline behind the deployed model.

---

## 11. Database Schema & Security

Relational PostgreSQL schema managed in Supabase:
- **`public.species`**: Primary taxonomy table indexed by slug identifier.
- **`public.observations`**: Stores geolocated observation entities with foreign key references to species, user IDs, bird counts, habitat, and environmental notes.
- **Row-Level Security (RLS)**:
  - `Public Read Species`: Anyone can query natural-history profiles.
  - `Read Observations`: Demo sightings and public records are readable by all; private sightings are restricted to `auth.uid() = user_id`.
  - `Insert/Update/Delete`: Enforces user identity checks. Privileged service credentials remain strictly server-side.

---

## 12. Local Development & PWA Installation Setup

### Prerequisites
- Python 3.10 or higher
- Node.js 18+ and npm
- Git

### 1. Clone the Repository
```bash
git clone https://github.com/adityasing9/EcoVision.git
cd EcoVision
```

### 2. Backend Setup
```bash
cd backend
python -m venv venv
# Windows:
.\venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate

pip install -r requirements.txt
cp ../.env.example .env
# Edit .env with your Supabase credentials, then choose the identification provider
# (defaults when unset: MODEL_PROVIDER=openai, OPENAI_MODEL=gpt-6-luna):
#   MODEL_PROVIDER=openai    -> hosted OpenAI vision model (primary); needs OPENAI_API_KEY
#   OPENAI_MODEL=gpt-6-luna  -> model name sent with each request
#   OPENAI_API_KEY=...       -> server-side only; if empty, startup logs a warning and uses ONNX
#   MODEL_PROVIDER=onnx      -> local EfficientNet-B2 graph, no outbound model calls

# Seed the database species and demo records:
python -m app.db.seeds

# Start FastAPI server:
uvicorn app.main:app --reload --port 8000
```
Backend API will be live at `http://localhost:8000` (Docs: `http://localhost:8000/docs`). The key belongs in the backend environment only; it is never exposed through a `VITE_*` variable or bundled into the frontend.

### 3. Frontend Setup
```bash
cd ../frontend
npm install
npm run dev
```
Frontend will be live at `http://localhost:5173`.

### 4. PWA Installation (Zero-Badge WebAPK Mobile & Desktop)

EcoVision is fully compliant with Google WebAPK and PWA standards:
- **Android (Chrome)**:
  1. If an older browser shortcut exists on your home screen, delete/remove it first.
  2. Open `https://ecovisionai.vercel.app/` in Google Chrome and refresh once.
  3. Tap the **"Install App"** button in the EcoVision navbar, or tap Chrome's three dots (`⋮`) $\rightarrow$ **"Install app"**.
  4. Tap **Install** on the system dialog. Android mints a native **WebAPK package**—the resulting icon appears in your home screen and app drawer **without any Chrome browser badge**.
- **iOS (Safari)**:
  1. Open `https://ecovisionai.vercel.app/` in Safari.
  2. Tap the **Share** button ($\uparrow$).
  3. Tap **"Add to Home Screen"** $\rightarrow$ **Add**.
- **Desktop (Chrome / Edge / Brave)**:
  - Click the **Install** icon in the browser address bar, or tap the **"Install App"** button in the EcoVision navbar.

---

## 13. Automated Testing Suite

EcoVision features an automated pytest test suite covering API health, prediction, the OpenAI provider contract (JSON-schema parsing, candidate ranking, 768 px downscaling, species resolution), occlusion attention-map generation, species retrieval, observation persistence, dashboard metrics, and end-to-end user workflows:

```bash
cd backend
pytest tests
```

To run the complete end-to-end acceptance test:
```bash
python -m tests.test_end_to_end_acceptance
```

---

## 14. Docker Deployment

### Run Complete Stack with Docker Compose
```bash
docker compose up --build
```

### Build Backend Standalone Container
```bash
docker build -t ecovision-backend ./backend
docker run -p 8000:8000 -e PORT=8000 ecovision-backend
```

### Deploy the API to Render

`render.yaml` and `backend/Dockerfile` are ready for a Render Blueprint:

1. Push the repository to GitHub and create a **New Blueprint Instance** pointing at it (or `render services create` with `--runtime docker --root-directory backend`).
2. Set `SUPABASE_URL`, `SUPABASE_ANON_KEY` and `SUPABASE_SERVICE_ROLE_KEY` in the dashboard (`sync: false` keeps them out of git), set `ALLOWED_ORIGINS` to the deployed frontend origin, and add the identification settings: `MODEL_PROVIDER=openai`, `OPENAI_MODEL=gpt-6-luna`, and `OPENAI_API_KEY` as a secret environment variable. Without the key the service logs a warning and serves the local ONNX graph instead.
3. The image pre-downloads `onnx/model.onnx` at build time, so the `onnx` fallback provider and any cold start never fetch the graph.

The service needs ~345 MB, which fits Render's free 512 MB instance; the local probe is `GET /api/health`.

Compatible with:
- Google Cloud Run
- Render
- Railway
- AWS ECS / App Runner

> **Deployment status (this branch):** the web app is live at **https://ecovision-525.vercel.app/**, and identification is served by the Vercel serverless function **`POST https://ecovision-api-iota.vercel.app/api/predict`** on the OpenAI provider (`gpt-6-luna`), with the local ONNX graph as fallback. The browser keeps its own 525-class ONNX engine, so the app still identifies birds with no backend reachable. The Render API is prepared but not yet provisioned — the target Render workspace is already at its 25-service Hobby limit.

---

## 15. Responsible AI & Ethical Birding Guidelines

1. **AI Decision Support**: The model is an identification assistant. Predictions should always be cross-referenced with plumage patterns, vocalizations, and seasonal range maps.
2. **Coordinate Blurring**: Coordinates are rounded on public map endpoints to obscure precise nest locations of threatened or sensitive species.
3. **No Wildlife Harassment**: Never use automated bird playback tools to flush or harass breeding birds. Keep a safe distance from nests and roosting sites.
4. **Recorded Observation $\ne$ Proof**: Individual sightings do not substitute for multi-year peer-reviewed ecological surveys.
5. **Data Integrity & Junk Data Filtering**: Field observations must represent real wild bird encounters. Provider-declared non-bird results and the shared score floor block inanimate subjects from contaminating biodiversity tracking records.
6. **Free-Text Species Names**: The OpenAI provider answers with names rather than a fixed class index, so a name can fall outside the curated catalog and arrive without a local monograph. An unmatched name is a lead to verify against a field guide, not a record to publish.

---

## 16. License & Academic Attribution

This project is licensed under the **MIT License**. Created for academic demonstration, environmental science presentations, and AI/ML portfolio evaluation.
