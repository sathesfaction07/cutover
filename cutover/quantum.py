"""The second question: after the change, is the connection quantum-safe or quietly on the old method?

Fixed rules, no model. The sources and the plan are in docs/quantum-check.md. True on 1 January 2027.
"Quantum-safe" here means the key exchange X25519MLKEM768, offered without any setting changed.
"""

from __future__ import annotations

import re

from .repo import Repo
from .rules import ANDROID_NAMES, Facts, Verdict, java_version
from .survey import NOT_SHIPPED, SOURCE

JAVA = "https://bugs.openjdk.org/browse/JDK-8377391"
NODE = "https://nodejs.org/dist/index.json"
ANDROID = "https://developer.android.com/blog/posts/securing-androids-network-connections-for-the-quantum-era"
BROWSERS = "https://developers.cloudflare.com/ssl/post-quantum-cryptography/pqc-support/"
CONSCRYPT = "https://github.com/google/conscrypt/releases/tag/2.7.0"

# First release of each Java line that offers it. 21.0.14 and 17.0.23 aren't out yet.
JAVA_FIRST = {17: (17, 0, 23), 21: (21, 0, 14), 25: (25, 0, 5)}
NODE_FIRST = {22: (22, 20, 0), 24: (24, 5, 0)}  # the first ones built with OpenSSL 3.5
OPENSSL_FIRST = (3, 5, 0)
CONSCRYPT_FIRST = (2, 7, 0)
ANDROID_FIRST_API = 31  # Android 12: the oldest that Google's planned update reaches

ANSWERS = ("safe", "not_safe", "needs_info", "needs_test", "not_affected")

OWN_LIBRARY = r"\bConscrypt\.newProvider"
OWN_LIST = r"jdk\.tls\.namedGroups|\bsetNamedGroups\(|\becdhCurve\b|DEFAULT_ECDH_CURVE|\bset_groups\("
CONSCRYPT_VERSION = (
    r"(?i)^\s*[\w-]*conscrypt[\w-]*\s*=\s*\"(\d[\w.-]*)\"|org\.conscrypt:conscrypt-\w+:(\d[\w.-]*)"
)


def number(text: str) -> tuple[int, int, int] | None:
    """'v22.20.0' -> (22, 20, 0), '18' -> (18, 0, 0)"""
    m = re.search(r"(\d+)(?:\.(\d+))?(?:\.(\d+))?", text)
    return (int(m[1]), int(m[2] or 0), int(m[3] or 0)) if m else None


def java_offers(v: tuple[int, int, int]) -> bool:
    return v[0] >= 27 or (v[0] in JAVA_FIRST and v >= JAVA_FIRST[v[0]])


def node_offers(v: tuple[int, int, int]) -> bool:
    return v[0] >= 25 or (v[0] in NODE_FIRST and v >= NODE_FIRST[v[0]])


def openssl_offers(v: tuple[int, int, int]) -> bool:
    return v >= OPENSSL_FIRST


def conscrypt_offers(v: tuple[int, int, int]) -> bool:
    return v >= CONSCRYPT_FIRST


def own_tls(repo: Repo) -> dict | None:
    """An app that brings its own encryption library, or its own list, doesn't follow its platform."""

    def find(regex, wanted):
        rx = re.compile(regex)
        for f in repo.files:
            if NOT_SHIPPED.search(f) or not f.endswith(wanted):
                continue
            try:
                lines = repo.lines(f)
            except ValueError:
                continue
            for n, line in enumerate(lines, 1):
                if len(line) < 1000 and (m := rx.search(line)):
                    return m, {"file": f, "line": n, "quote": line.strip()[:200]}
        return None

    if hit := find(OWN_LIBRARY, SOURCE):
        version = find(CONSCRYPT_VERSION, (".toml", ".gradle", ".kts"))
        found = {"what": "conscrypt", "version": "", "evidence": [hit[1]]}
        if version:
            found["version"] = version[0][1] or version[0][2]
            found["evidence"].append(version[1])
        return found
    if hit := find(OWN_LIST, SOURCE):
        return {"what": "own list", "version": "", "evidence": [hit[1]]}
    return None


