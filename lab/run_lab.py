"""Prove the important verdicts with the real programs' own runtime.

    python lab/run_lab.py --jre PATH_TO_JRE_11.0.8 --out cases/mosip-605/results/lab.json

The JRE is the file MOSIP's registration/configure.sh bundles, from its publisher:
https://cdn.azul.com/zulu/bin/zulu11.41.23-ca-fx-jre11.0.8-win_x64.zip
Needs a JDK on PATH (to compile) and Python with OpenSSL 3.5 or later.
"""

from __future__ import annotations

import argparse
import json
import ssl
import subprocess
import tempfile
import threading
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

HERE = Path(__file__).parent
X2_ONLY = "https://valid.x2.test-certs.letsencrypt.org/"  # chain ends at ISRG Root X2
X2_AND_X1 = "https://letsencrypt.org/"  # same kind of chain, plus the link to ISRG Root X1
GROUPS = "SecP384r1MLKEM1024:X25519MLKEM768:secp384r1"  # MOSIP's planned key exchange list


def make_cert(folder: Path) -> None:
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec

    key = ec.generate_private_key(ec.SECP384R1())
    name = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, "localhost")])
    now = datetime.now(timezone.utc)
    cert = (
        x509.CertificateBuilder().subject_name(name).issuer_name(name)
        .public_key(key.public_key()).serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(days=1)).not_valid_after(now + timedelta(days=2))
        .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
        .sign(key, hashes.SHA384())
    )  # fmt: skip
    enc = serialization.Encoding.PEM
    pem = key.private_bytes(enc, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
    (folder / "key.pem").write_bytes(pem)
    (folder / "cert.pem").write_bytes(cert.public_bytes(enc))


class _Server(HTTPServer):
    def __init__(self, *a):
        super().__init__(*a)
        self.seen: list = []

    def get_request(self):
        sock, addr = super().get_request()
        self.seen.append(f"{sock.version()} {sock.group()}")
        return sock, addr


class _Hello(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Length", "2")
        self.end_headers()
        self.wfile.write(b"ok")

    def log_message(self, *a):
        pass


def policy_server(folder: Path, groups: str = GROUPS) -> _Server:
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_3
    ctx.set_groups(groups)
    ctx.load_cert_chain(folder / "cert.pem", folder / "key.pem")
    server = _Server(("127.0.0.1", 0), _Hello)
    server.socket = ctx.wrap_socket(server.socket, server_side=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--jre", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    java = str(next(p for p in (a.jre / "bin/java.exe", a.jre / "bin/java") if p.exists()))
    out = []
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        cmd = ["javac", "--release", "11", "-d", str(tmp), str(HERE / "Connect.java")]
        subprocess.run(cmd, check=True)
        make_cert(tmp)
        store = ["-storetype", "JKS", "-storepass", "changeit", "-keystore", str(tmp / "trust.jks")]
        imp = ["keytool", "-importcert", "-noprompt", "-alias", "lab", "-file", str(tmp / "cert.pem")]
        subprocess.run([*imp, *store], check=True, capture_output=True)
        server = policy_server(tmp)
        local = f"https://localhost:{server.server_port}/"
        trust = [f"-Djavax.net.ssl.trustStore={tmp / 'trust.jks'}",
                 "-Djavax.net.ssl.trustStorePassword=changeit"]  # fmt: skip

        def check(program, what, url, expect, flags=(), extra=()):
            line = subprocess.run(
                [java, *flags, "-cp", str(tmp), "Connect", url, *extra],
                capture_output=True, text=True, timeout=40,
            ).stdout.strip()  # fmt: skip
            detail = line if url != local else f"{line}; server saw {server.seen[-1:]}"
            ok = line.startswith("OK")
            out.append({"program": program, "what": what, "url": url, "ok": ok,
                        "as_expected": ok == expect, "detail": detail})  # fmt: skip
            print(("ok  " if ok == expect else "DIFF"), what, "->", detail)

        reg, demo = "registration-client", "authentication-demo-ui"
        check(reg, "Its bundled Java 11.0.8, chain ending at the new root only", X2_ONLY, False)
        check(reg, "Same Java, chain that also links to the older root", X2_AND_X1, True)
        check(reg, "Same Java, planned TLS 1.3 and key exchange settings, root installed",
              local, True, trust)  # fmt: skip
        check(demo, "Certificate check switched off as in its code, on Java 11.0.8",
              X2_ONLY, True, (), ("trust-all",))  # fmt: skip
        server.shutdown()
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out, indent=1), "utf-8")
    return 0 if all(r["as_expected"] for r in out) else 1


if __name__ == "__main__":
    raise SystemExit(main())
