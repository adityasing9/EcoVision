/**
 * Maps the classifier's 525 model classes onto EcoVision species records.
 *
 * Mirrors `backend/app/ml/species_map.py`: six model classes have a curated
 * monograph, every other class is identified by a slug derived from its label.
 */
import { Species, SpeciesListItem } from "../types";
import { LOCAL_SPECIES_CATALOG } from "./catalogData";
import { MODEL_LABELS } from "./modelLabels";

export const MODEL_LABEL_TO_CATALOG_ID: Record<string, string> = {
  PEACOCK: "indian-peafowl",
  "BARN OWL": "barn-owl",
  "INDIAN VULTURE": "indian-vulture",
  OSPREY: "osprey",
  "INDIAN ROLLER": "indian-roller",
  "HOUSE SPARROW": "house-sparrow",
};

export function slugifyModelLabel(label: string): string {
  return label
    .toLowerCase()
    .replace(/'/g, "")
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/-+/g, "-")
    .replace(/^-|-$/g, "");
}

/** 'BLACK-THROATED SPARROW' -> 'Black-throated Sparrow' */
export function titleCaseModelLabel(label: string): string {
  return label
    .split(/\s+/)
    .filter(Boolean)
    .map((word) => {
      const [head, ...tail] = word.split("-");
      return [head.charAt(0).toUpperCase() + head.slice(1).toLowerCase(), ...tail.map((part) => part.toLowerCase())].join("-");
    })
    .join(" ");
}

export const MODEL_SPECIES_IDS: readonly string[] = MODEL_LABELS.map(
  (label) => MODEL_LABEL_TO_CATALOG_ID[label] ?? slugifyModelLabel(label)
);

// Mirrors the backend import-time guard: duplicate ids would silently mislabel results.
if (new Set(MODEL_SPECIES_IDS).size !== MODEL_SPECIES_IDS.length) {
  throw new Error("Duplicate species ids generated from the model label set.");
}

export interface ModelSpeciesIdentity {
  species_id: string;
  common_name: string;
  scientific_name: string;
}

export function getSpeciesIdentityByIndex(index: number): ModelSpeciesIdentity {
  const label = MODEL_LABELS[index];
  if (label === undefined) {
    throw new Error(`Model class index ${index} is outside the label set.`);
  }
  const speciesId = MODEL_SPECIES_IDS[index];
  const curated = LOCAL_SPECIES_CATALOG[speciesId];
  return {
    species_id: speciesId,
    common_name: curated?.common_name ?? titleCaseModelLabel(label),
    scientific_name: curated?.scientific_name ?? "",
  };
}

/** Curated monograph for a predicted class, when one exists. */
export function getCuratedSpeciesByIndex(index: number): Species | undefined {
  return LOCAL_SPECIES_CATALOG[MODEL_SPECIES_IDS[index]];
}

/** The curated monographs that the model can actually predict. */
export const SUPPORTED_CURATED_SPECIES: Species[] = Object.values(LOCAL_SPECIES_CATALOG).filter(
  (species) => MODEL_SPECIES_IDS.includes(species.id)
);

/** Reverse lookup: model class slug -> label index (first occurrence wins). */
const MODEL_INDEX_BY_SPECIES_ID: ReadonlyMap<string, number> = new Map(
  MODEL_SPECIES_IDS.map((speciesId, index) => [speciesId, index] as const)
);

/** Ids of the model classes that carry a curated monograph (6 of the 20 monographs). */
export const CLASSIFIABLE_CURATED_IDS: ReadonlySet<string> = new Set(
  SUPPORTED_CURATED_SPECIES.map((species) => species.id)
);

export interface ModelSpeciesClass {
  species_id: string;
  common_name: string;
  scientific_name: string;
  /** Authoritative classifier label, e.g. 'WOODLAND KINGFISHER'. */
  model_label: string;
  /** Zero-based index into `MODEL_LABELS`. */
  class_index: number;
}

/**
 * Resolves any of the 525 classifier slugs (curated or model-only) to its class entry.
 * Returns `undefined` for slugs outside the model label set.
 */
export function getModelSpeciesClassById(speciesId: string): ModelSpeciesClass | undefined {
  const index = MODEL_INDEX_BY_SPECIES_ID.get(speciesId);
  if (index === undefined) return undefined;
  const identity = getSpeciesIdentityByIndex(index);
  return {
    species_id: identity.species_id,
    common_name: identity.common_name,
    scientific_name: identity.scientific_name,
    model_label: MODEL_LABELS[index],
    class_index: index,
  };
}

