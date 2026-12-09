/**
 * On-device inference for the EcoVision bird classifier.
 *
 * Runs the real `chriamue/bird-species-classifier` EfficientNet-B2 export
 * (525 species) with ONNX Runtime Web. The graph is fetched once from the
 * Hugging Face Hub and cached in the browser's Cache Storage, so later visits
 * start instantly and the app keeps working when the API is unreachable.
 *
 * Preprocessing matches the checkpoint's `preprocessor_config.json`: nearest
 * resize to the graph's 260px input, [0,1] scaling, ImageNet normalization.
 *
 * Attention maps need many extra graph passes and are therefore server-side only;
 * this path reports none rather than inventing one.
 */
import { PredictionCandidate, PredictionResult } from "../types";
import { CONFIDENCE, MODEL_INPUT_SIZE, rgbaToModelInput, softmax, topK } from "./inferenceMath";
import { getCuratedSpeciesByIndex, getSpeciesIdentityByIndex } from "./modelCatalog";
import { MODEL_ID } from "./modelLabels";

const ORT_VERSION = "1.31.1";
// 260px dynamic-batch export: same graph and preprocessing the server uses.
const MODEL_URL = `https://huggingface.co/${MODEL_ID}/resolve/main/onnx/model.onnx`;
const MODEL_CACHE = "ecovision-model-v1";
const WASM_BASE = `https://cdn.jsdelivr.net/npm/onnxruntime-web@${ORT_VERSION}/dist/`;
const TOP_K = 5;
const NON_BIRD_ID = "non-bird";

export type InferencePhase = "download" | "initializing" | "running";

export interface InferenceProgress {
  phase: InferencePhase;
  /** 0..1 within the current phase. */
  fraction: number;
  detail: string;
}

interface CachedModel {
  bytes: ArrayBuffer;
  fromCache: boolean;
}

let sessionPromise: Promise<import("onnxruntime-web").InferenceSession> | null = null;
let ortPromise: Promise<typeof import("onnxruntime-web")> | null = null;

async function getOrt(): Promise<typeof import("onnxruntime-web")> {
  if (!ortPromise) {
    ortPromise = import("onnxruntime-web").then((ort) => {
      ort.env.wasm.wasmPaths = WASM_BASE;
      // Single-threaded WASM avoids requiring cross-origin isolation headers.
      ort.env.wasm.numThreads = 1;
      return ort;
    });
  }
  return ortPromise;
}

async function readModelBytes(onProgress?: (progress: InferenceProgress) => void): Promise<CachedModel> {
  if (typeof caches !== "undefined") {
    try {
      const cache = await caches.open(MODEL_CACHE);
      const cached = await cache.match(MODEL_URL);
      if (cached) {
        return { bytes: await cached.arrayBuffer(), fromCache: true };
      }
    } catch {
      // Cache Storage can be unavailable (private mode); fall through to the network.
    }
  }

  const response = await fetch(MODEL_URL);
  if (!response.ok || !response.body) {
    throw new Error(
      `Could not download the vision model (HTTP ${response.status}). Check your connection and retry.`
    );
  }

  const totalBytes = Number(response.headers.get("content-length")) || 0;
  const reader = response.body.getReader();
  const chunks: Uint8Array[] = [];
  let received = 0;

  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    if (value) {
      chunks.push(value);
      received += value.length;
      onProgress?.({
        phase: "download",
        fraction: totalBytes ? received / totalBytes : 0,
        detail: totalBytes
          ? `Downloading EfficientNet-B2 model — ${Math.round((received / totalBytes) * 100)}%`
          : "Downloading EfficientNet-B2 model…",
      });
    }
  }

  const blob = new Blob(chunks as BlobPart[]);
  if (typeof caches !== "undefined") {
    try {
      const cache = await caches.open(MODEL_CACHE);
      await cache.put(MODEL_URL, new Response(blob));
    } catch {
      // Persisting is a nice-to-have; inference proceeds either way.
    }
  }

  return { bytes: await blob.arrayBuffer(), fromCache: false };
}

async function getSession(
  onProgress?: (progress: InferenceProgress) => void
): Promise<import("onnxruntime-web").InferenceSession> {
  if (!sessionPromise) {
    sessionPromise = (async () => {
      const ort = await getOrt();
      const { bytes } = await readModelBytes(onProgress);
      onProgress?.({ phase: "initializing", fraction: 0.9, detail: "Preparing neural network…" });
      return ort.InferenceSession.create(bytes, {
        executionProviders: ["wasm"],
        graphOptimizationLevel: "all",
      });
    })();
  }

  try {
    return await sessionPromise;
  } catch (error) {
    sessionPromise = null;
    throw error;
  }
}

async function fileToPixels(file: File, size: number): Promise<ImageData> {
  const bitmap = await createImageBitmap(file, { imageOrientation: "from-image" });
  try {
    const canvas = document.createElement("canvas");
    canvas.width = size;
    canvas.height = size;
    const context = canvas.getContext("2d", { willReadFrequently: true });
    if (!context) {
      throw new Error("This browser cannot read image pixels for on-device inference.");
    }
    // The checkpoint was trained with nearest-neighbour resizing.
    context.imageSmoothingEnabled = false;
    context.drawImage(bitmap, 0, 0, size, size);
    return context.getImageData(0, 0, size, size);
  } finally {
    bitmap.close?.();
  }
}

