import React, { useState } from "react";
import { Layers, Info, Sparkles } from "lucide-react";

interface Props {
  originalImage: string;
  attentionImage?: string;
  speciesName: string;
}

/**
 * Overlays an occlusion-sensitivity attention map on the photograph.
 * Falls back to the plain photograph when no map was produced
 * (on-device inference cannot generate one).
 */
export const AttentionMapViewer: React.FC<Props> = ({
  originalImage,
  attentionImage,
  speciesName,
}) => {
  const [showAttention, setShowAttention] = useState(false);
  const [opacity, setOpacity] = useState(0.85);

  if (!attentionImage) {
    return (
      <div className="relative rounded-xl overflow-hidden border border-parchment-200 bg-black/5 aspect-square flex items-center justify-center">
        <img src={originalImage} alt={speciesName} className="w-full h-full object-cover" />
      </div>
    );
  }

  return (
    <div className="space-y-3">
      <div className="relative rounded-2xl overflow-hidden border border-nature-200 bg-slate-900 shadow-md aspect-square">
        <img
          src={originalImage}
          alt={speciesName}
          className="absolute inset-0 w-full h-full object-cover"
        />

        {showAttention && (
          <img
            src={attentionImage}
            alt={`${speciesName} attention heatmap`}
            style={{ opacity }}
            className="absolute inset-0 w-full h-full object-cover transition-opacity duration-200"
          />
        )}

        <div className="absolute top-3 left-3 bg-black/60 backdrop-blur-md px-3 py-1 rounded-full text-xs font-medium text-white flex items-center gap-1.5 border border-white/20">
          <Sparkles className="w-3.5 h-3.5 text-nature-300" />
          <span>{showAttention ? "Attention Map (occlusion)" : "Specimen Photograph"}</span>
        </div>
      </div>

      <div className="bg-nature-50 border border-nature-200 rounded-xl p-3 flex flex-wrap items-center justify-between gap-3 text-sm">
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => setShowAttention(!showAttention)}
            aria-pressed={showAttention}
            className={`px-3 py-1.5 rounded-lg text-xs font-semibold flex items-center gap-1.5 transition-colors ${
              showAttention
                ? "bg-nature-700 text-white shadow-sm"
                : "bg-white text-nature-800 border border-nature-300 hover:bg-nature-100"
            }`}
          >
            <Layers className="w-3.5 h-3.5" />
            <span>{showAttention ? "Hide attention map" : "Show AI attention map"}</span>
          </button>

          {showAttention && (
            <div className="flex items-center gap-2 text-xs text-nature-800 ml-2">
              <span className="font-mono">Blend:</span>
              <input
                type="range"
                min="0.2"
                max="1.0"
                step="0.05"
                value={opacity}
                onChange={(e) => setOpacity(parseFloat(e.target.value))}
                className="w-20 accent-nature-700 cursor-pointer"
                aria-label="Attention overlay opacity"
              />
            </div>
          )}
        </div>

        <div className="flex items-center text-xs text-slate-500 gap-1 italic">
          <Info className="w-3.5 h-3.5 text-slate-400" />
          <span>Warm regions influenced the prediction most</span>
        </div>
      </div>
    </div>
  );
};
