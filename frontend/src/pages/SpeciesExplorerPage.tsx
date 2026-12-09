import React, { useEffect, useMemo, useState } from "react";
import { api } from "../services/api";
import { SpeciesListItem, HabitatType } from "../types";
import { SpeciesCard } from "../components/SpeciesCard";
import {
  MODEL_SPECIES_CATALOG,
  REFERENCE_MONOGRAPHS,
  filterSpeciesList,
} from "../services/modelCatalog";
import { Search, Filter, Feather, Loader2 } from "lucide-react";

const HABITATS: (HabitatType | "All")[] = [
  "All",
  "Forest",
  "Wetland",
  "Grassland",
  "Agricultural",
  "Urban",
  "Coastal",
  "River/Lake",
  "Mountain",
  "Garden",
];

export const SpeciesExplorerPage: React.FC = () => {
  // The 525-class model catalogue is always rendered; the backend response below can only
  // enrich it with monograph metadata, never replace or shrink it.
  const [speciesList, setSpeciesList] = useState<SpeciesListItem[]>(() => [...MODEL_SPECIES_CATALOG]);
  const [syncing, setSyncing] = useState(true);
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedHabitat, setSelectedHabitat] = useState<HabitatType | "All">("All");

  useEffect(() => {
    let active = true;
    api
      .getSpeciesList()
      .then((list) => {
        if (active && Array.isArray(list) && list.length > 0) {
          setSpeciesList(list);
        }
      })
      .catch(console.error)
      .finally(() => {
        if (active) setSyncing(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const visibleSpecies = useMemo(
    () =>
      filterSpeciesList(
        speciesList,
        searchQuery,
        selectedHabitat === "All" ? undefined : selectedHabitat
      ),
    [speciesList, searchQuery, selectedHabitat]
  );

  // Habitat metadata only exists for the curated monographs; model-only classes carry none.
  const monographCount = useMemo(
    () =>
      speciesList.filter(
        (species) => Array.isArray(species.habitat_types) && species.habitat_types.length > 0
      ).length,
    [speciesList]
  );
  const totalCount = speciesList.length;
  const trimmedQuery = searchQuery.trim();
  // Reference monographs sit outside the classifier's label set, so they are shown
  // separately and only while no filter is narrowing the identifiable catalogue.
  const referenceSpecies =
    selectedHabitat === "All" && trimmedQuery === "" ? REFERENCE_MONOGRAPHS : [];

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-8">
      {/* Page Header */}
      <div className="max-w-2xl space-y-2">
        <span className="text-xs font-mono uppercase tracking-widest text-nature-700 font-semibold">
          Natural History Compendium
        </span>
        <h1 className="text-3xl sm:text-4xl font-serif font-bold text-slate-900">
          Avian Species Explorer
        </h1>
        <p className="text-xs sm:text-sm text-slate-600">
          Ornithological catalog of the {totalCount} bird species the classifier can identify —{" "}
          {monographCount} carry a curated monograph with taxonomic hierarchy, ecological function
          and IUCN conservation status. The remaining species are catalogued by name until their
          monograph is written.
        </p>
      </div>

      {/* Search and Filters */}
      <div className="bg-white rounded-2xl border border-nature-200/80 p-4 shadow-xs space-y-4">
        <div className="relative">
          <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search by common name, scientific name, or slug (e.g. kingfisher)..."
            className="w-full pl-10 pr-4 py-2 border border-slate-200 rounded-xl focus:ring-2 focus:ring-nature-500 focus:outline-none text-xs"
          />
        </div>

        {/* Habitat filter pills */}
        <div className="flex items-center gap-2 overflow-x-auto pb-1 text-xs">
          <span className="text-slate-400 font-mono text-[11px] shrink-0 mr-1 flex items-center gap-1">
            <Filter className="w-3 h-3" />
            <span>Biome / Habitat:</span>
          </span>
          {HABITATS.map((h) => (
            <button
              key={h}
              onClick={() => setSelectedHabitat(h)}
              className={`px-3 py-1 rounded-full font-medium whitespace-nowrap transition ${
                selectedHabitat === h
                  ? "bg-nature-800 text-white font-semibold shadow-xs"
                  : "bg-parchment-100 text-slate-600 hover:bg-parchment-200 border border-parchment-300"
              }`}
            >
              {h}
            </button>
          ))}
        </div>
      </div>

      {/* Result summary */}
      <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] font-mono text-slate-500">
        {selectedHabitat === "All" ? (
          <p className="leading-relaxed">
            Showing <span className="text-slate-800 font-semibold">{visibleSpecies.length}</span> of{" "}
            <span className="text-slate-800 font-semibold">{totalCount}</span> classifier species
            {trimmedQuery ? ` matching “${trimmedQuery}”` : ""} · {monographCount} have a curated
            monograph
          </p>
        ) : (
          <p className="leading-relaxed">
            Showing <span className="text-slate-800 font-semibold">{visibleSpecies.length}</span> of{" "}
            <span className="text-slate-800 font-semibold">{monographCount}</span> curated species with
            “{selectedHabitat}” habitat metadata (habitat data is recorded for only {monographCount} of{" "}
            {totalCount} classifier species, so model-only species are hidden while this filter is
            active — select “All” to browse every species).
          </p>
        )}
        {syncing && (
          <span className="flex items-center gap-1.5 text-slate-400 shrink-0">
            <Loader2 className="w-3 h-3 animate-spin text-nature-700" />
            <span>Syncing monograph metadata...</span>
          </span>
        )}
      </div>

      {referenceSpecies.length > 0 && (
        <div className="space-y-4 pt-6 mt-2 border-t border-slate-200">
          <div className="max-w-2xl space-y-1">
            <h2 className="font-serif font-bold text-lg text-slate-900">Reference monographs</h2>
            <p className="text-xs text-slate-500 leading-relaxed">
              {referenceSpecies.length} further monographs are catalogued in EcoVision but sit
              outside the classifier&apos;s 525 classes, so the model cannot predict them. They are
              kept here as field reference.
            </p>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
            {referenceSpecies.map((species) => (
              <SpeciesCard key={species.id} species={species} />
            ))}
          </div>
        </div>
      )}

      {/* Grid of Species */}
      {visibleSpecies.length === 0 ? (
        <div className="bg-white rounded-3xl border border-nature-200/80 p-12 text-center space-y-3">
          <Feather className="w-12 h-12 text-slate-300 mx-auto" />
          <h3 className="font-serif font-bold text-lg text-slate-800">
            No Species Matched Your Query
          </h3>
          <p className="text-xs text-slate-500">
            Try searching for a different keyword or reset the habitat filter.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
          {visibleSpecies.map((species) => (
            <SpeciesCard key={species.id} species={species} />
          ))}
        </div>
      )}
    </div>
  );
};
