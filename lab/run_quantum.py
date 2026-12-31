"""Test the quantum-safe rules against real programs.

    python lab/run_quantum.py --java JRE_FOLDER --node NODE_FOLDER --python PYTHON --conscrypt JAR

Each option can be given more than once. Or give --downloaded, see lab/get_runtimes.py.

The rules give their answer before each run. Then the real program connects, with its default settings,
to two servers on this computer:

- planned: MOSIP's planned list, which has the quantum-safe method and an older one
- only: accepts nothing but the quantum-safe method

Needs a JDK on PATH (to compile) and Python with OpenSSL 3.5 or later.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]

import get_runtimes  # noqa: E402
import run_lab  # noqa: E402

from cutover import quantum as q  # noqa: E402

METHOD = "X25519MLKEM768"
NODE = """require('https').get(process.argv[1], {rejectUnauthorized: false, timeout: 8000}, r => {
r.resume(); r.on('end', () => console.log('OK'))}).on('error', e => console.log('FAILED ' + e.message))"""
PYTHON = """import ssl, sys, urllib.request
try:
    urllib.request.urlopen(sys.argv[1], context=ssl._create_unverified_context(), timeout=8).read()
    print("OK")
except Exception as e:
    print("FAILED", e)"""


def said(*cmd) -> str:
    done = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, timeout=60)
    return (done.stdout.strip() or done.stderr.strip()).splitlines()[-1]


def program(folder: Path, name: str) -> Path:
    return next(
        p for p in (folder / f"bin/{name}.exe", folder / f"bin/{name}", folder / f"{name}.exe") if p.exists()
    )


def clients(a, classes: Path):
    """Yields (what, version, what the rules say, command that takes an address)."""
    for folder in a.java:
        java = program(folder, "java")
        text = subprocess.run(
            [str(java), "-XshowSettings:properties", "-version"], capture_output=True, text=True
        )
        v = re.search(r"java\.version = (\S+)", text.stderr)[1]
        yield "Java", v, q.java_offers(q.java_version(v)), [java, "-cp", classes, "Handshake"], []
    for folder in a.node:
        node = program(folder, "node")
        v = said(node, "-p", "process.versions.node")
        yield "Node", v, q.node_offers(q.number(v)), [node, "-e", NODE], []
    for exe in a.python:
        v = said(exe, "-c", "import ssl; print(ssl.OPENSSL_VERSION.split()[1])")
        yield "Python with OpenSSL", v, q.openssl_offers(q.number(v)), [exe, "-c", PYTHON], []
    for jar in a.conscrypt:
        v = re.search(r"(\d+\.\d+\.\d+)", jar.name)[1]
        path = f"{classes}{';' if sys.platform == 'win32' else ':'}{jar}"
        yield (
            "Conscrypt",
            v,
            q.conscrypt_offers(q.number(v)),
            ["java", "-cp", path, "Handshake"],
            ["conscrypt"],
        )


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    for name in ("java", "node", "python", "conscrypt"):
        ap.add_argument(f"--{name}", type=Path, action="append", default=[])
    ap.add_argument("--downloaded", type=Path, help="folder filled by lab/get_runtimes.py")
    ap.add_argument("--out", type=Path, required=True)
    a, out = ap.parse_args(), []
    for item in get_runtimes.LIST if a.downloaded else []:
        getattr(a, item["kind"]).append(get_runtimes.where(item, a.downloaded))
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        subprocess.run(
            ["javac", "-nowarn", "--release", "11", "-d", str(tmp), str(HERE / "Handshake.java")], check=True
        )
        run_lab.make_cert(tmp)
        servers = {"planned": run_lab.policy_server(tmp), "only": run_lab.policy_server(tmp, METHOD)}
        for what, version, offers, cmd, extra in clients(a, tmp):
            row = {"what": what, "version": version, "rules_say_quantum_safe": offers}
            for name, server in servers.items():
                server.seen.clear()
                line = said(*cmd, f"https://localhost:{server.server_port}/", *extra)
                row[name] = {"connected": line.startswith("OK"), "server_saw": server.seen[-1:], "said": line}
            used = row["planned"]["connected"] and METHOD in "".join(row["planned"]["server_saw"])
            row["right"] = row["planned"]["connected"] and offers == used == row["only"]["connected"]
            out.append(row)
            print(
                "ok  " if row["right"] else "MISS",
                what,
                version,
                "| rules:",
                offers,
                "|",
                row["planned"],
                "|",
                row["only"],
            )
        for server in servers.values():
            server.shutdown()
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out, indent=1), "utf-8")
    print(f"{sum(r['right'] for r in out)} of {len(out)} right")
    return 0 if out and all(r["right"] for r in out) else 1


if __name__ == "__main__":
    raise SystemExit(main())
