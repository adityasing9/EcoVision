# EcoVision — AI-Powered Bird Biodiversity & Environmental Monitoring Platform

[![Live Demo](https://img.shields.io/badge/Live%20Demo-Vercel-000000?style=for-the-badge&logo=vercel&logoColor=white)](https://ecovisionai.vercel.app/)
[![GitHub Repository](https://img.shields.io/badge/GitHub-EcoVision-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/adityasing9/EcoVision)

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat&logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.111-009688?style=flat&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![PyTorch](https://img.shields.io/badge/PyTorch-2.2+-EE4C2C?style=flat&logo=pytorch&logoColor=white)](https://pytorch.org)
[![React](https://img.shields.io/badge/React-18.3-61DAFB?style=flat&logo=react&logoColor=black)](https://reactjs.org)
[![Vite](https://img.shields.io/badge/Vite-5.4-646CFF?style=flat&logo=vite&logoColor=white)](https://vitejs.dev)
[![Supabase](https://img.shields.io/badge/Supabase-PostgreSQL%20%26%20Storage-3ECF8E?style=flat&logo=supabase&logoColor=white)](https://supabase.com)
[![PWA](https://img.shields.io/badge/PWA-WebAPK%20Ready-3ECF8E?style=flat&logo=pwa&logoColor=white)](https://ecovisionai.vercel.app/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

> **"See. Identify. Understand Biodiversity."**  
> *EcoVision is an AI-assisted biodiversity monitoring platform that identifies bird species from images and transforms wildlife observations into structured ecological data for biodiversity awareness, environmental education, and preliminary environmental monitoring.*

🌐 **Live Web Application:** [https://ecovisionai.vercel.app/](https://ecovisionai.vercel.app/)  
📦 **GitHub Repository:** [https://github.com/adityasing9/EcoVision](https://github.com/adityasing9/EcoVision)

---

## 1. Project Overview

**EcoVision** is a production-quality environmental intelligence platform. Unlike standard computer vision demos that conclude with an isolated classification label, EcoVision bridges deep learning with ornithological field science. It empowers naturalists, researchers, students, and citizens to:

- Capture or upload bird photographs directly from browsers and mobile devices.
- Perform deep-learning inference using **PyTorch ResNet-50** transfer learning.
- Inspect model confidence across standardized certainty tiers with top-3 alternative candidates.
- Understand model visual focus through **Grad-CAM** (*Gradient-weighted Class Activation Mapping*).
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

$$\text{Field Photograph} \longrightarrow \text{PyTorch Inference} \longrightarrow \text{Confidence and Grad-CAM} \longrightarrow \text{Ecological Context} \longrightarrow \text{Structured Journal Record} \longrightarrow \text{Geospatial Map and Analytics}$$

```mermaid
flowchart LR
    A["📷 Field Photograph"] --> B["🧠 PyTorch Inference"]
    B --> C["🎯 Confidence & Grad-CAM"]
    C --> D["🌿 Ecological Context"]
    D --> E["📓 Structured Journal Record"]
    E --> F["🗺️ Geospatial Map & Analytics"]
```

By grounding image classification in ecological taxonomy, behavioral notes, and habitat classifications, sightings transform into structured datasets suitable for preliminary environmental monitoring and biodiversity education.

---

## 4. Key Features

- **Dual-Engine Computer Vision Architecture**:
  - **In-Browser Edge ML**: Client-side inference powered by MobileNet fused with real-time colorimetric extraction (crimson red, slate grey, golden yellow, chestnut brown, electric blue, pure white, deep black) for zero cold-start, privacy-preserving, camera-based identification.
  - **Cloud/Server Engine**: PyTorch ResNet-50 with extensible architecture loader (supporting MobileNet, EfficientNet, and ConvNeXt).
- **Out-of-Distribution (OOD) & Junk Data Rejection Filter**: Automatic detection and rejection of non-avian subjects (food, tableware, household objects, furniture, background scenery) using composite ImageNet class probability thresholds and score floors, preventing spurious observations from corrupting biodiversity records.
- **Progressive Web App (PWA) & WebAPK Native Installation**: Installable directly from the browser on Android, iOS, and Desktop. Android WebAPK minting provides a dedicated standalone app with adaptive maskable icons and zero browser badges. Includes service worker caching (`sw.js`) and in-app install prompt integration.
- **Grad-CAM Explainability**: Interactive toggle revealing convolutional layer attention heatmaps overlaid directly on the specimen photograph.
- **Top-3 Alternative Candidates**: Exposes classification uncertainty with authentic probability bars.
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
                    │  • Client Edge ML Engine   │
                    │    - MobileNet Backbone    │
                    │    - Colorimetric Profiler │
                    │    - Synthetic Grad-CAM    │
                    │    - OOD Junk Filter       │
                    └───────┬────────────┬───────┘
                            │            │ Direct PostgREST
              HTTPS / REST  │            ▼
                    ┌───────▼────┐   ┌────────────────────────────┐
                    │  FastAPI   │   │      Supabase Cloud        │
                    │  Backend   │   │  • PostgreSQL DB (RLS)     │
                    ├────────────┤   │  • Storage (Image Buckets) │
                    │  PyTorch   │   │  • Auth (JWT Tokens)       │
                    │ ResNet-50  │   └────────────────────────────┘
                    └────────────┘
```

---

## 6. Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React 18, Vite, TypeScript, Tailwind CSS, React Router DOM, Lucide Icons |
| **PWA & Mobile** | Web App Manifest, Service Worker (Cache API), WebAPK, Maskable PNG Icons |
| **Client Edge ML** | MobileNet, HTML5 Canvas Colorimetric Analyzer, Synthetic Heatmap Generator, OOD Filter |
| **Mapping** | Leaflet, OpenStreetMap (Zero paid API keys required) |
| **Backend API** | Python 3.10+, FastAPI, Uvicorn, Pydantic V2 |
| **Machine Learning**| PyTorch, Torchvision, Pillow, NumPy, Scikit-learn |
| **Explainability** | Grad-CAM (Gradient-weighted Class Activation Mapping) |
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
│   │   ├── ml/                  # PyTorch ResNet-50 classifier, Grad-CAM, species mappings
│   │   ├── schemas/             # Pydantic V2 validation schemas
│   │   └── services/            # Observation service and image storage management
│   ├── tests/                   # Pytest test suite & end-to-end acceptance tests
│   ├── Dockerfile               # Multi-stage container build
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

## 8. AI Methodology & Dual-Engine Architecture

EcoVision implements a resilient **Dual-Engine Architecture** ensuring seamless field operations under any connectivity conditions:

### 1. In-Browser Edge ML Engine (Client-Side)
- **Zero Cold Start**: Runs directly in the observer's browser via MobileNet transfer heuristics.
- **Multimodal Feature Fusion**: Combines neural logits with real-time RGB/HSV colorimetric profiling:
  - *Colorimetric channels*: Crimson Red, Golden Yellow, Electric/Ultramarine Blue, Chestnut Brown, Slate Grey, Pure White, and Deep Black.
  - *Heuristic Discrimination*: Distinguishes closely-related raptors (e.g. Osprey vs. Brahminy Kite), wetland waders (Sarus Crane vs. Painted Stork vs. Eurasian Spoonbill), and woodland drummers (Black-rumped Flameback vs. Red Junglefowl).
- **Client-Side Grad-CAM Heatmaps**: Generates focused spatial saliency overlays indicating the anatomical regions driving classification decisions.

### 2. Server-Side PyTorch Deep Learning Engine (Cloud)
- **Deep Residual Backbone**: Transfer learning based on ImageNet-pretrained **ResNet-50** (`layer4[-1]` bottleneck gradients).
- **Model Loader Lifecycle**: Model weights are loaded once in memory when the FastAPI application starts (`app/main.py` lifespan context), avoiding request-time model instantiation latency.
- **Modular Architecture Factory (`ModelFactory`)**: New neural architectures (such as MobileNetV3 or EfficientNet) can be configured via `MODEL_ARCHITECTURE` environment variable without rewriting endpoints.
- **Inference Pipeline**:
  - Resizes input image to $256\times 256$, applies Center Crop to $224\times 224$.
  - Normalizes with ImageNet channel means `[0.485, 0.456, 0.406]` and standard deviations `[0.229, 0.224, 0.225]`.
  - Forward pass produces raw logits, passed through `torch.nn.functional.softmax` to yield authentic probabilities.
  - Computes exact Grad-CAM gradients with respect to the final convolutional feature maps.

### 3. Out-Of-Distribution (OOD) & Junk Data Filtering Pipeline
To prevent false-positive classifications on everyday non-avian objects (food, plates, furniture, domestic items, indoor scenes), EcoVision integrates a multi-layered rejection pipeline:
- **ImageNet Avian Class Boundary**: Tracks presence and cumulative probability across all 59 ImageNet avian categories with strict word-boundary token matching.
- **Composite Rejection Criterion**:
  $$\text{isOOD} = (\text{totalBirdProb} < 0.035 \land \text{maxBirdProb} < 0.0035) \lor (\neg \text{hasTop5Bird} \land \text{maxBirdProb} < 0.012)$$
- **Score Floor & Chromatic Guarding**: Colorimetric rules (e.g. wader white plumage or wader bill coloration) require verified avian signals (`hasAvianEvidence`) to prevent tableware or food items from triggering species matches. Any candidate with combined score $< 1.0$ immediately returns `is_non_bird: true` with a label of **"No Bird Detected"**.
- **Field Journal Safeguard**: Non-bird predictions disable logging actions in `IdentifyPage` and are explicitly rejected at both frontend API and backend service layers to protect biodiversity datasets from spurious data.

---

## 9. Supported Bird Species Catalog

The platform launches pre-seeded with 20 authentic ornithological profiles:
- **Indian Peafowl** (*Pavo cristatus*) — Phasianidae [Least Concern]
- **White-throated Kingfisher** (*Halcyon smyrnensis*) — Alcedinidae [Least Concern]
- **Great Hornbill** (*Buceros bicornis*) — Bucerotidae [Vulnerable]
- **Red Junglefowl** (*Gallus gallus*) — Phasianidae [Least Concern]
- **Brahminy Kite** (*Haliastur indus*) — Accipitridae [Least Concern]
- **Black-crowned Night Heron** (*Nycticorax nycticorax*) — Ardeidae [Least Concern]
- **Purple Sunbird** (*Cinnyris asiaticus*) — Nectariniidae [Least Concern]
- **Barn Owl** (*Tyto alba*) — Tytonidae [Least Concern]
- **Indian Vulture** (*Gyps indicus*) — Critically Endangered
- **Black-rumped Flameback** (*Dinopium benghalense*) — Picidae [Least Concern]
- **Spot-billed Pelican** (*Pelecanus philippensis*) — Pelecanidae [Near Threatened]
- **Red-vented Bulbul** (*Pycnonotus cafer*) — Pycnonotidae [Least Concern]
- **Osprey** (*Pandion haliaetus*) — Pandionidae [Least Concern]
- **Sarus Crane** (*Antigone antigone*) — Gruidae [Vulnerable]
- **Oriental Magpie-Robin** (*Copsychus saularis*) — Muscicapidae [Least Concern]
- **Painted Stork** (*Mycteria leucocephala*) — Ciconiidae [Near Threatened]
- **Eurasian Spoonbill** (*Platalea leucorodia*) — Threskiornithidae [Least Concern]
- **Spotted Owlet** (*Athene brama*) — Strigidae [Least Concern]
- **Indian Roller** (*Coracias benghalensis*) — Coraciidae [Least Concern]
- **House Sparrow** (*Passer domesticus*) — Passeridae [Least Concern]

---

## 10. Model Training & Evaluation Pipeline

The `training/` directory contains a standalone, reproducible training pipeline:
- **`training/dataset.py`**: Handles dataset loading, train/validation/test partitioning (70/20/10), and biological data augmentations (RandomResizedCrop, RandomHorizontalFlip, Rotation $\le 15^\circ$, ColorJitter).
- **`training/train.py`**: Executes transfer learning with AdamW optimizer, Cosine Annealing learning rate schedule, early stopping, and checkpoint saving.
- **`training/evaluate.py`**: Generates multi-class Top-1 Accuracy, Precision, Recall, F1-Score, and exports results to `training/evaluation_report.json`.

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
# Edit .env with your Supabase credentials

# Seed the database species and demo records:
python -m app.db.seeds

# Start FastAPI server:
uvicorn app.main:app --reload --port 8000
```
Backend API will be live at `http://localhost:8000` (Docs: `http://localhost:8000/docs`).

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

EcoVision features an automated pytest test suite covering API health, prediction, Grad-CAM generation, species retrieval, observation persistence, dashboard metrics, and end-to-end user workflows:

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

Compatible with:
- Google Cloud Run
- Render
- Railway
- AWS ECS / App Runner

---

## 15. Responsible AI & Ethical Birding Guidelines

1. **AI Decision Support**: The model is an identification assistant. Predictions should always be cross-referenced with plumage patterns, vocalizations, and seasonal range maps.
2. **Coordinate Blurring**: Coordinates are rounded on public map endpoints to obscure precise nest locations of threatened or sensitive species.
3. **No Wildlife Harassment**: Never use automated bird playback tools to flush or harass breeding birds. Keep a safe distance from nests and roosting sites.
4. **Recorded Observation $\ne$ Proof**: Individual sightings do not substitute for multi-year peer-reviewed ecological surveys.
5. **Data Integrity & Junk Data Filtering**: Field observations must represent real wild bird encounters. Automated non-bird and OOD filtering blocks inanimate subjects from contaminating biodiversity tracking records.

---

## 16. License & Academic Attribution

This project is licensed under the **MIT License**. Created for academic demonstration, environmental science presentations, and AI/ML portfolio evaluation.
