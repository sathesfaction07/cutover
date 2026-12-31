"""The fixed part of the search. Code gathers the clues; the agent works out what they mean."""

from __future__ import annotations

import re

from .repo import Repo, image_version
from .rules import Facts

NOT_SHIPPED = re.compile(r"(^|/)(tests?|androidTest|__tests__|e2e|docs?|examples?)/|[Tt]est\.\w+$")
SOURCE = (".java", ".kt", ".dart", ".ts", ".tsx", ".js", ".jsx", ".vue", ".py", ".swift", ".go", ".cs", ".sh")
NOT_BUILD = re.compile(r"\.(md|html|txt|lock|svg|css)$|package-lock\.json$|(^|/)(NOTICE|LICENSE|CHANGELOG)")

RUNTIME = (
    r"^\s*FROM\s|^\s*ARG \w*version|\bjre[-_\d.]|\bjdk[-_\d.]|minSdk|java\.?[vV]ersion|"
    r"maven\.compiler|sourceCompat|jvmToolchain|languageVersion|\"node\":|requires-python|"
    r"@capacitor/android|cordova-android|react-native\"|flutter:"
)
CONNECTS = (
    r"RestTemplate|WebClient|OkHttpClient|Retrofit|HttpClients?\.|HttpClient\(|URLConnection|"
    r"relaxedHTTPSValidation|RestAssured|axios|\bfetch\(|XMLHttpRequest|this\.http\.|\$http|"
    r"PouchDB\(|newman|\bcurl |loadUrl\(|requests\.|httpx|HttpURL|ktor|D2Manager|package:http"
)
CHECKS = (
    r"TrustManager|TrustStrategy|TrustAll|TrustSelfSigned|loadTrustMaterial|HostnameVerifier|"
    r"relaxedHTTPSValidation|rejectUnauthorized|TLS_REJECT|badCertificateCallback|"
    r"onReceivedSslError|network-security-config|networkSecurityConfig|<certificates|"
    r"CertificatePinner|sslSocketFactory|setSSLSocketFactory|verify\s*=\s*False|--insecure"
)


def _clues(repo: Repo, regex: str, wanted, per_file: int, limit: int) -> list[str]:
    rx, out = re.compile(regex), []
    for f in repo.files:
        if NOT_SHIPPED.search(f) or not wanted(f):
            continue
        try:
            lines = repo.lines(f)
        except ValueError:
            continue
        hits = [(n, s) for n, s in enumerate(lines, 1) if len(s) < 1000 and rx.search(s)]
        out += [f"{f}:{n}: {s.strip()[:180]}" for n, s in hits[:per_file]]
        if len(hits) > per_file:
            out.append(f"{f}: ... {len(hits) - per_file} more lines like these")
    return out[:limit] + ([f"... {len(out) - limit} more"] if len(out) > limit else [])


def _is_source(f: str) -> bool:
    return f.endswith(SOURCE)


def _is_build(f: str) -> bool:
    if NOT_BUILD.search(f):
        return False
    return not _is_source(f) or f.endswith((".sh", ".kts"))


def _can_change_checks(f: str) -> bool:
    return _is_source(f) or f.endswith(".xml")


def survey(repo: Repo, lookup=image_version) -> str:
    runtime = _clues(repo, RUNTIME, _is_build, 4, 60)
    images = {m[1] for line in runtime if (m := re.search(r"FROM (?:--\S+ )?([a-z0-9._-]+:[\w.-]+)", line))}
    found = [f"{i} contains {lookup(i)}" for i in sorted(images)[:6]]
    parts = {
        "What sets the runtime": runtime,
        "Exact versions inside those container images": found,
        "What opens connections": _clues(repo, CONNECTS, _is_source, 2, 60),
        "What changes the certificate check": _clues(repo, CHECKS, _can_change_checks, 3, 40),
    }
    return "\n\n".join(f"## {k}\n" + ("\n".join(v) or "nothing found") for k, v in parts.items())


def sharpen(facts: Facts, lookup=image_version) -> Facts:
    """If the agent quoted a container image or a bundled runtime, read the exact version from it."""
    if facts.stack not in ("java", "node"):
        return facts
    for e in facts.evidence:
        quote = str(e.get("quote", ""))
        if m := re.search(r"^\s*FROM (?:--\S+ )?([a-z0-9._-]+:[\w.-]+)", quote):
            m = re.search(rf"{facts.stack.upper()}_VERSION=\D*([\d.]+)", lookup(m[1]))
        else:
            m = re.search(r"\b(?:jre|jdk)-?(\d+\.\d+\.\d+)", quote)
        if m and m[1].split(".")[0] == facts.version.split(".")[0]:
            facts.version, facts.version_kind = m[1], "exact"
    return facts