def decide_quantum(f: Facts, own: dict | None = None) -> Verdict:
    """Unknown facts never become "safe"."""
    if not f.connects:
        return Verdict("not_affected", "It makes no connection to the server.")
    if own and own["what"] == "conscrypt":
        v = number(own["version"])
        if not v:
            return Verdict("needs_test", "It brings its own encryption library, version unknown.", CONSCRYPT)
        name = f"It brings its own encryption library, Conscrypt {own['version']}"
        if conscrypt_offers(v):
            return Verdict("safe", f"{name}, which offers the quantum-safe method.", CONSCRYPT)
        why = (
            f"{name}, so Android's updates don't reach it. The quantum-safe method is the default from 2.7.0."
        )
        return Verdict("not_safe", why, CONSCRYPT)
    if own:
        return Verdict("needs_test", "It sets its own list of key exchange methods.")
    if f.stack == "browser":
        return Verdict("safe", "Current browsers offer the quantum-safe method.", BROWSERS)
    if f.stack == "webview":
        return Verdict(
            "needs_test", "Android's in-app browser offers it only where it is kept up to date.", ANDROID
        )

    if f.stack == "android":
        plan = "Android doesn't offer it yet. Google plans it for Android 12 and later in January 2027"
        v = number(f.version)
        if v and v[0] < ANDROID_FIRST_API:
            low = ANDROID_NAMES.get(v[0], f"API {v[0]}")
            span = "Android 11" if low == "11" else f"Android {low} to 11"
            return Verdict("not_safe", f"{plan}. {span} isn't in that plan.", ANDROID)
        return Verdict("not_safe", f"{plan}.", ANDROID)

    if f.stack in ("java", "node"):
        java = f.stack == "java"
        name, source = ("Java", JAVA) if java else ("Node", NODE)
        v = java_version(f.version) if java else number(f.version)
        if not v or f.version_kind == "unknown":
            return Verdict("needs_info", f"The {name} version is unknown.", source)
        offers = java_offers(v) if java else node_offers(v)
        if f.version_kind == "exact":
            if offers:
                return Verdict("safe", f"{name} {f.version} offers the quantum-safe method.", source)
            return Verdict("not_safe", f"{name} {f.version} offers only the older methods.", source)
        # A lower limit: every version from there on has to offer it. Java 26 and Node 23 don't.
        if v >= ((27, 0, 0) if java else NODE_FIRST[24]):
            return Verdict("safe", f"Every {name} from {f.version} on offers it.", source)
        return Verdict(
            "needs_info",
            f"It accepts {name} {f.version}. Not every version from there on offers it. Ask which is used.",
            source,
        )

    if f.stack == "other":
        return Verdict("needs_test", "There is no rule for this kind of program yet.")
    return Verdict("needs_info", "How it connects is unknown.")


def answer(result: dict, repo: Repo) -> dict:
    """From one saved result to the second answer. No model call."""
    if not repo.files:
        raise SystemExit(f"no files in {repo.root}. Run fetch first")
    if not result["facts"] or result["problems"]:
        return {
            "answer": "needs_info",
            "reason": "The facts could not be backed up.",
            "source": "",
            "own": None,
        }
    facts = Facts(**result["facts"])
    own = own_tls(repo) if facts.connects else None
    v = decide_quantum(facts, own)
    return {"answer": v.verdict, "reason": v.reason, "source": v.source, "own": own}


def score(case: dict, saved: dict[str, dict]) -> str:
    rows = ["| Program | Correct answer | " + " | ".join(saved) + " |", "|:--|:--|" + ":--|" * len(saved)]
    right, false_safe = dict.fromkeys(saved, 0), dict.fromkeys(saved, 0)
    for p in case["programs"]:
        want, cells = p["quantum"]["expected"], []
        for name, res in saved.items():
            got = res[p["id"]]["answer"]
            right[name] += got == want
            false_safe[name] += got == "safe" != want
            cells.append("✅" if got == want else f"❌ {got}")
        rows.append(f"| {p['id']} | {want} | " + " | ".join(cells) + " |")
    n = len(case["programs"])
    rows.append("| **Right** | | " + " | ".join(f"**{v} of {n}**" for v in right.values()) + " |")
    rows.append("| **Wrongly called safe** | | " + " | ".join(f"**{v}**" for v in false_safe.values()) + " |")
    return "\n".join(rows)
