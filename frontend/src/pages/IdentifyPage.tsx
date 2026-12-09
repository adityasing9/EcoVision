import React, { useMemo, useRef, useState } from "react";
import { api } from "../services/api";
import { PredictionResult } from "../types";
import { InferenceProgress } from "../services/clientInference";
import { SUPPORTED_CURATED_SPECIES } from "../services/modelCatalog";
import { MODEL_ID } from "../services/modelLabels";
import { ConfidenceBadge } from "../components/ConfidenceBadge";
import { AttentionMapViewer } from "../components/AttentionMapViewer";
import { CameraModal } from "../components/CameraModal";
import { ObservationModal } from "../components/ObservationModal";
import {
  UploadCloud,
  Camera,
  X,
  Sparkles,
  Loader2,
  BookOpen,
  Info,
  CheckCircle,
  HelpCircle,
  ArrowRight,
  ShieldAlert,
  Cpu,
  RefreshCw,
} from "lucide-react";

const SAMPLE_SPECIMENS = SUPPORTED_CURATED_SPECIES.filter((species) => species.image_url).slice(0, 6);

const FALLBACK_MODEL_SUMMARY = "EfficientNet-B2 · 525 species";

interface ModelProvenance {
  title: string;
  detail: string;
}

/**
 * Describes whichever engine answered. `model_architecture` carries the provider
 * identifier: "gpt-*" when OpenAI's vision model answered server-side, otherwise
 * the local EfficientNet-B2 model that runs in the browser as an offline fallback.
 */
function describeProvider(modelArchitecture?: string): ModelProvenance {
  if (modelArchitecture?.toLowerCase().startsWith("gpt")) {
    return {
      title: `OpenAI ${modelArchitecture} · server-side vision model`,
      detail: "Answered by our API, so results are not limited to a fixed 525-class label set.",
    };
  }
  if (modelArchitecture) {
    return {
      title: FALLBACK_MODEL_SUMMARY,
      detail: `${MODEL_ID} · 96.8% top-1 on the validation split. Offline fallback in your browser — the API was unreachable.`,
    };
  }
  return {
    title: "OpenAI vision · server-side",
    detail: "Our API identifies photos server-side; EfficientNet-B2 runs in your browser only as an offline fallback.",
  };
}

