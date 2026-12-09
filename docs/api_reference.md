# EcoVision REST API Specification

FastAPI automatically generates interactive Swagger documentation available at `/docs` and ReDoc at `/redoc`.

Base URL: `http://localhost:8000/api`

---

## 1. System Health

### `GET /api/health`
Returns system diagnostics, database connection status, active model architecture and inference runtime, device, and confidence thresholds.

**Response `200 OK`**:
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
    "runtime": "onnxruntime",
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

---

## 2. AI Identification & Explainability

### `POST /api/predict`
Analyzes an uploaded bird photograph with the ONNX export of the fine-tuned EfficientNet-B2 checkpoint (`chriamue/bird-species-classifier`, 525 species).

- **Content-Type**: `multipart/form-data`
- **Query Parameters**:
  - `include_attention` (bool, default `true`): Whether to compute the occlusion attention overlay.

**Form Data**:
- `file`: Image binary (JPEG, PNG, WebP)

**Response `200 OK`**:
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
- `top_prediction` plus four `alternative_predictions` form the ranked top-5 (`TOP_K_PREDICTIONS=5`), ordered by descending confidence.
- `explanation_method` states how `attention_heatmap` was produced, and is `"occlusion"`: the server masks cells of a 6 x 6 grid, re-runs the graph, and records where the predicted class probability drops. Masking is gradient-free, so it works on the ONNX graph. `attention_heatmap` is `null` when no overlay was requested or produced.
- `species_details` is populated only for the six classes that share a curated monograph. For the other 519 classes it is `null` and `scientific_name` is an empty string, while `species_id` is a slug of the model label (for example `black-throated-sparrow`) and `common_name` is the title-cased model label.
- When the strict gate rejects an ambiguous match or the image holds no bird above threshold, `is_non_bird` is `true`, `alternative_predictions` is empty, `top_prediction.species_id` is `"non-bird"`, and `attention_heatmap` is `null`.

---

## 3. Avian Species Catalog

### `GET /api/species`
Queries species catalog with optional text search and filters.
- **Parameters**:
  - `query` (string, optional): Search by common or scientific name
  - `habitat` (string, optional): Filter by habitat (e.g. Forest, Wetland)
  - `order` (string, optional): Filter by taxonomic order (e.g. Passeriformes)
  - `limit` (int, default 50)

The catalog holds 20 curated monographs, a subset of the 525 classes the classifier can identify. Only six model classes resolve to a curated entry — `PEACOCK` -> `indian-peafowl`, `BARN OWL` -> `barn-owl`, `INDIAN VULTURE` -> `indian-vulture`, `OSPREY` -> `osprey`, `INDIAN ROLLER` -> `indian-roller`, `HOUSE SPARROW` -> `house-sparrow`.

### `GET /api/species/{species_id}`
Returns the comprehensive natural-history monograph for a specific avian species. Model classes that have no curated monograph return `404`.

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
