"""The plain script Cutover is measured against: patterns only, no AI.

It gets the same image lookup and the same rules as the agent.
"""

from __future__ import annotations

import re

from .repo import Repo, image_version
from .rules import Facts

TESTS = re.compile(r"(^|/)(tests?|androidTest|example|examples|e2e)/", re.I)
HTTP = (
    r"new RestTemplate|RestTemplate \w+;|OkHttpClient|HttpClients\.|HttpsURLConnection|"
    r"relaxedHTTPSValidation|axios|this\.http\.|await fetch\(|newman run|curl .*https"
)
NO_CHECK = r"relaxedHTTPSValidation|UNQUESTIONING|TrustAll|TrustStrategy|rejectUnauthorized: *false"


def _find(repo: Repo, regex: str, pattern: str = "*") -> tuple[re.Match, dict] | None:
    rx = re.compile(regex)
    for f in repo.files:
        if TESTS.search(f) or not repo_match(f, pattern):
            continue
        try:
            lines = repo.lines(f)
        except ValueError:
            continue
        for n, line in enumerate(lines, 1):
            if m := rx.search(line):
                return m, {"file": f, "line": n, "quote": line.strip()[:200]}
    return None


def repo_match(file: str, pattern: str) -> bool:
    return pattern == "*" or any(file.endswith(p) for p in pattern.split(","))


def inspect(repo: Repo, lookup=image_version) -> Facts:
    ev = []

    def find(*a):
        hit = _find(repo, *a)
        if hit:
            ev.append(hit[1])
        return hit and hit[0]

    connects = bool(find(HTTP, ".java,.kt,.ts,.tsx,.js,.jsx,.sh"))
    off = "off" if find(NO_CHECK, ".java,.kt,.ts,.js") else "on"
    if m := find(r"minSdkVersion\s*=?\s*(\d+)", ".gradle"):
        stack = "webview" if find(r"@capacitor/android", "package.json") else "android"
        return Facts(connects, stack, m[1], "minimum", off, ev)
    if m := find(r"(?:jre|jdk)[-_]?(\d+\.\d+\.\d+)", ".sh,Dockerfile,.bat"):
        return Facts(connects, "java", m[1], "exact", off, ev)
    if m := find(r"^FROM (?:--\S+ )?((?:eclipse-temurin|openjdk|node|nginx):?\S*)", "Dockerfile"):
        if "nginx" in m[1] or find(r"^FROM nginx", "Dockerfile"):
            return Facts(connects, "browser", "", "unknown", off, ev)
        found = re.search(r"(JAVA|NODE)_VERSION=\D*([\d.]+)", lookup(m[1]))
        if found:
            return Facts(connects, found[1].lower(), found[2], "exact", off, ev)
    if m := find(r"<(?:java\.version|maven\.compiler\.source)>([\d.]+)<", "pom.xml"):
        return Facts(connects, "java", m[1], "minimum", off, ev)
    return Facts(connects, "none", "", "unknown", off, ev)
