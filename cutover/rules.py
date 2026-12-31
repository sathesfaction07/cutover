"""Fixed rules. The model never decides a verdict; this file does.

Every threshold below carries the public source it was read from.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field

LE_COMPAT = "https://letsencrypt.org/docs/certificate-compatibility/"
ANDROID_CAS = "https://android.googlesource.com/platform/system/ca-certificates/"
ANDROID_TLS = "https://developer.android.com/about/versions/10/behavior-changes-all"
NODE_ROOTS = "https://github.com/nodejs/node/blob/v20.0.0/tools/certdata.txt"

# First update of each Java line that trusts ISRG Root X2 (LE_COMPAT).
JAVA_X2 = {8: (8, 0, 401), 11: (11, 0, 22), 17: (17, 0, 10), 21: (21, 0, 2)}
ANDROID_X2_API = 34  # Android 14: first release whose CA list has X2 (ANDROID_CAS)
ANDROID_TLS13_API = 29  # Android 10: TLS 1.3 on by default (ANDROID_TLS)
NODE_X2_MAJOR = 20  # v20.0.0 bundles X2; v18.0.0 does not (NODE_ROOTS)
ANDROID_NAMES = {
    21: "5", 22: "5.1", 23: "6", 24: "7", 25: "7.1", 26: "8", 27: "8.1", 28: "9",
    29: "10", 30: "11", 31: "12", 32: "12L", 33: "13", 34: "14", 35: "15", 36: "16",
}  # fmt: skip

STACKS = ("java", "android", "webview", "browser", "node", "other", "none")
VERSION_KINDS = ("exact", "minimum", "unknown")
CHECKS = ("on", "off", "optional", "unknown")
VERDICTS = (
    "breaks", "breaks_on_some", "connects", "needs_info", "needs_test", "not_affected",
)  # fmt: skip


@dataclass
class Facts:
    connects: bool
    stack: str
    version: str = ""
    version_kind: str = "unknown"
    certificate_check: str = "unknown"
    evidence: list[dict] = field(default_factory=list)

    def problems(self) -> list[str]:
        out = []
        if self.stack not in STACKS:
            out.append(f"stack must be one of {STACKS}")
        if self.version_kind not in VERSION_KINDS:
            out.append(f"version_kind must be one of {VERSION_KINDS}")
        if self.certificate_check not in CHECKS:
            out.append(f"certificate_check must be one of {CHECKS}")
        return out

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Policy:
    """The planned server change."""

    tls13_only: bool = True
    chain_ends_at: str = "X2"  # "X2", or "X1" when the cross-signed chain is served


@dataclass
class Verdict:
    verdict: str
    reason: str
    source: str = ""


def java_version(text: str) -> tuple[int, int, int] | None:
    """'1.8.0_401', '8u401', '11.0.8+10', 'jdk-21.0.13.1+2', '21' -> (major, minor, update)."""
    if m := re.search(r"1\.8\.0(?:_(\d+))?", text):
        return (8, 0, int(m[1] or 0))
    if m := re.search(r"\b8u(\d+)", text):
        return (8, 0, int(m[1]))
    if m := re.search(r"(\d+)(?:\.(\d+))?(?:\.(\d+))?", text):
        return (int(m[1]), int(m[2] or 0), int(m[3] or 0))
    return None


def java_trusts_x2(v: tuple[int, int, int]) -> bool:
    if v[0] >= 22:
        return True
    return v[0] in JAVA_X2 and v >= JAVA_X2[v[0]]


def java_has_tls13(v: tuple[int, int, int]) -> bool:
    return v[0] >= 11 or (v[0] == 8 and v[2] >= 261)


def decide(f: Facts, p: Policy) -> Verdict:
    """Turn facts into a verdict. Unknown facts never become a pass."""
    if not f.connects:
        return Verdict("not_affected", "It makes no connection to the server.")
    if f.stack == "browser":
        return Verdict("connects", "Current browsers trust the new root.", LE_COMPAT)
    if f.stack == "webview":
        return Verdict("needs_test", "Android's in-app browser must be tested on real versions.")
    checks_certificate = f.certificate_check != "off"  # "optional" and "unknown" count as on
    needs_x2 = p.chain_ends_at == "X2" and checks_certificate

    if f.stack == "android":
        m = re.search(r"\d+", f.version)
        if not m:
            return Verdict("needs_info", "The lowest supported Android version is unknown.")
        low = int(m[0])
        need = max(ANDROID_TLS13_API if p.tls13_only else 0, ANDROID_X2_API if needs_x2 else 0)
        if low < need:
            a, b = ANDROID_NAMES.get(low, f"API {low}"), ANDROID_NAMES[need - 1]
            span = f"Android {a}" if a == b else f"Android {a} to {b}"
            why = "does not trust the new root" if needs_x2 else "has TLS 1.3 off by default"
            src = ANDROID_CAS if needs_x2 else ANDROID_TLS
            return Verdict("breaks_on_some", f"{span} {why}.", src)
        return Verdict("connects", "Every supported Android version meets the new settings.")

    if f.stack == "java":
        v = java_version(f.version)
        if not v or f.version_kind == "unknown":
            return Verdict("needs_info", "The Java version is unknown.")
        shown = ".".join(map(str, v)) if any(v[1:]) else str(v[0])
        missing = []
        if p.tls13_only and not java_has_tls13(v):
            missing.append("has no TLS 1.3")
        if needs_x2 and not java_trusts_x2(v):
            missing.append("does not trust the new root")
        if not missing:
            unsafe = "" if checks_certificate else " Its certificate check is switched off."
            return Verdict("connects", f"Java {shown} meets the new settings.{unsafe}", LE_COMPAT)
        what = " and ".join(missing)
        if f.version_kind == "exact":
            return Verdict("breaks", f"It ships with Java {shown}, which {what}.", LE_COMPAT)
        return Verdict("needs_info", f"It accepts Java {shown}, which {what}. Ask which is used.", LE_COMPAT)

    if f.stack == "node":
        m = re.search(r"\d+", f.version)
        if not m or f.version_kind == "unknown":
            return Verdict("needs_info", "The Node version is unknown.")
        if int(m[0]) >= NODE_X2_MAJOR or not needs_x2:
            return Verdict("connects", f"Node {f.version} trusts the new root.", NODE_ROOTS)
        return Verdict("needs_test", f"Node {f.version} may lack the new root.", NODE_ROOTS)

    if f.stack == "other":
        return Verdict("needs_test", "There is no rule for this kind of program yet.")
    return Verdict("needs_info", "How it connects is unknown.")
