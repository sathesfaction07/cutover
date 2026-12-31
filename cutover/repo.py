"""Read-only tools over one checked-out program. Nothing here runs the program's code."""

from __future__ import annotations

import fnmatch
import json
import re
import urllib.request
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", "target", "build", "dist", "Pods"}
BINARY = {".png", ".jpg", ".jar", ".aar", ".so", ".zip", ".p12", ".jks", ".ttf", ".pdf", ".onnx"}
MAX_FILE = 400_000


class Repo:
    def __init__(self, root: Path):
        self.root = Path(root).resolve()
        self.files = sorted(self._walk())

    def _walk(self):
        for path in self.root.rglob("*"):
            rel = path.relative_to(self.root)
            if SKIP_DIRS & set(rel.parts) or path.is_symlink() or not path.is_file():
                continue
            if path.suffix.lower() not in BINARY:
                yield rel.as_posix()

    def _path(self, file: str) -> Path:
        path = (self.root / file).resolve()
        if not path.is_relative_to(self.root) or file not in self.files:
            raise ValueError(f"no such file: {file}")
        return path

    def lines(self, file: str) -> list[str]:
        path = self._path(file)
        if path.stat().st_size > MAX_FILE:
            raise ValueError(f"file is too large: {file}")
        return path.read_text("utf-8", errors="replace").splitlines()

    def list_files(self, pattern: str = "*", limit: int = 80) -> str:
        hits = [f for f in self.files if _match(f, pattern)]
        more = f"\n... {len(hits) - limit} more" if len(hits) > limit else ""
        return "\n".join(hits[:limit]) + more or "no files match"

    def search(self, regex: str, pattern: str = "*", limit: int = 40) -> str:
        try:
            rx = re.compile(regex)
        except re.error as e:
            return f"bad regular expression: {e}"
        out, total = [], 0
        chosen = [f for f in self.files if _match(f, pattern)]
        if not chosen:
            return f"no file name matches {pattern!r}; leave files empty to search everything"
        for f in chosen:
            try:
                lines = self.lines(f)
            except ValueError:
                continue
            for n, line in enumerate(lines, 1):
                if rx.search(line[:2000]):
                    total += 1
                    if len(out) < limit:
                        out.append(f"{f}:{n}: {line.strip()[:200]}")
        more = f"\n... {total - limit} more" if total > limit else ""
        return "\n".join(out) + more or "no matches"

    def read_file(self, file: str, start: int = 1, end: int = 120) -> str:
        try:
            lines = self.lines(file)
        except ValueError as e:
            return str(e)
        start, end = max(1, int(start)), min(int(end), int(start) + 200, len(lines))
        return "\n".join(f"{n}: {lines[n - 1][:300]}" for n in range(start, end + 1))

    def check_evidence(self, items: list[dict]) -> list[str]:
        """Every quote must really be in the file, within 3 lines of where it was cited."""
        bad = []
        for e in items:
            file, quote = str(e.get("file", "")), " ".join(str(e.get("quote", "")).split())
            try:
                lines, n = self.lines(file), int(e.get("line", 0))
            except (ValueError, TypeError) as err:
                bad.append(str(err))
                continue
            near = " ".join(" ".join(lines[max(0, n - 4) : n + 3]).split())
            if len(quote) < 4 or quote not in near:
                bad.append(f"quote not found near {file}:{n}")
        return bad


def _match(file: str, pattern: str) -> bool:
    pattern = pattern or "*"
    return fnmatch.fnmatch(file, pattern) or fnmatch.fnmatch(file.rsplit("/", 1)[-1], pattern)


_ACCEPT = ", ".join(
    f"application/vnd.{x}+json"
    for x in (
        "oci.image.index.v1", "docker.distribution.manifest.list.v2",
        "oci.image.manifest.v1", "docker.distribution.manifest.v2",
    )
)  # fmt: skip


class _DropHeaders(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return urllib.request.Request(newurl)


def image_version(image: str) -> str:
    """Exact Java or Node version inside an official Docker Hub image, without pulling it."""
    if not re.fullmatch(r"[a-z0-9._-]+(:[A-Za-z0-9._-]+)?", image):
        return "only official Docker Hub images can be looked up"
    name, _, tag = image.partition(":")

    def get(url, headers=None):
        req = urllib.request.Request(url, headers=headers or {})
        with urllib.request.build_opener(_DropHeaders).open(req, timeout=20) as r:
            return json.load(r)

    try:
        auth = "https://auth.docker.io/token?service=registry.docker.io"
        token = get(f"{auth}&scope=repository:library/{name}:pull")["token"]
        head = {"Authorization": f"Bearer {token}", "Accept": _ACCEPT}
        base = f"https://registry-1.docker.io/v2/library/{name}"
        man = get(f"{base}/manifests/{tag or 'latest'}", head)
        if "manifests" in man:
            digest = next(
                m["digest"] for m in man["manifests"]
                if m["platform"] == {"architecture": "amd64", "os": "linux"}
            )  # fmt: skip
            man = get(f"{base}/manifests/{digest}", head)
        conf = get(f"{base}/blobs/{man['config']['digest']}", head)
    except (OSError, KeyError, StopIteration, ValueError) as e:
        return f"lookup failed: {e}"
    env = [e for e in conf["config"].get("Env", []) if re.match(r"(JAVA|NODE)_VERSION=", e)]
    return f"{env[0]} (image built {conf['created'][:10]})" if env else "no Java or Node inside"
