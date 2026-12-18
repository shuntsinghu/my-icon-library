"""Synchronize the subscription manifest with the PNG, ICO, and SVG files in icons/."""

import json
from pathlib import Path, PurePosixPath
from urllib.parse import quote, unquote


RAW_ROOT = "https://raw.githubusercontent.com/shuntsinghu/my-icon-library/refs/heads/main/"
RAW_ROOTS = (
    RAW_ROOT,
    "https://raw.githubusercontent.com/shuntsinghu/my-icon-library/main/",
)
IMAGE_EXTENSIONS = {".png", ".ico", ".svg"}


def managed_image_path(url):
    for root in RAW_ROOTS:
        if url.startswith(root):
            path = unquote(url[len(root):])
            if path.startswith("icons/") and PurePosixPath(path).suffix.lower() in IMAGE_EXTENSIONS:
                return path
    return None


def update_catalog(root):
    manifest_path = root / "icons.json"
    original = manifest_path.read_text(encoding="utf-8-sig")
    catalog = json.loads(original)

    paths = sorted(
        (
            path.relative_to(root).as_posix()
            for path in (root / "icons").rglob("*")
            if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS
        ),
        key=lambda path: (path.casefold(), path),
    )
    image_urls = {path: RAW_ROOT + quote(path, safe="/") for path in paths}

    entries = []
    indexed = set()
    for entry in catalog["icons"]:
        path = managed_image_path(entry["url"])
        if path is None:
            entries.append(entry)
        elif path in image_urls:
            entries.append({**entry, "url": image_urls[path]})
            indexed.add(path)

    for path, url in image_urls.items():
        if path in indexed:
            continue
        file = PurePosixPath(path)
        name = file.stem
        if file.suffix.lower() == ".ico":
            name += " (ICO)"
        entries.append({"name": name, "url": url})

    catalog["icons"] = entries
    updated = json.dumps(catalog, ensure_ascii=False, indent=2) + "\n"
    if updated != original:
        manifest_path.write_text(updated, encoding="utf-8", newline="\n")

    print(f"Catalog contains {len(entries)} entries for {len(paths)} local image files.")


if __name__ == "__main__":
    update_catalog(Path(__file__).resolve().parents[2])
