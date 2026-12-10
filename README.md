<div align="center">

<img src="frontend/public/icon-192.png" alt="EcoVision Logo" width="88" height="88" />

# EcoVision AI

**See. Identify. Understand Biodiversity.**

*An AI-assisted avian biodiversity monitoring platform that transforms field photographs into structured ecological records with explainable computer vision, strict out-of-distribution gating, and geospatial analytics.*

[![Live Demo](https://img.shields.io/badge/Live_Demo-ecovisionai.vercel.app-166534?style=for-the-badge&logo=vercel&logoColor=white)](https://ecovisionai.vercel.app/)
[![GitHub](https://img.shields.io/badge/GitHub-adityasing9%2FEcoVision-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/adityasing9/EcoVision)
[![License: MIT](https://img.shields.io/badge/License-MIT-ca8a04?style=for-the-badge)](https://opensource.org/licenses/MIT)

<br />

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.111-009688?style=flat-square&logo=fastapi&logoColor=white)
![PyTorch](https://img.shields.io/badge/PyTorch-2.2+-EE4C2C?style=flat-square&logo=pytorch&logoColor=white)
![React](https://img.shields.io/badge/React-18.3-61DAFB?style=flat-square&logo=react&logoColor=black)
![TypeScript](https://img.shields.io/badge/TypeScript-5.x-3178C6?style=flat-square&logo=typescript&logoColor=white)
![Vite](https://img.shields.io/badge/Vite-5.4-646CFF?style=flat-square&logo=vite&logoColor=white)
![Supabase](https://img.shields.io/badge/Supabase-PostgreSQL_%26_Storage-3ECF8E?style=flat-square&logo=supabase&logoColor=white)
![PWA](https://img.shields.io/badge/PWA-WebAPK_Ready-15803d?style=flat-square&logo=pwa&logoColor=white)

<p>
  <a href="#overview">Overview</a> •
  <a href="#key-features">Key Features</a> •
  <a href="#architecture">Architecture</a> •
  <a href="#supported-species-catalog">Species</a> •
  <a href="#quick-start">Quick Start</a> •
  <a href="#model-training-real-data">Training</a> •
  <a href="#responsible-ai">Responsible AI</a>
</p>

</div>

---

## Overview

**EcoVision** bridges deep learning and ornithological field science. Instead of stopping at an opaque class label, every sighting flows through an end-to-end observational pipeline:

```mermaid
flowchart LR
    A["📷 Field Photo / Camera"] --> B["🛡️ Strict OOD & Catalog Gate"]
    B --> C["🧠 Dual-Engine Inference"]
    C --> D["🎯 Grad-CAM & Confidence"]
    D --> E["🌿 IUCN & Ecological Context"]
    E --> F["📓 Field Journal & Map"]
```

> **Strict Identification Philosophy:** EcoVision is built to **identify an exact catalog species or reject the image** — preventing non-avian objects, ambiguous shots, and out-of-catalog birds from polluting biodiversity records.

---

## Key Features

| Capability | Description |
| :--- | :--- |
| **Dual-Engine Vision** | **Client Edge ML** (MobileNetV2 + colorimetric & cosine embedding fusion for zero cold-start) paired with a **Cloud PyTorch Engine** (ResNet-50 with 3-view Test-Time Augmentation). |
| **Strict OOD & Catalog Gate** | Rejects non-avian subjects, out-of-catalog birds, and low-margin/ambiguous predictions (`No Bird Detected` / `Species Not in Catalog` / `No Exact Species Match`) before logging. |
| **Grad-CAM Explainability** | Interactive attention heatmaps (`layer4[-1]` on ResNet-50 + focal saliency on client) showing which anatomical regions drove the prediction. |
| **Confidence Tiers & Top-3** | Calibrated probability outputs categorized into *Likely identified* ($\ge 80\%$), *Possible identification* ($50\text{–}79\%$), and *Identification uncertain* ($< 50\%$). |
| **Digital Field Journal** | Structured observation logs with GPS coordinates, habitat tags, flock counts, weather notes, and Supabase PostgreSQL + Storage persistence. |
| **Interactive Biodiversity Map** | Leaflet + OpenStreetMap visualization with habitat-coded markers and coordinate rounding for sensitive species. |
| **Analytics & Species Explorer** | Real-time habitat distributions, top-recorded species, temporal timelines, and natural-history profiles with IUCN Red List statuses. |
| **Installable PWA / WebAPK** | Offline-capable service worker (`sw.js`), HTML5 field camera with front/rear lens switching, and zero-badge Android WebAPK installation. |

---

## Architecture

```text
┌──────────────────────────────────────────────────────────────────────┐
│                         Observer / Field User                        │
│                    (Android WebAPK · iOS · Desktop)                  │
└──────────────────────────────────┬───────────────────────────────────┘
                                   │
                                   ▼
┌──────────────────────────────────────────────────────────────────────┐
│                      EcoVision PWA (React 18 + TS)                   │
│   Tailwind CSS · Leaflet + OSM · Service Worker · HTML5 Camera       │
├──────────────────────────────────────────────────────────────────────┤
│   In-Browser Edge ML:                                                │
│   MobileNetV2 Multi-Scale · Colorimetric Profiler · Cosine Matcher   │
│   Strict OOD & Catalog Gate · Synthetic Grad-CAM                     │
└──────────────────┬───────────────────────────────┬───────────────────┘
                   │ HTTPS / REST                  │ Direct PostgREST
                   ▼                               ▼
┌──────────────────────────────────┐   ┌───────────────────────────────┐
│        FastAPI Backend           │   │        Supabase Cloud         │
│   PyTorch ResNet-50 + 3x TTA     │   │  • PostgreSQL (RLS Policies)  │
│   Grad-CAM · Strict Margin Gate  │   │  • Storage (bird-observations)│
│   Pydantic V2 · ModelFactory     │   │  • Auth (JWT Bearer)          │
└──────────────────────────────────┘   └───────────────────────────────┘
```

### Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend & PWA** | React 18, TypeScript, Vite, Tailwind CSS, React Router, Lucide Icons, Service Worker (`sw.js`) |
| **Client Edge ML** | TensorFlow.js, MobileNetV2, HTML5 Canvas Colorimetric Analyzer, Cosine Embedding Matcher |
| **Geospatial** | Leaflet, OpenStreetMap (zero paid API keys) |
| **Backend & ML** | Python 3.10+, FastAPI, Uvicorn, Pydantic V2, PyTorch, Torchvision (ResNet-50 / MobileNetV3), Grad-CAM |
| **Data & Auth** | Supabase PostgreSQL (RLS), Supabase Storage, Supabase Auth (JWT) |
| **Testing & DevOps** | Pytest, FastAPI TestClient, Docker, Docker Compose, Vercel |

---

## Supported Species Catalog

EcoVision launches pre-seeded with **20 curated avian species** spanning forest, wetland, grassland, coastal, and urban habitats:

<details>
<summary><strong>View all 20 supported species & IUCN Red List statuses</strong></summary>

| Common Name | Scientific Name | Family | IUCN Status |
| :--- | :--- | :--- | :--- |
| **Indian Vulture** | *Gyps indicus* | Accipitridae | `Critically Endangered` |
| **Great Hornbill** | *Buceros bicornis* | Bucerotidae | `Vulnerable` |
| **Sarus Crane** | *Antigone antigone* | Gruidae | `Vulnerable` |
| **Spot-billed Pelican** | *Pelecanus philippensis* | Pelecanidae | `Near Threatened` |
| **Painted Stork** | *Mycteria leucocephala* | Ciconiidae | `Near Threatened` |
| **Indian Peafowl** | *Pavo cristatus* | Phasianidae | `Least Concern` |
| **White-throated Kingfisher** | *Halcyon smyrnensis* | Alcedinidae | `Least Concern` |
| **Red Junglefowl** | *Gallus gallus* | Phasianidae | `Least Concern` |
| **Brahminy Kite** | *Haliastur indus* | Accipitridae | `Least Concern` |
| **Black-crowned Night Heron** | *Nycticorax nycticorax* | Ardeidae | `Least Concern` |
| **Purple Sunbird** | *Cinnyris asiaticus* | Nectariniidae | `Least Concern` |
| **Barn Owl** | *Tyto alba* | Tytonidae | `Least Concern` |
| **Black-rumped Flameback** | *Dinopium benghalense* | Picidae | `Least Concern` |
| **Red-vented Bulbul** | *Pycnonotus cafer* | Pycnonotidae | `Least Concern` |
| **Osprey** | *Pandion haliaetus* | Pandionidae | `Least Concern` |
| **Oriental Magpie-Robin** | *Copsychus saularis* | Muscicapidae | `Least Concern` |
| **Eurasian Spoonbill** | *Platalea leucorodia* | Threskiornithidae | `Least Concern` |
| **Spotted Owlet** | *Athene brama* | Strigidae | `Least Concern` |
| **Indian Roller** | *Coracias benghalensis* | Coraciidae | `Least Concern` |
| **House Sparrow** | *Passer domesticus* | Passeridae | `Least Concern` |

</details>

---

## Repository Structure

<details>
<summary><strong>Expand directory layout</strong></summary>

```text
EcoVision/
├── backend/
│   ├── app/
│   │   ├── api/endpoints/       # REST endpoints (predict, observations, species, map, auth, dashboard)
│   │   ├── core/                # Settings, strict thresholds, security, CORS
│   │   ├── db/                  # Supabase client & seed data
│   │   ├── ml/                  # ResNet-50 + TTA classifier, Grad-CAM, species catalog
│   │   ├── schemas/             # Pydantic V2 schemas
│   │   └── services/            # Observation & storage services
│   ├── tests/                   # Pytest suite & end-to-end acceptance tests
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── public/                  # PWA manifest, sw.js, species photos, maskable icons
│   ├── src/
│   │   ├── components/          # Navbar, ConfidenceBadge, GradCamViewer, Map, Modals
│   │   ├── pages/               # Identify, Journal, Map, Dashboard, Species, About
│   │   ├── services/            # clientInference, speciesEmbeddings, api, supabase
│   │   └── types/               # TypeScript domain interfaces
│   └── package.json
├── training/
│   ├── download_inaturalist.py  # Research-grade CC-licensed iNaturalist image fetcher
│   ├── dataset.py               # CatalogImageDataset, TransformSubset & biological augmentations
│   ├── train.py                 # Transfer learning with label smoothing & CosineAnnealingLR
│   └── evaluate.py              # Accuracy, Precision, Recall, F1 & confusion matrix export
├── docs/                        # Architecture, API reference & model evaluation docs
└── docker-compose.yml
```

</details>

---

## Quick Start

### Prerequisites
- **Python** `3.10+`
- **Node.js** `18+` & `npm`
- **Git**

### 1. Clone & Configure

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
# Linux / macOS:
source venv/bin/activate

pip install -r requirements.txt
cp ../.env.example .env   # Add your Supabase credentials & optional MODEL_WEIGHTS_PATH

python -m app.db.seeds     # Seed species & demo records
uvicorn app.main:app --reload --port 8000
```

> API Docs: `http://localhost:8000/docs`

### 3. Frontend Setup

```bash
cd ../frontend
npm install
npm run dev
```

> Web App: `http://localhost:5173`

### 4. Docker (Full Stack)

```bash
docker compose up --build
```

Compatible with **Google Cloud Run**, **Render**, **Railway**, and **AWS ECS / App Runner**.

---

## Model Training (Real Data)

EcoVision includes a complete pipeline to fetch real research-grade bird imagery and fine-tune the ResNet-50 classifier:

```bash
# 1. Download research-grade CC-licensed images from iNaturalist for all 20 species
python training/download_inaturalist.py --max-images 150

# 2. Fine-tune ResNet-50 with label smoothing & Cosine Annealing LR
python training/train.py --data-dir training/data --epochs 15

# 3. Point backend/.env to the saved checkpoint
# MODEL_WEIGHTS_PATH=backend/app/ml/weights/best_bird_model.pth
```

### Automated Tests

```bash
# Backend unit & API tests
cd backend
pytest tests

# Frontend type-check & production build
cd ../frontend
npm run build
```

---

## PWA Installation (Zero-Badge WebAPK)

- **Android (Chrome):** Open [ecovisionai.vercel.app](https://ecovisionai.vercel.app/), tap **Install App** in the navbar (or `⋮` → *Install app*) to mint a standalone WebAPK icon without a browser badge.
- **iOS (Safari):** Tap **Share** (`↑`) → **Add to Home Screen**.
- **Desktop (Chrome / Edge / Brave):** Click the **Install** icon in the address bar or **Install App** in the navbar.

---

## Responsible AI

1. **Decision Support, Not Ground Truth:** Predictions assist field naturalists and should be cross-referenced with plumage, vocalizations, and seasonal range.
2. **Data Integrity:** Strict OOD and confidence-margin gating blocks non-avian objects, ambiguous shots, and out-of-catalog birds from being logged to the journal.
3. **Coordinate Protection:** Public map endpoints round coordinates to protect nesting sites of threatened species.
4. **Ethical Birding:** Never use playback calls to flush or stress wild birds; maintain a safe distance from nests.

---

<div align="center">

Licensed under the **MIT License** · Built for biodiversity awareness, environmental education, and reproducible AI research.

</div>