export const IdentifyPage: React.FC = () => {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [isCameraOpen, setIsCameraOpen] = useState(false);
  const [isLogModalOpen, setIsLogModalOpen] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [progress, setProgress] = useState<InferenceProgress | null>(null);
  const [prediction, setPrediction] = useState<PredictionResult | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [saveSuccessMsg, setSaveSuccessMsg] = useState<string | null>(null);

  const fileInputRef = useRef<HTMLInputElement>(null);

  const rankedCandidates = useMemo(() => {
    if (!prediction) return [];
    return [prediction.top_prediction, ...prediction.alternative_predictions];
  }, [prediction]);

  const provenance = useMemo(
    () => describeProvider(prediction?.model_architecture),
    [prediction]
  );

  const handleFileChange = (file: File) => {
    setSelectedFile(file);
    setPreviewUrl(URL.createObjectURL(file));
    setPrediction(null);
    setErrorMsg(null);
    setSaveSuccessMsg(null);
    setProgress(null);
  };

  const handleSelectSample = async (imageUrl: string, name: string) => {
    try {
      setErrorMsg(null);
      setPrediction(null);
      setProgress(null);
      const response = await fetch(imageUrl);
      if (!response.ok) throw new Error("Sample unavailable");
      const blob = await response.blob();
      handleFileChange(
        new File([blob], `${name.toLowerCase().replace(/\s+/g, "-")}.jpg`, { type: "image/jpeg" })
      );
    } catch {
      setErrorMsg("Could not load that sample image. Please upload your own photograph.");
    }
  };

  const handleAnalyze = async () => {
    if (!selectedFile) return;

    setIsLoading(true);
    setErrorMsg(null);
    setPrediction(null);
    setSaveSuccessMsg(null);
    setProgress({ phase: "initializing", fraction: 0, detail: "Preparing analysis…" });

    try {
      const result = await api.predictBird(selectedFile, true, setProgress);
      setPrediction(result);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Identification failed.";
      setErrorMsg(message);
    } finally {
      setIsLoading(false);
      setProgress(null);
    }
  };

  const handleClear = () => {
    setSelectedFile(null);
    setPreviewUrl(null);
    setPrediction(null);
    setErrorMsg(null);
    setSaveSuccessMsg(null);
    setProgress(null);
    if (fileInputRef.current) fileInputRef.current.value = "";
  };

  const hasHeatmap = Boolean(prediction?.attention_heatmap);

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-10">
      {/* Title Header */}
      <div className="max-w-2xl space-y-2">
        <span className="text-xs font-mono uppercase tracking-widest text-nature-700 font-semibold">
          AI-Assisted Field Tool
        </span>
        <h1 className="text-3xl sm:text-4xl font-serif font-bold text-slate-900">
          Avian Species Identification
        </h1>
        <p className="text-xs sm:text-sm text-slate-600 font-sans leading-relaxed">
          Photograph a bird to identify it. EcoVision reports the five most likely matches with
          calibrated confidence, and flags anything too ambiguous to name rather than guessing.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
        {/* Left Column: Image Input & Controls */}
        <div className="lg:col-span-5 space-y-6">
          <div className="bg-white rounded-3xl border border-nature-200/80 p-6 shadow-sm space-y-5">
            <h3 className="font-serif font-bold text-base text-slate-900 flex items-center justify-between">
              <span>Specimen Photograph</span>
              {previewUrl && (
                <button
                  onClick={handleClear}
                  className="text-xs text-rose-600 hover:underline flex items-center gap-1 font-sans"
                >
                  <X className="w-3.5 h-3.5" />
                  <span>Remove Photo</span>
                </button>
              )}
            </h3>

            {previewUrl ? (
              <div className="relative rounded-2xl overflow-hidden aspect-square border border-slate-200 bg-black/5 shadow-inner">
                <img src={previewUrl} alt="Specimen preview" className="w-full h-full object-cover" />
              </div>
            ) : (
              <div
                onDragOver={(e) => e.preventDefault()}
                onDrop={(e) => {
                  e.preventDefault();
                  const dropped = e.dataTransfer.files?.[0];
                  if (dropped) handleFileChange(dropped);
                }}
                onClick={() => fileInputRef.current?.click()}
                className="border-2 border-dashed border-nature-300 hover:border-nature-500 rounded-2xl aspect-square flex flex-col items-center justify-center p-6 text-center cursor-pointer bg-nature-50/50 hover:bg-nature-50 transition group"
              >
                <input
                  type="file"
                  ref={fileInputRef}
                  accept="image/jpeg,image/png,image/webp"
                  onChange={(e) => {
                    const picked = e.target.files?.[0];
                    if (picked) handleFileChange(picked);
                  }}
                  className="hidden"
                />
                <div className="w-14 h-14 rounded-2xl bg-white text-nature-700 flex items-center justify-center shadow-xs border border-nature-200 group-hover:scale-105 transition mb-3">
                  <UploadCloud className="w-7 h-7" />
                </div>
                <p className="text-sm font-semibold text-slate-800">Drop bird photograph here</p>
                <p className="text-xs text-slate-500 mt-1 max-w-[210px]">
                  JPEG, PNG or WebP up to 10MB. Clear head and body work best.
                </p>
                <span className="mt-4 px-3 py-1.5 rounded-lg bg-nature-100 text-nature-800 text-xs font-semibold">
                  Browse Files
                </span>
              </div>
            )}

            <div className="grid grid-cols-2 gap-3">
              <button
                type="button"
                onClick={() => setIsCameraOpen(true)}
                className="py-3 px-4 rounded-xl border border-nature-300 text-nature-800 hover:bg-nature-50 text-xs font-semibold flex items-center justify-center gap-2 transition"
              >
                <Camera className="w-4 h-4 text-nature-700" />
                <span>Field Camera</span>
              </button>

              <button
                type="button"
                onClick={handleAnalyze}
                disabled={!selectedFile || isLoading}
                className="py-3 px-4 rounded-xl bg-nature-800 hover:bg-nature-700 text-white text-xs font-semibold flex items-center justify-center gap-2 shadow-md transition disabled:opacity-40 disabled:cursor-not-allowed"
              >
                {isLoading ? (
                  <>
                    <Loader2 className="w-4 h-4 animate-spin text-nature-300" />
                    <span>Analyzing…</span>
                  </>
                ) : (
                  <>
                    <Sparkles className="w-4 h-4 text-nature-300" />
                    <span>Identify Species</span>
                  </>
                )}
              </button>
            </div>

            {errorMsg && (
              <button
                type="button"
                onClick={handleAnalyze}
                disabled={!selectedFile || isLoading}
                className="w-full py-2.5 rounded-xl border border-rose-200 bg-rose-50 text-rose-800 text-xs font-semibold flex items-center justify-center gap-2 hover:bg-rose-100 transition disabled:opacity-50"
              >
                <RefreshCw className="w-3.5 h-3.5" />
                <span>Retry identification</span>
              </button>
            )}
          </div>

          {/* Model provenance */}
          <div className="bg-white/70 border border-nature-200 rounded-2xl p-4 flex items-start gap-3">
            <div className="w-9 h-9 rounded-xl bg-nature-100 text-nature-700 flex items-center justify-center shrink-0">
              <Cpu className="w-4.5 h-4.5" />
            </div>
            <div className="space-y-1 text-xs">
              <p className="font-semibold text-slate-800">{provenance.title}</p>
              <p className="text-slate-500 leading-relaxed">{provenance.detail}</p>
            </div>
          </div>

          {/* Quick Sample Specimen Selector */}
          {SAMPLE_SPECIMENS.length > 0 && (
            <div className="bg-parchment-100/80 border border-parchment-300 rounded-2xl p-4 space-y-3">
              <span className="text-[11px] font-mono uppercase tracking-wider text-slate-500 font-semibold block">
                Try a verified specimen
              </span>
              <div className="grid grid-cols-3 gap-2">
                {SAMPLE_SPECIMENS.map((specimen) => (
                  <button
                    key={specimen.id}
                    onClick={() => handleSelectSample(specimen.image_url as string, specimen.common_name)}
                    className="group relative rounded-xl overflow-hidden aspect-square border border-nature-200/80 hover:border-nature-600 transition focus:outline-none"
                    title={specimen.common_name}
                  >
                    <img
                      src={specimen.image_url}
                      alt={specimen.common_name}
                      className="w-full h-full object-cover group-hover:scale-110 transition duration-300"
                      loading="lazy"
                    />
                    <div className="absolute inset-x-0 bottom-0 bg-gradient-to-t from-black/70 to-transparent px-1.5 py-1">
                      <span className="text-[10px] text-white font-medium leading-tight block truncate">
                        {specimen.common_name}
                      </span>
                    </div>
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Right Column: Prediction Results or Prompt */}
        <div className="lg:col-span-7" aria-live="polite">
          {errorMsg && (
            <div className="p-4 rounded-2xl bg-rose-50 border border-rose-200 text-rose-800 text-xs flex items-start gap-3 mb-6">
              <ShieldAlert className="w-5 h-5 text-rose-600 shrink-0 mt-0.5" />
              <div>
                <strong className="block font-semibold">Identification failed</strong>
                <span>{errorMsg}</span>
              </div>
            </div>
          )}

          {saveSuccessMsg && (
            <div className="p-4 rounded-2xl bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs flex items-center gap-3 mb-6">
              <CheckCircle className="w-5 h-5 text-emerald-600 shrink-0" />
              <span>{saveSuccessMsg}</span>
            </div>
          )}

          {isLoading ? (
            <div className="bg-white rounded-3xl border border-nature-200/80 p-10 shadow-sm flex flex-col items-center justify-center text-center space-y-6 min-h-[440px]">
              <div className="relative">
                <div className="w-16 h-16 rounded-full border-4 border-nature-100 border-t-nature-700 animate-spin" />
                <Sparkles className="w-6 h-6 text-nature-700 absolute inset-0 m-auto" />
              </div>
              <div className="space-y-2 max-w-md">
                <span className="text-xs font-mono uppercase tracking-wider text-nature-700 font-semibold">
                  {progress?.phase === "download"
                    ? "Fetching offline fallback model (one time)"
                    : progress?.phase === "running"
                      ? "Running EfficientNet-B2 offline fallback"
                      : "Preparing analysis"}
                </span>
                <h3 className="font-serif font-bold text-lg text-slate-900">
                  {progress?.detail ?? "Starting…"}
                </h3>
                <div className="w-full h-1.5 bg-nature-100 rounded-full overflow-hidden">
                  <div
                    className="h-full bg-nature-700 rounded-full transition-all duration-300"
                    style={{
                      width: `${Math.round(
                        Math.min(1, Math.max(0.04, progress?.fraction ?? 0.04)) * 100
                      )}%`,
                    }}
                  />
                </div>
                <p className="text-xs text-slate-500 font-sans">
                  Identification is served by our API. The offline fallback model is cached after
                  its first run.
                </p>
              </div>
            </div>
          ) : prediction ? (
            <div className="bg-white rounded-3xl border border-nature-200/80 p-6 sm:p-8 shadow-sm space-y-8">
              {/* Top Prediction Header */}
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-6 border-b border-slate-100">
                <div>
                  <div className="flex items-center gap-2 mb-1.5">
                    <ConfidenceBadge
                      level={prediction.confidence_level}
                      percentage={prediction.top_prediction.confidence_percentage}
                      size="md"
                      isNonBird={prediction.is_non_bird}
                    />
                    <span className="text-xs font-mono text-slate-400">
                      {prediction.model_architecture.toUpperCase()}
                    </span>
                  </div>
                  <h2 className="text-2xl sm:text-3xl font-serif font-bold text-slate-900">
                    {prediction.top_prediction.common_name}
                  </h2>
                  {prediction.top_prediction.scientific_name && (
                    <p className="text-sm italic text-slate-500 mt-0.5">
                      {prediction.top_prediction.scientific_name}
                    </p>
                  )}
                </div>

                {prediction.is_non_bird ? (
                  <button
                    type="button"
                    disabled
                    className="px-5 py-3 rounded-2xl bg-slate-100 text-slate-400 border border-slate-200 font-semibold text-xs flex items-center justify-center gap-2 cursor-not-allowed shrink-0"
                    title="Unidentified subjects cannot be saved to the field journal"
                  >
                    <ShieldAlert className="w-4 h-4 text-rose-500" />
                    <span>Logging Disabled</span>
                  </button>
                ) : (
                  <button
                    type="button"
                    onClick={() => setIsLogModalOpen(true)}
                    className="px-5 py-3 rounded-2xl bg-nature-800 hover:bg-nature-700 text-white font-semibold text-xs flex items-center justify-center gap-2 shadow-md transition shrink-0"
                  >
                    <BookOpen className="w-4 h-4 text-nature-300" />
                    <span>Log to Field Journal</span>
                  </button>
                )}
              </div>

              {/* Guidance Message */}
              <div
                className={`p-4 rounded-2xl border text-xs flex items-start gap-3 ${
                  prediction.is_non_bird
                    ? "bg-rose-50 border-rose-200 text-rose-900"
                    : "bg-parchment-100 border-parchment-300 text-slate-700"
                }`}
              >
                {prediction.is_non_bird ? (
                  <ShieldAlert className="w-5 h-5 text-rose-600 shrink-0 mt-0.5" />
                ) : (
                  <Info className="w-4 h-4 text-nature-700 shrink-0 mt-0.5" />
                )}
                <div className="space-y-1">
                  {prediction.is_non_bird && (
                    <strong className="block font-semibold">
                      {prediction.top_prediction.species_id === "non-bird"
                        ? "Not logged as a species"
                        : "Ambiguous match"}
                    </strong>
                  )}
                  <span className="leading-relaxed block">{prediction.guidance_message}</span>
                </div>
              </div>

              {!prediction.is_non_bird && (
                <>
                  {/* Attention overlay from the local analysis path, or plain photograph */}
                  {previewUrl && (
                    <div className="space-y-2">
                      <div className="flex items-center justify-between">
                        <h4 className="text-xs font-mono uppercase tracking-wider text-slate-400 font-semibold">
                          {hasHeatmap ? "Explainability & AI Visual Focus" : "Specimen Photograph"}
                        </h4>
                        {!hasHeatmap && (
                          <span className="text-[11px] text-slate-400 font-mono">
                            attention map needs the analysis server
                          </span>
                        )}
                      </div>
                      <AttentionMapViewer
                        originalImage={previewUrl}
                        attentionImage={prediction.attention_heatmap}
                        speciesName={prediction.top_prediction.common_name}
                      />
                    </div>
                  )}

                  {/* Top-5 Candidates */}
                  <div className="space-y-3 pt-2">
                    <h4 className="text-xs font-mono uppercase tracking-wider text-slate-400 font-semibold">
                      Candidate distribution (top {rankedCandidates.length})
                    </h4>
                    <div className="space-y-2">
                      {rankedCandidates.map((candidate, index) => {
                        const isTop = index === 0;
                        return (
                          <div
                            key={`${candidate.species_id}-${index}`}
                            className={`rounded-xl p-3 border ${
                              isTop
                                ? "bg-nature-50 border-nature-200"
                                : "bg-slate-50 border-slate-200"
                            }`}
                          >
                            <div className="flex justify-between items-center gap-3 text-xs mb-1.5">
                              <span
                                className={
                                  isTop ? "font-semibold text-nature-950" : "text-slate-700"
                                }
                              >
                                {index + 1}. {candidate.common_name}
                                {candidate.scientific_name && (
                                  <span className="italic text-slate-500 font-normal">
                                    {" "}
                                    ({candidate.scientific_name})
                                  </span>
                                )}
                              </span>
                              <span
                                className={`font-mono shrink-0 ${
                                  isTop ? "font-bold text-nature-900" : "text-slate-600"
                                }`}
                              >
                                {candidate.confidence_percentage}%
                              </span>
                            </div>
                            <div className="w-full bg-slate-200/70 rounded-full h-1.5 overflow-hidden">
                              <div
                                className={`h-full rounded-full transition-all duration-500 ${
                                  isTop ? "bg-nature-700" : "bg-slate-400"
                                }`}
                                style={{ width: `${Math.max(1, candidate.confidence_percentage)}%` }}
                              />
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                </>
              )}

              {/* Curated monograph */}
              {prediction.species_details ? (
                <div className="pt-4 border-t border-slate-100 space-y-4">
                  <h4 className="text-xs font-mono uppercase tracking-wider text-slate-400 font-semibold">
                    Natural History & Ecological Role
                  </h4>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
                    <div className="p-3 bg-nature-50/60 rounded-xl border border-nature-100">
                      <span className="text-slate-500 block mb-0.5 font-medium">Habitat Types</span>
                      <span className="font-semibold text-slate-800">
                        {prediction.species_details.habitat_types.join(", ")}
                      </span>
                    </div>
                    <div className="p-3 bg-nature-50/60 rounded-xl border border-nature-100">
                      <span className="text-slate-500 block mb-0.5 font-medium">
                        Conservation Status
                      </span>
                      <span className="font-semibold text-nature-900">
                        {prediction.species_details.conservation_status}
                      </span>
                    </div>
                    <div className="p-3 bg-nature-50/60 rounded-xl border border-nature-100">
                      <span className="text-slate-500 block mb-0.5 font-medium">Dietary Niche</span>
                      <span className="text-slate-800">{prediction.species_details.diet}</span>
                    </div>
                    <div className="p-3 bg-nature-50/60 rounded-xl border border-nature-100">
                      <span className="text-slate-500 block mb-0.5 font-medium">
                        Taxonomy (Family / Order)
                      </span>
                      <span className="text-slate-800 font-mono">
                        {prediction.species_details.family} • {prediction.species_details.order_name}
                      </span>
                    </div>
                  </div>
                  <p className="text-xs text-slate-600 leading-relaxed italic">
                    “{prediction.species_details.description}”
                  </p>
                </div>
              ) : (
                !prediction.is_non_bird && (
                  <div className="pt-4 border-t border-slate-100 text-xs text-slate-500 flex items-start gap-2">
                    <Info className="w-4 h-4 text-slate-400 shrink-0 mt-0.5" />
                    <span className="leading-relaxed">
                      This species is not yet in the curated monograph library, so ecological detail
                      is unavailable for it.
                    </span>
                  </div>
                )
              )}

              <div className="pt-4 border-t border-slate-100 text-[11px] text-slate-400 leading-relaxed font-sans">
                <strong>Responsible AI Notice:</strong> {prediction.disclaimer}
              </div>
            </div>
          ) : (
            <div className="bg-white rounded-3xl border border-nature-200/80 p-10 shadow-sm flex flex-col items-center justify-center text-center space-y-4 min-h-[440px]">
              <div className="w-16 h-16 rounded-2xl bg-nature-50 border border-nature-200 flex items-center justify-center text-nature-600 shadow-xs">
                <HelpCircle className="w-8 h-8" />
              </div>
              <div className="space-y-1 max-w-sm">
                <h3 className="font-serif font-bold text-lg text-slate-800">
                  Ready for identification
                </h3>
                <p className="text-xs text-slate-500 leading-relaxed font-sans">
                  Upload a photograph or pick a sample specimen for identification. Results show the
                  top candidates with confidence, not a single guess.
                </p>
              </div>
            </div>
          )}
        </div>
      </div>

      <CameraModal
        isOpen={isCameraOpen}
        onClose={() => setIsCameraOpen(false)}
        onCapture={(file) => handleFileChange(file)}
      />

      {prediction && (
        <ObservationModal
          isOpen={isLogModalOpen}
          onClose={() => setIsLogModalOpen(false)}
          prediction={prediction}
          imageFile={selectedFile}
          uploadedImageUrl={previewUrl || undefined}
          onSaved={() => {
            setSaveSuccessMsg(
              `Observation of ${prediction.top_prediction.common_name} recorded to your field journal.`
            );
          }}
        />
      )}
    </div>
  );
};
