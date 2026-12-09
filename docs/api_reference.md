# EcoVision REST API Specification

FastAPI automatically generates interactive Swagger documentation available at `/docs` and ReDoc at `/redoc`.

Base URL: `http://localhost:8000/api`

Deployed function: `https://ecovision-api-iota.vercel.app/api` (Vercel serverless; identification runs on the OpenAI provider with the local ONNX graph as fallback)

---

## 1. System Health

### `GET /api/health`
Returns system diagnostics, database connection status, the live identification provider and its model identity, device, and confidence thresholds. A service that cannot run inference reports `status: "degraded"` with HTTP `503`, which keeps it out of a load-balancer rotation.

**Response `200 OK`** (OpenAI provider):
```json
{
  "status": "healthy",
  "service": "EcoVision",
  "version": "1.0.0",
  "environment": "development",
  "database": {
    "connected": true,
    "provider": "Supabase PostgreSQL"
  },
  "ml_system": {
    "architecture": "efficientnet_b2",
    "model_id": "gpt-6-luna",
    "runtime": "openai",
    "device": "cpu",
    "model_loaded": true,
    "classes_supported": 525
  },
  "thresholds": {
    "high": 0.8,
    "medium": 0.5
  }
}
```

- `ml_system.runtime` is the live provider: `"openai"` when the hosted vision model was initialised, `"onnx"` when the local graph is serving — including the case where `MODEL_PROVIDER=openai` but `OPENAI_API_KEY` is empty, which logs a startup warning and falls back.
- `ml_system.model_id` is the OpenAI model name under the `openai` provider and the checkpoint id under `onnx`.
- `ml_system.classes_supported` reports the bundled 525-entry ONNX label map. It does **not** cap the OpenAI provider, which can name species outside those classes.

---

## 2. AI Identification & Explainability

### `POST /api/predict`
Analyzes an uploaded bird photograph with the configured identification provider: the **OpenAI vision model** (`OPENAI_MODEL`, default `gpt-6-luna`) called through the Responses API as the primary provider, or the **local ONNX EfficientNet-B2** graph (`chriamue/bird-species-classifier`, 525 species) when `MODEL_PROVIDER=onnx` or when `OPENAI_API_KEY` is absent. Both providers return the same response object.

- **Content-Type**: `multipart/form-data`
- **Query Parameters**:
  - `include_attention` (bool, default `true`): Whether to compute the occlusion attention overlay. Honoured by the `onnx` provider only — the OpenAI provider returns `attention_heatmap: null` because it exposes no spatial evidence.

**Form Data**:
- `file`: Image binary (JPEG, PNG, WebP)

#### Provider configuration
| Environment variable | Default | Effect |
| :--- | :--- | :--- |
| `MODEL_PROVIDER` | `openai` | `openai` calls the hosted vision model; `onnx` runs the local graph. |
| `OPENAI_MODEL` | `gpt-6-luna` | Model name sent with each identification request. |
| `OPENAI_API_KEY` | *empty* | Server-side credential, held in the Vercel project's environment variables. It is never shipped to the browser or returned by any endpoint. If `MODEL_PROVIDER=openai` and this is empty, startup logs a warning and the `onnx` provider serves instead. |
| `MODEL_ID` | `chriamue/bird-species-classifier` | Checkpoint behind the `onnx` provider. |
| `MODEL_ONNX_PATH` | *empty* | Optional local `model.onnx` override; by default the graph is fetched from the Hub. |

#### Provider request & response contract (OpenAI)
The request asks for a strict JSON schema (`type: "json_schema"`, `strict: true`, `additionalProperties: false`), so the provider answers with these fields and nothing else:

| Field | Type | Meaning |
| :--- | :--- | :--- |
| `is_bird` | boolean | `false` for a non-avian subject; short-circuits to "No Bird Detected". |
| `species` | string | Free-text common name. Not restricted to the 525 model labels. |
| `scientific_name` | string | Scientific name; empty when `is_bird` is `false`. |
| `confidence` | number (0-1) | The provider's own calibrated confidence. |
| `alternatives` | array of `{ "species": string, "confidence": number }` | Up to four lower-confidence candidates. |

Upload preprocessing before the call: RGB conversion, thumbnail to a **768 px longest edge** (LANCZOS), re-encode as **JPEG quality 80**, then send as a base64 `data:` URL; the 768 px JPEG keeps token cost bounded. Measured latency through the deployed function is **4-8 s per image**.

**Response `200 OK`** (ONNX provider, occlusion overlay requested):
```json
{
  "top_prediction": {
    "species_id": "indian-peafowl",
    "common_name": "Indian Peafowl",
    "scientific_name": "Pavo cristatus",
    "confidence": 0.946,
    "confidence_percentage": 94.6
  },
  "alternative_predictions": [
    {
      "species_id": "house-sparrow",
      "common_name": "House Sparrow",
      "scientific_name": "Passer domesticus",
      "confidence": 0.021,
      "confidence_percentage": 2.1
    },
    {
      "species_id": "indian-roller",
      "common_name": "Indian Roller",
      "scientific_name": "Coracias benghalensis",
      "confidence": 0.014,
      "confidence_percentage": 1.4
    },
    {
      "species_id": "osprey",
      "common_name": "Osprey",
      "scientific_name": "Pandion haliaetus",
      "confidence": 0.009,
      "confidence_percentage": 0.9
    },
    {
      "species_id": "barn-owl",
      "common_name": "Barn Owl",
      "scientific_name": "Tyto alba",
      "confidence": 0.005,
      "confidence_percentage": 0.5
    }
  ],
  "confidence_level": "Likely identified",
  "threshold_applied": 0.8,
  "is_uncertain": false,
  "is_non_bird": false,
  "guidance_message": "Strong visual match for Indian Peafowl (94.6%). Cross-check range, habitat and season before treating the record as verified.",
  "species_details": {
    "id": "indian-peafowl",
    "common_name": "Indian Peafowl",
    "scientific_name": "Pavo cristatus",
    "family": "Phasianidae",
    "order_name": "Galliformes",
    "conservation_status": "Least Concern (LC)"
  },
  "attention_heatmap": "data:image/png;base64,...",
  "explanation_method": "occlusion",
  "model_architecture": "efficientnet_b2",
  "disclaimer": "AI-assisted prediction tool. Predictions may reflect visual similarity..."
}
```