/** True when the model class slug has a curated monograph behind it. */
export function hasCuratedMonograph(speciesId: string): boolean {
  return CLASSIFIABLE_CURATED_IDS.has(speciesId);
}

function compareByCommonName(a: SpeciesListItem, b: SpeciesListItem): number {
  return (
    a.common_name.localeCompare(b.common_name, "en", { sensitivity: "base" }) ||
    a.id.localeCompare(b.id)
  );
}

/**
 * The explorer catalogue: exactly one row per model class (525 rows).
 *
 * Curated monographs keep their full metadata and come first; the remaining classes are
 * model-only, so only the label-derived common name is known — `scientific_name`, taxonomy,
 * habitat, conservation status and imagery stay empty rather than being fabricated.
 */
function buildModelSpeciesCatalog(): SpeciesListItem[] {
  const curatedRows: SpeciesListItem[] = [];
  const modelOnlyRows: SpeciesListItem[] = [];

  MODEL_SPECIES_IDS.forEach((speciesId, index) => {
    const curated = LOCAL_SPECIES_CATALOG[speciesId];
    if (curated) {
      curatedRows.push({
        id: curated.id,
        common_name: curated.common_name,
        scientific_name: curated.scientific_name,
        family: curated.family,
        order_name: curated.order_name,
        habitat_types: curated.habitat_types,
        conservation_status: curated.conservation_status,
        image_url: curated.image_url,
      });
      return;
    }

    const identity = getSpeciesIdentityByIndex(index);
    modelOnlyRows.push({
      id: identity.species_id,
      common_name: identity.common_name,
      // No monograph: nothing is known beyond the model label.
      scientific_name: "",
      family: "",
      order_name: "",
      habitat_types: [],
      conservation_status: "",
    });
  });

  return [...curatedRows.sort(compareByCommonName), ...modelOnlyRows.sort(compareByCommonName)];
}

/** All 525 model classes as explorer rows: curated monographs first, then alphabetical. */
export const MODEL_SPECIES_CATALOG: readonly SpeciesListItem[] = buildModelSpeciesCatalog();

/** Number of catalogue rows backed by a curated monograph (habitat data exists for these only). */
export const CURATED_CATALOG_COUNT: number = MODEL_SPECIES_CATALOG.filter(
  (species) => species.habitat_types.length > 0
).length;

/**
 * Curated monographs whose species is NOT one of the 525 classifier classes.
 * They stay browsable as field reference, but the model can never predict them.
 */
export const REFERENCE_MONOGRAPHS: readonly SpeciesListItem[] = Object.values(LOCAL_SPECIES_CATALOG)
  .filter((species) => !MODEL_SPECIES_IDS.includes(species.id))
  .map((species) => ({
    id: species.id,
    common_name: species.common_name,
    scientific_name: species.scientific_name,
    family: species.family,
    order_name: species.order_name,
    habitat_types: species.habitat_types,
    conservation_status: species.conservation_status,
    image_url: species.image_url,
  }))
  .sort(compareByCommonName);

/** Case-insensitive match on common name, scientific name and slug, per explorer search. */
export function matchesSpeciesSearch(species: SpeciesListItem, query: string): boolean {
  const needle = query.trim().toLowerCase();
  if (!needle) return true;
  return [species.common_name, species.scientific_name, species.id].some((field) =>
    typeof field === "string" ? field.toLowerCase().includes(needle) : false
  );
}

/**
 * Case-insensitive habitat match. Model-only classes carry no habitat metadata, so they are
 * never matched instead of being guessed at.
 */
export function matchesSpeciesHabitat(species: SpeciesListItem, habitat: string): boolean {
  const needle = habitat.trim().toLowerCase();
  if (!needle) return true;
  const habitats: string[] = Array.isArray(species.habitat_types) ? species.habitat_types : [];
  if (habitats.length === 0) return false;
  return habitats.some((entry) => String(entry).toLowerCase() === needle);
}

/** Applies the explorer search + habitat filters to a species list. */
export function filterSpeciesList(
  speciesList: readonly SpeciesListItem[],
  query?: string,
  habitat?: string
): SpeciesListItem[] {
  return speciesList.filter(
    (species) =>
      matchesSpeciesSearch(species, query ?? "") && matchesSpeciesHabitat(species, habitat ?? "")
  );
}