function buildCandidates(probabilities: Float32Array): PredictionCandidate[] {
  return topK(probabilities, TOP_K).map(({ index, probability }) => {
    const identity = getSpeciesIdentityByIndex(index);
    return {
      ...identity,
      confidence: Number(probability.toFixed(4)),
      confidence_percentage: Number((probability * 100).toFixed(1)),
    };
  });
}

/**
 * Runs the classifier in the browser.
 *
 * @param file uploaded or captured photograph
 * @param onProgress optional progress callback used by the identify screen
 */
export async function runClientInference(
  file: File,
  includeGradcam: boolean = true,
  onProgress?: (progress: InferenceProgress) => void
): Promise<PredictionResult> {
  // Attention maps are produced server-side only.
  void includeGradcam;

  const [session, pixels] = await Promise.all([getSession(onProgress), fileToPixels(file, MODEL_INPUT_SIZE)]);

  const ort = await getOrt();
  onProgress?.({ phase: "running", fraction: 0.95, detail: "Classifying plumage features…" });

  const input = rgbaToModelInput(pixels.data, MODEL_INPUT_SIZE);
  const tensor = new ort.Tensor("float32", input, [1, 3, MODEL_INPUT_SIZE, MODEL_INPUT_SIZE]);
  const feeds: Record<string, import("onnxruntime-web").Tensor> = {
    [session.inputNames[0]]: tensor,
  };
  const output = await session.run(feeds);
  const logits = output[session.outputNames[0]].data as Float32Array;
  const probabilities = softmax(logits);

  const candidates = buildCandidates(probabilities);
  const topPrediction = candidates[0];
  const alternatives = candidates.slice(1);
  const margin = topPrediction.confidence - (alternatives[0]?.confidence ?? 0);

  const rejectedByStrict = topPrediction.confidence < CONFIDENCE.STRICT || margin < CONFIDENCE.MARGIN;

  let confidenceLevel: PredictionResult["confidence_level"] = "Identification uncertain";
  let guidanceMessage = "";
  let isUncertain = true;
  let isNonBird = false;
  let resolvedTop = topPrediction;
  let resolvedAlternatives = alternatives;

  if (!rejectedByStrict && topPrediction.confidence >= CONFIDENCE.HIGH) {
    confidenceLevel = "Likely identified";
    isUncertain = false;
    guidanceMessage = `Strong visual match for ${topPrediction.common_name} (${topPrediction.confidence_percentage}%). Cross-check range, habitat and season before treating the record as verified.`;
  } else if (!rejectedByStrict && topPrediction.confidence >= CONFIDENCE.MEDIUM) {
    confidenceLevel = "Possible identification";
    isUncertain = false;
    guidanceMessage = `Moderate confidence for ${topPrediction.common_name} (${topPrediction.confidence_percentage}%). Review the alternatives below or capture a clearer view of bill, head and plumage.`;
  } else if (topPrediction.confidence < CONFIDENCE.NON_BIRD) {
    isNonBird = true;
    guidanceMessage =
      "No bird detected with sufficient confidence. The image appears to contain everyday objects, scenery or a subject outside the 525 supported species. Please photograph a wild bird clearly in frame.";
    resolvedTop = {
      species_id: NON_BIRD_ID,
      common_name: "No Bird Detected",
      scientific_name: "Non-avian subject / out-of-distribution",
      confidence: topPrediction.confidence,
      confidence_percentage: topPrediction.confidence_percentage,
    };
    resolvedAlternatives = [];
  } else if (rejectedByStrict) {
    isNonBird = true;
    guidanceMessage = `No exact species match (best candidate ${topPrediction.common_name} at ${topPrediction.confidence_percentage}% with a ${(margin * 100).toFixed(1)}% margin). EcoVision rejects ambiguous matches instead of guessing. Capture a clearer close-up of the head, bill and plumage.`;
    resolvedTop = {
      species_id: NON_BIRD_ID,
      common_name: "No Exact Species Match",
      scientific_name: "Unidentified / ambiguous",
      confidence: topPrediction.confidence,
      confidence_percentage: topPrediction.confidence_percentage,
    };
    resolvedAlternatives = [];
  } else {
    guidanceMessage = `Low confidence (${topPrediction.confidence_percentage}%). Identification is uncertain due to distance, obstruction, lighting or plumage variation. Consult a local field guide or an experienced observer.`;
  }

  const topClassIndex = topK(probabilities, 1)[0].index;
  const speciesDetails = isNonBird ? undefined : getCuratedSpeciesByIndex(topClassIndex);

  return {
    top_prediction: resolvedTop,
    alternative_predictions: resolvedAlternatives,
    confidence_level: confidenceLevel,
    threshold_applied: CONFIDENCE.HIGH,
    is_uncertain: isUncertain,
    is_non_bird: isNonBird,
    guidance_message: guidanceMessage,
    species_details: speciesDetails,
    attention_heatmap: undefined,
    explanation_method: undefined,
    model_architecture: "efficientnet_b2",
    disclaimer:
      "Runs on your device with EfficientNet-B2 (525 species). Predictions are decision support, not verification: confirm field marks, call and habitat before recording a species.",
  };
}

/** True once the model graph has been fetched and initialised in this session. */
export function isModelWarm(): boolean {
  return sessionPromise !== null;
}