**Response Notes**:
- `top_prediction` plus up to four `alternative_predictions` form the ranked candidate list (`TOP_K_PREDICTIONS=5`), ordered by descending confidence. On the `onnx` provider the scores are softmax probabilities over 525 classes; on the `openai` provider they are the model's own confidences, clamped to `[0, 1]` and sorted before truncation.
- `model_architecture` names what actually answered: the OpenAI model name (`gpt-6-luna`) under the `openai` provider, or `efficientnet_b2` under `onnx`.
- **OpenAI provider variant**: the same object comes back with `attention_heatmap: null` and `explanation_method: null`, and `confidence` is not a softmax over the 525 classes. A spot check of an Indian Peafowl photograph returned 99% with `confidence_level: "Likely identified"`; a solid-colour frame returned `is_non_bird: true` with `top_prediction.common_name: "No Bird Detected"`.
- `explanation_method` states how `attention_heatmap` was produced, and is `"occlusion"` on the ONNX path: the server masks cells of a 6 x 6 grid, re-runs the graph, and records where the predicted class probability drops. Masking is gradient-free, so it works on the ONNX graph. `attention_heatmap` is `null` when no overlay was requested, when the provider is `openai`, or when the gate rejected the image.
- `species_details` is populated when the resolved species has a curated monograph. Under `onnx` that means the six curated classes; under `openai` any returned name that matches one of the 20 curated catalog entries (for example `white-throated-kingfisher`) resolves too. Otherwise `species_details` is `null` and `scientific_name` is an empty string, while `species_id` is a slug of the model label or of the returned name (for example `black-throated-sparrow`) and `common_name` is the title-cased label or the name as returned.
- The confidence gate is shared by both providers: a top-1 score below 0.80 reports *Possible identification* rather than *Likely identified*, a score below the 0.70 strict threshold or a lead under 0.15 over the runner-up reports "No Exact Species Match", and a score below 0.25 reports "No Bird Detected".
- When the gate rejects an ambiguous match, or the image holds no bird above threshold, or the OpenAI provider declares `is_bird: false`, `is_non_bird` is `true`, `alternative_predictions` is empty, `top_prediction.species_id` is `"non-bird"`, and `attention_heatmap` is `null`.

---

## 3. Avian Species Catalog

### `GET /api/species`
Queries species catalog with optional text search and filters.
- **Parameters**:
  - `query` (string, optional): Search by common or scientific name
  - `habitat` (string, optional): Filter by habitat (e.g. Forest, Wetland)
  - `order` (string, optional): Filter by taxonomic order (e.g. Passeriformes)
  - `limit` (int, default 50)

The catalog holds 20 curated monographs. Six of the 525 local model classes resolve to a curated entry — `PEACOCK` -> `indian-peafowl`, `BARN OWL` -> `barn-owl`, `INDIAN VULTURE` -> `indian-vulture`, `OSPREY` -> `osprey`, `INDIAN ROLLER` -> `indian-roller`, `HOUSE SPARROW` -> `house-sparrow`. The OpenAI provider can additionally name species outside those 525 classes: a returned name resolves to a catalog entry when it matches one (for example White-throated Kingfisher) and otherwise arrives with no monograph.

### `GET /api/species/{species_id}`
Returns the comprehensive natural-history monograph for a specific avian species. Identified species that have no curated monograph — the other 519 local model classes, or an out-of-set name returned by the OpenAI provider — return `404`.

---

## 4. Biodiversity Observations

### `POST /api/observations/upload-image`
Uploads an image to Supabase Storage `bird-observations` bucket.
- **Returns**: `{ "image_url": "https://..." }`

### `POST /api/observations`
Persists an observation into Supabase PostgreSQL.
- **Payload**:
```json
{
  "species_id": "indian-peafowl",
  "predicted_species": "Indian Peafowl",
  "prediction_confidence": 94.6,
  "image_url": "https://...",
  "latitude": 28.5983,
  "longitude": 77.2189,
  "location_name": "Lodhi Gardens, New Delhi",
  "habitat": "Garden",
  "bird_count": 2,
  "behavior": "Courtship Display",
  "environmental_notes": "Two adult males observed fanning full trains.",
  "weather_conditions": "Overcast, 28°C"
}
```

### `GET /api/observations`
Lists observation records with optional filtering by habitat, species, or authenticated user.

### `GET /api/observations/{obs_id}`
Retrieves a single observation by UUID.

### `PATCH /api/observations/{obs_id}`
Updates editable observation metadata (notes, bird count, habitat, behavior).

### `DELETE /api/observations/{obs_id}`
Deletes an observation record owned by the authenticated user.

---

## 5. Analytics & Geospatial Endpoints

### `GET /api/dashboard`
Returns real-time aggregated metrics:
- Total observations
- Distinct species count
- Total birds tallied
- Habitat distribution breakdown
- Most observed species rankings
- Confidence categorization counts

### `GET /api/map`
Returns geolocated observation points for Leaflet map markers.
- **Query Parameter**: `habitat` (optional filter)
