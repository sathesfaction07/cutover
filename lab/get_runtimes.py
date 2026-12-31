"""Download the programs in lab/runtimes.json from their publishers and check each file's checksum.

    python lab/get_runtimes.py FOLDER

About 700 MB, for Windows. Then: python lab/run_quantum.py --downloaded FOLDER --out result.json
"""

from __future__ import annotations

import hashlib
import json
import sys
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

LIST = json.loads((Path(__file__).parent / "runtimes.json").read_text("utf-8"))


def where(item: dict, folder: Path) -> Path:
    """The library file, or the one folder inside the unpacked download."""
    if item["kind"] == "conscrypt":
        return folder / item["url"].rsplit("/", 1)[1]
    return next(p for p in (folder / f"{item['kind']}-{item['version']}").iterdir() if p.is_dir())


def get(item: dict, folder: Path) -> str:
    with urllib.request.urlopen(item["url"], timeout=120) as r:
        data = r.read()
    if hashlib.sha256(data).hexdigest() != item["sha256"]:
        raise SystemExit(f"wrong checksum: {item['url']}")
    name = f"{item['kind']}-{item['version']}"
    if item["kind"] == "conscrypt":
        (folder / item["url"].rsplit("/", 1)[1]).write_bytes(data)
    else:
        file = folder / f"{name}.zip"
        file.write_bytes(data)
        with zipfile.ZipFile(file) as z:
            z.extractall(folder / name)
        file.unlink()
    return name


if __name__ == "__main__":
    target = Path(sys.argv[1])
    target.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(4) as pool:
        for done in pool.map(lambda i: get(i, target), LIST):
            print("ready", done, flush=True)
