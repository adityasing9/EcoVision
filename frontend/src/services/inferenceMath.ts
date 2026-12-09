/**
 * Pure tensor helpers for on-device inference.
 *
 * Kept free of DOM and ONNX imports so the exact preprocessing contract can be
 * unit-checked in Node. These constants MUST mirror the model's
 * `preprocessor_config.json` and the backend (`backend/app/ml/classifier.py`):
 * nearest-neighbour resize to 260px (the graph's input, matching training), scale to
 * [0, 1], then normalize with the ImageNet mean/std the checkpoint was trained on.
 */

export const MODEL_INPUT_SIZE = 260;
export const IMAGE_MEAN: readonly number[] = [0.485, 0.456, 0.406];
export const IMAGE_STD: readonly number[] = [0.47853944, 0.4732864, 0.47434163];

/** Converts raw RGBA pixels (e.g. from ImageData) into a normalized NCHW tensor. */
export function rgbaToModelInput(
  rgba: Uint8ClampedArray | Uint8Array,
  size: number = MODEL_INPUT_SIZE
): Float32Array {
  const area = size * size;
  const expected = area * 4;
  if (rgba.length < expected) {
    throw new Error(`Expected ${expected} RGBA values for a ${size}x${size} image, got ${rgba.length}.`);
  }

  const tensor = new Float32Array(3 * area);
  for (let pixel = 0; pixel < area; pixel += 1) {
    const offset = pixel * 4;
    for (let channel = 0; channel < 3; channel += 1) {
      const scaled = rgba[offset + channel] / 255;
      tensor[channel * area + pixel] = (scaled - IMAGE_MEAN[channel]) / IMAGE_STD[channel];
    }
  }
  return tensor;
}

/** Numerically stable softmax over raw logits. */
export function softmax(logits: Float32Array | number[]): Float32Array {
  const max = Math.max(...logits);
  const exps = new Float32Array(logits.length);
  let sum = 0;
  for (let i = 0; i < logits.length; i += 1) {
    const value = Math.exp(logits[i] - max);
    exps[i] = value;
    sum += value;
  }
  for (let i = 0; i < exps.length; i += 1) {
    exps[i] /= sum;
  }
  return exps;
}

export interface RankedProbability {
  index: number;
  probability: number;
}

/** Returns the `k` highest-probability class indices, descending. */
export function topK(probabilities: Float32Array | number[], k: number): RankedProbability[] {
  const ranked: RankedProbability[] = Array.from(probabilities, (probability, index) => ({
    index,
    probability,
  }));
  ranked.sort((a, b) => b.probability - a.probability);
  return ranked.slice(0, Math.max(1, k));
}

/**
 * Confidence gating shared with the backend so identical logits produce
 * identical verdicts on both inference paths.
 */
export const CONFIDENCE = {
  HIGH: 0.8,
  MEDIUM: 0.5,
  STRICT: 0.7,
  MARGIN: 0.15,
  NON_BIRD: 0.25,
} as const;
