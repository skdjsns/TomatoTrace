from __future__ import annotations

import argparse
import csv
import hashlib
from pathlib import Path
from urllib.parse import quote

import requests
from PIL import Image


REPOSITORY = "pratikkayal/PlantDoc-Dataset"
BRANCH = "master"
CATEGORIES = (
    "Tomato leaf",
    "Tomato Early blight leaf",
    "Tomato Septoria leaf spot",
    "Tomato leaf bacterial spot",
    "Tomato leaf late blight",
    "Tomato leaf mosaic virus",
    "Tomato leaf yellow virus",
    "Tomato mold leaf",
)
IMAGES_PER_CATEGORY = 5
LICENSE = "CC-BY-4.0"
HEADERS = {"User-Agent": "TomatoTrace-Course-Project"}


def _slug(value: str) -> str:
    return (
        value.lower()
        .replace(" ", "-")
        .replace("_", "-")
        .replace("'", "")
    )


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def download_snapshot(output_root: Path) -> list[dict[str, object]]:
    tree_response = requests.get(
        f"https://api.github.com/repos/{REPOSITORY}/git/trees/{BRANCH}",
        params={"recursive": "1"},
        headers=HEADERS,
        timeout=60,
    )
    tree_response.raise_for_status()
    tree_payload = tree_response.json()
    tree_version = tree_payload["sha"]
    blobs = [item for item in tree_payload["tree"] if item["type"] == "blob"]

    output_root.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, object]] = []
    image_number = 0
    for category in CATEGORIES:
        prefix = f"test/{category}/"
        files = sorted(
            (item for item in blobs if item["path"].startswith(prefix)),
            key=lambda item: item["path"],
        )
        if len(files) < IMAGES_PER_CATEGORY:
            raise RuntimeError(f"{category} contains only {len(files)} test images")

        category_slug = _slug(category)
        category_dir = output_root / "images" / category_slug
        category_dir.mkdir(parents=True, exist_ok=True)

        for index, item in enumerate(files[:IMAGES_PER_CATEGORY], start=1):
            source_path = item["path"]
            file_name = f"{category_slug}-{index:02d}{Path(source_path).suffix.lower()}"
            relative_path = Path("images") / category_slug / file_name
            target = output_root / relative_path
            raw_url = (
                f"https://raw.githubusercontent.com/{REPOSITORY}/{BRANCH}/"
                f"{quote(source_path)}"
            )
            if not target.exists():
                response = requests.get(raw_url, headers=HEADERS, timeout=120)
                response.raise_for_status()
                target.write_bytes(response.content)

            with Image.open(target) as image:
                width, height = image.size
                image_format = image.format

            image_number += 1
            rows.append(
                {
                    "image_id": f"plantdoc-{image_number:03d}",
                    "category": category,
                    "split": "test",
                    "relative_path": relative_path.as_posix(),
                    "source_url": (
                        f"https://github.com/{REPOSITORY}/blob/{BRANCH}/"
                        f"{quote(source_path)}"
                    ),
                    "download_url": raw_url,
                    "source_repository": f"https://github.com/{REPOSITORY}",
                    "tree_version": tree_version,
                    "license": LICENSE,
                    "sha256": _sha256(target),
                    "bytes": target.stat().st_size,
                    "width": width,
                    "height": height,
                    "format": image_format or "unknown",
                }
            )

    manifest_path = output_root / "manifest.csv"
    with manifest_path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="Download the frozen PlantDoc tomato subset")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data/raw/plantdoc"),
    )
    args = parser.parse_args()
    rows = download_snapshot(args.output)
    print(f"Downloaded and verified {len(rows)} images.")


if __name__ == "__main__":
    main()
