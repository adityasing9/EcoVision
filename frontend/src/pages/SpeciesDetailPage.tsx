import React, { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { api } from "../services/api";
import { Species } from "../types";
import {
  MODEL_SPECIES_CATALOG,
  getModelSpeciesClassById,
  type ModelSpeciesClass,
} from "../services/modelCatalog";
import {
  ArrowLeft,
  ArrowRight,
  Feather,
  Globe,
  Trees,
  Utensils,
  Activity,
  ShieldCheck,
  BookOpen,
  Camera,
  Info,
  Loader2,
} from "lucide-react";

/**
 * Curated metadata is optional on purpose: model-only classes (and any partial backend record)
 * reach this page without taxonomy, habitat or status fields.
 */
type SpeciesProfile = Partial<Species> & Pick<Species, "id" | "common_name">;

export const SpeciesDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const [profile, setProfile] = useState<SpeciesProfile | null>(null);
  const [modelClass, setModelClass] = useState<ModelSpeciesClass | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  // The slug whose lookup has settled: anything else is still loading, so stale entries from a
  // previous slug are never rendered.
  const [settledId, setSettledId] = useState<string | null>(null);
  // The image URL that failed to load, so a broken curated photo falls back to the placeholder.
  const [failedImageSrc, setFailedImageSrc] = useState<string | null>(null);

  useEffect(() => {
    if (!id) return;

    let active = true;
    api
      .getSpeciesById(id)
      .then((species) => {
        if (!active) return;
        setProfile(species);
        setModelClass(null);
        setErrorMsg(null);
        setSettledId(id);
      })
      .catch((err) => {
        // No curated monograph (and no backend record) — fall back to the classifier's
        // 525-class label set so model-only slugs still resolve.
        const fallback = getModelSpeciesClassById(id);
        if (!active) return;
        setProfile(null);
        setModelClass(fallback ?? null);
        setErrorMsg(
          fallback ? null : err instanceof Error ? err.message : "Could not load species profile"
        );
        setSettledId(id);
      });

    return () => {
      active = false;
    };
  }, [id]);

  const loading = Boolean(id) && settledId !== id;

  const backLink = (
    <Link
      to="/species"
      className="inline-flex items-center gap-2 text-xs font-semibold text-slate-600 hover:text-nature-900 transition"
    >
      <ArrowLeft className="w-4 h-4" />
      <span>Return to Species Explorer</span>
    </Link>
  );

  if (loading) {
    return (
      <div className="py-24 flex flex-col items-center justify-center text-slate-500 space-y-3">
        <Loader2 className="w-8 h-8 animate-spin text-nature-700" />
        <p className="text-xs font-mono">Opening natural history monograph...</p>
      </div>
    );
  }

  if (modelClass) {
    return (
      <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-8">
        {backLink}

        <div className="bg-white rounded-3xl border border-nature-200/80 overflow-hidden shadow-sm">
          <div className="grid grid-cols-1 md:grid-cols-12 items-stretch">
            {/* No photograph: model-only classes ship no field image. */}
            <div className="md:col-span-5 relative aspect-square md:aspect-auto min-h-[240px] bg-nature-50 overflow-hidden flex flex-col items-center justify-center gap-3 text-nature-300">
              <Trees className="w-16 h-16" />
              <span className="text-[10px] font-mono uppercase tracking-widest text-nature-400">
                No field photograph
              </span>
            </div>

            <div className="md:col-span-7 p-6 sm:p-8 flex flex-col justify-between space-y-6">
              <div>
                <div className="text-xs font-mono uppercase tracking-widest text-nature-700 font-semibold mb-1">
                  Classifier Class · {MODEL_SPECIES_CATALOG.length} Species Label Set
                </div>
                <h1 className="text-3xl sm:text-4xl font-serif font-bold text-slate-900 leading-tight">
                  {modelClass.common_name}
                </h1>
                {modelClass.scientific_name && (
                  <p className="text-base italic text-slate-500 font-serif mt-1">
                    {modelClass.scientific_name}
                  </p>
                )}

                <div className="mt-4 flex items-start gap-2 text-xs text-slate-600 leading-relaxed">
                  <Info className="w-4 h-4 text-slate-400 shrink-0 mt-0.5" />
                  <span>
                    No curated monograph exists for this species yet. It is one of the{" "}
                    {MODEL_SPECIES_CATALOG.length} classes the classifier can identify, but its
                    taxonomic hierarchy, ecology and conservation status have not been catalogued —
                    those fields are left blank rather than estimated.
                  </span>
                </div>

                <dl className="mt-5 grid grid-cols-1 sm:grid-cols-2 gap-3 text-[11px] font-mono">
                  <div className="p-3 bg-nature-50/60 rounded-xl border border-nature-100">
                    <dt className="text-slate-500 uppercase tracking-wider mb-0.5">Model Label</dt>
                    <dd className="text-slate-800 font-semibold">{modelClass.model_label}</dd>
                  </div>
                  <div className="p-3 bg-nature-50/60 rounded-xl border border-nature-100">
                    <dt className="text-slate-500 uppercase tracking-wider mb-0.5">
                      Classifier Index
                    </dt>
                    <dd className="text-slate-800 font-semibold">
                      {modelClass.class_index + 1} of {MODEL_SPECIES_CATALOG.length}
                    </dd>
                  </div>
                </dl>
              </div>

              <div className="flex flex-wrap items-center gap-3 pt-4 border-t border-slate-100">
                <Link
                  to="/identify"
                  className="px-4 py-2.5 rounded-xl bg-nature-800 hover:bg-nature-700 text-white font-semibold text-xs flex items-center gap-2 shadow-xs transition"
                >
                  <Camera className="w-4 h-4 text-nature-300" />
                  <span>Identify This Species</span>
                </Link>
                <Link
                  to="/species"
                  className="px-4 py-2.5 rounded-xl bg-parchment-100 hover:bg-parchment-200 text-slate-800 font-semibold text-xs flex items-center gap-2 border border-parchment-300 transition"
                >
                  <Feather className="w-4 h-4 text-nature-700" />
                  <span>Back to Species Explorer</span>
                  <ArrowRight className="w-3.5 h-3.5" />
                </Link>
              </div>
            </div>
          </div>
        </div>
      </div>
    );
  }

  if (errorMsg || !profile) {
    return (
      <div className="max-w-4xl mx-auto px-4 py-16 text-center space-y-4">
        <p className="text-rose-600 text-sm">{errorMsg || "Species not found."}</p>
        <Link
          to="/species"
          className="inline-flex items-center gap-2 text-xs font-semibold text-nature-800 underline"
        >
          <ArrowLeft className="w-4 h-4" />
          <span>Back to Species Explorer</span>
        </Link>
      </div>
    );
  }

  const getStatusColor = (status: string) => {
    if (status.includes("Vulnerable") || status.includes("Threatened")) {
      return "bg-amber-100 text-amber-900 border-amber-300";
    }
    if (status.includes("Endangered")) {
      return "bg-rose-100 text-rose-900 border-rose-300";
    }
    return "bg-nature-100 text-nature-900 border-nature-300";
  };

  const providedImage = profile.image_url;
  const imageSrc =
    providedImage && providedImage !== failedImageSrc
      ? providedImage.includes("unsplash") || providedImage.includes("example.com")
        ? `/species/${profile.id}.jpg`
        : providedImage
      : null;

  const habitatTypes: string[] = Array.isArray(profile.habitat_types) ? profile.habitat_types : [];
  const taxonomy = [profile.order_name, profile.family].filter(Boolean).join(" • ");

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-8">
      {/* Back button */}
      {backLink}

      {/* Main Specimen Hero Card */}
      <div className="bg-white rounded-3xl border border-nature-200/80 overflow-hidden shadow-sm">
        <div className="grid grid-cols-1 md:grid-cols-12 items-stretch">
          {/* Specimen Photograph */}
          <div className="md:col-span-5 relative aspect-square md:aspect-auto min-h-[240px] bg-slate-900 overflow-hidden">
            {imageSrc ? (
              <img
                src={imageSrc}
                alt={profile.common_name}
                className="w-full h-full object-cover"
                onError={() => setFailedImageSrc(imageSrc)}
              />
            ) : (
              <div className="w-full h-full min-h-[240px] flex flex-col items-center justify-center gap-3 bg-nature-50 text-nature-300">
                <Trees className="w-16 h-16" />
                <span className="text-[10px] font-mono uppercase tracking-widest text-nature-400">
                  No field photograph
                </span>
              </div>
            )}
            {profile.conservation_status && (
              <div className="absolute top-4 left-4">
                <span
                  className={`text-xs font-mono font-semibold px-3 py-1 rounded-full border shadow-sm backdrop-blur-md ${getStatusColor(
                    profile.conservation_status
                  )}`}
                >
                  IUCN: {profile.conservation_status}
                </span>
              </div>
            )}
          </div>

          {/* Core Taxonomic Identity */}
          <div className="md:col-span-7 p-6 sm:p-8 flex flex-col justify-between space-y-6">
            <div>
              {taxonomy && (
                <div className="text-xs font-mono uppercase tracking-widest text-nature-700 font-semibold mb-1">
                  {taxonomy}
                </div>
              )}
              <h1 className="text-3xl sm:text-4xl font-serif font-bold text-slate-900 leading-tight">
                {profile.common_name}
              </h1>
              {profile.scientific_name && (
                <p className="text-base italic text-slate-500 font-serif mt-1">
                  {profile.scientific_name}
                </p>
              )}

              {profile.description && (
                <p className="text-xs sm:text-sm text-slate-600 mt-4 leading-relaxed font-sans">
                  {profile.description}
                </p>
              )}
            </div>

            {/* Quick action buttons */}
            <div className="flex flex-wrap items-center gap-3 pt-4 border-t border-slate-100">
              <Link
                to="/identify"
                className="px-4 py-2.5 rounded-xl bg-nature-800 hover:bg-nature-700 text-white font-semibold text-xs flex items-center gap-2 shadow-xs transition"
              >
                <Camera className="w-4 h-4 text-nature-300" />
                <span>Identify This Species</span>
              </Link>
              <Link
                to={`/journal?species_id=${profile.id}`}
                className="px-4 py-2.5 rounded-xl bg-parchment-100 hover:bg-parchment-200 text-slate-800 font-semibold text-xs flex items-center gap-2 border border-parchment-300 transition"
              >
                <BookOpen className="w-4 h-4 text-nature-700" />
                <span>Journal Records</span>
              </Link>
            </div>
          </div>
        </div>
      </div>

      {/* Structured Ecological Profiles Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Plumage & Identification Characteristics */}
        {profile.identification_features && (
          <div className="bg-white rounded-2xl p-6 border border-nature-200/80 shadow-xs space-y-2">
            <div className="flex items-center gap-2 text-nature-800 font-serif font-bold text-sm">
              <Feather className="w-4 h-4 text-nature-600" />
              <span>Field Identification Features</span>
            </div>
            <p className="text-xs text-slate-600 leading-relaxed">
              {profile.identification_features}
            </p>
          </div>
        )}

        {/* Ecological Role & Services */}
        {profile.ecological_role && (
          <div className="bg-white rounded-2xl p-6 border border-nature-200/80 shadow-xs space-y-2">
            <div className="flex items-center gap-2 text-nature-800 font-serif font-bold text-sm">
              <Trees className="w-4 h-4 text-nature-600" />
              <span>Ecological Role & Food Web</span>
            </div>
            <p className="text-xs text-slate-600 leading-relaxed">{profile.ecological_role}</p>
          </div>
        )}

        {/* Dietary Strategy */}
        {profile.diet && (
          <div className="bg-white rounded-2xl p-6 border border-nature-200/80 shadow-xs space-y-2">
            <div className="flex items-center gap-2 text-nature-800 font-serif font-bold text-sm">
              <Utensils className="w-4 h-4 text-nature-600" />
              <span>Diet & Foraging Strategy</span>
            </div>
            <p className="text-xs text-slate-600 leading-relaxed">{profile.diet}</p>
          </div>
        )}

        {/* Behavior & Courtship */}
        {profile.behavior_notes && (
          <div className="bg-white rounded-2xl p-6 border border-nature-200/80 shadow-xs space-y-2">
            <div className="flex items-center gap-2 text-nature-800 font-serif font-bold text-sm">
              <Activity className="w-4 h-4 text-nature-600" />
              <span>Behavioral Dynamics</span>
            </div>
            <p className="text-xs text-slate-600 leading-relaxed">{profile.behavior_notes}</p>
          </div>
        )}

        {/* Conservation Status */}
        {profile.conservation_status && (
          <div className="bg-white rounded-2xl p-6 border border-nature-200/80 shadow-xs space-y-2">
            <div className="flex items-center gap-2 text-nature-800 font-serif font-bold text-sm">
              <ShieldCheck className="w-4 h-4 text-nature-600" />
              <span>Conservation Status</span>
            </div>
            <p className="text-xs text-slate-600 leading-relaxed">{profile.conservation_status}</p>
          </div>
        )}
      </div>

      {/* Habitat & Geographic Range Banner */}
      {(profile.geographic_distribution || habitatTypes.length > 0) && (
        <div className="bg-parchment-100 border border-parchment-300 rounded-2xl p-6 space-y-4">
          <div className="flex items-center gap-2 text-nature-900 font-serif font-bold text-sm">
            <Globe className="w-4 h-4 text-nature-700" />
            <span>Biogeographical Range & Habitat Typology</span>
          </div>
          {profile.geographic_distribution && (
            <p className="text-xs text-slate-700 leading-relaxed">
              {profile.geographic_distribution}
            </p>
          )}
          {habitatTypes.length > 0 && (
            <div className="flex flex-wrap gap-2 pt-1">
              <span className="text-xs text-slate-500 font-mono self-center mr-1">Habitats:</span>
              {habitatTypes.map((h) => (
                <span
                  key={h}
                  className="text-xs bg-white text-slate-800 px-3 py-1 rounded-lg border border-slate-200 font-medium"
                >
                  {h}
                </span>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
};
