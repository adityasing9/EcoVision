"""
EcoVision Real Avian Dataset Downloader (iNaturalist Research-Grade).
Fetches CC-licensed, research-grade photographs for every species in SPECIES_CATALOG
and saves them into `training/data/<species_id>/` for transfer learning.
"""

import argparse
import hashlib
import json
import logging
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

root_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root_dir / "backend"))

from app.ml.species_map import SPECIES_CATALOG

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("ecovision.download")

INAT_OBSERVATIONS_URL = "https://api.inaturalist.org/v1/observations"
USER_AGENT = "EcoVision-Biodiversity-Trainer/1.0"


def _fetch_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _download_image(url: str, dest: Path) -> bool:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = resp.read()
    if len(data) < 4096:
        return False
    dest.write_bytes(data)
    return True


def download_species_images(
    species_id: str,
    scientific_name: str,
    output_dir: Path,
    max_images: int = 150,
    delay_sec: float = 0.25,
) -> int:
    species_dir = output_dir / species_id
    species_dir.mkdir(parents=True, exist_ok=True)
    existing = list(species_dir.glob("*.jpg"))
    if len(existing) >= max_images:
        logger.info(f"[{species_id}] Already has {len(existing)} images; skipping.")
        return len(existing)

    saved = len(existing)
    seen_hashes = {p.stem for p in existing}
    page = 1

    while saved < max_images and page <= 10:
        params = urllib.parse.urlencode(
            {
                "taxon_name": scientific_name,
                "quality_grade": "research",
                "photos": "true",
                "photo_license": "cc0,cc-by,cc-by-nc,cc-by-sa",
                "per_page": 100,
                "page": page,
                "order_by": "votes",
            }
        )
        data = _fetch_json(f"{INAT_OBSERVATIONS_URL}?{params}")
        results = data.get("results", [])
        if not results:
            break

        for obs in results:
            if saved >= max_images:
                break
            photos = obs.get("photos") or []
            if not photos:
                continue
            photo_url = photos[0].get("url", "")
            if not photo_url:
                continue
            medium_url = photo_url.replace("square.", "medium.")
            url_hash = hashlib.sha1(medium_url.encode("utf-8")).hexdigest()[:16]
            if url_hash in seen_hashes:
                continue

            dest = species_dir / f"{url_hash}.jpg"
            try:
                if _download_image(medium_url, dest):
                    seen_hashes.add(url_hash)
                    saved += 1
            except Exception as exc:
                logger.debug(f"[{species_id}] Failed {medium_url}: {exc}")
            time.sleep(delay_sec)

        page += 1

    logger.info(f"[{species_id}] Total saved: {saved}/{max_images} ({scientific_name})")
    return saved


def main():
    parser = argparse.ArgumentParser(description="Download research-grade bird images from iNaturalist.")
    parser.add_argument("--output-dir", default="training/data", help="Destination directory for species folders.")
    parser.add_argument("--max-images", type=int, default=150, help="Target images per species.")
    parser.add_argument("--delay", type=float, default=0.2, help="Delay between image downloads in seconds.")
    args = parser.parse_args()

    out = Path(args.output_dir)
    total = 0
    for species_id, info in SPECIES_CATALOG.items():
        total += download_species_images(
            species_id=species_id,
            scientific_name=info["scientific_name"],
            output_dir=out,
            max_images=args.max_images,
            delay_sec=args.delay,
        )
    logger.info(f"Dataset download complete. Total images: {total} across {len(SPECIES_CATALOG)} species.")


if __name__ == "__main__":
    main()
