"""python -m cutover fetch|script|agent|quantum|score|report CASE_DIR"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import quantum, script
from .agent import MODEL, Agent
from .repo import Repo
from .rules import Facts, Policy, decide
from .survey import sharpen


def load(case: Path) -> dict:
    return json.loads((case / "case.json").read_text("utf-8"))


def fetch(case: dict, cache: Path) -> None:
    def one(p):
        dest = cache / p["repo"].split("/")[1]
        git = ["git", "-c", "core.longpaths=true"]
        if not (dest / ".git").exists():
            subprocess.run([*git, "init", "-q", str(dest)], check=True)
            url = f"https://github.com/{p['repo']}"
            subprocess.run([*git, "-C", str(dest), "remote", "add", "origin", url], check=True)
        head = subprocess.run([*git, "-C", str(dest), "rev-parse", "HEAD"], capture_output=True, text=True)
        if head.stdout.strip() != p["commit"]:
            get = ["fetch", "-q", "--depth", "1", "origin", p["commit"]]
            subprocess.run([*git, "-C", str(dest), *get], check=True)
            env = {**os.environ, "GIT_LFS_SKIP_SMUDGE": "1"}
            out = ["checkout", "-q", "FETCH_HEAD"]
            subprocess.run([*git, "-C", str(dest), *out], check=True, env=env)
        return p["id"]

    with ThreadPoolExecutor(6) as pool:
        for name in pool.map(one, case["programs"]):
            print("ready", name)


def program_repo(p: dict, cache: Path) -> Repo:
    return Repo(cache / p["repo"].split("/")[1] / p.get("subdir", "."))


def run(case: dict, cache: Path, who: str, out: Path, pause: float, workers: int, model: str):
    policy = Policy(**case["policy"])
    done = json.loads(out.read_text("utf-8")) if out.exists() else {}
    client = None
    if who == "agent":
        from google import genai

        client = genai.Client()

    def one(p):
        repo = program_repo(p, cache)
        if who == "script":
            facts, problems, calls, steps = script.inspect(repo), [], 0, []
        else:
            steps = []
            agent = Agent(client, model, pause=pause, log=lambda *a: steps.append(a))
            facts, problems = agent.inspect(repo, p["about"])
            calls = agent.calls
            facts = sharpen(facts) if facts else None
        v = decide(facts, policy) if facts and not problems else None
        return p["id"], {
            "verdict": v.verdict if v else "needs_info",
            "reason": v.reason if v else "The agent could not back up its facts.",
            "source": v.source if v else "",
            "facts": facts.to_dict() if facts else None,
            "problems": problems,
            "model_calls": calls,
            "steps": [f"{n} {name} {json.dumps(a)[:160]}" for n, name, a in steps],
        }

    todo = [p for p in case["programs"] if p["id"] not in done]
    with ThreadPoolExecutor(workers if who == "agent" else 6) as pool:
        for name, result in pool.map(one, todo):
            done[name] = result
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(json.dumps(done, indent=1, ensure_ascii=False), "utf-8")
            print(f"{name:30} {result['verdict']}", flush=True)


def matches(expected: dict, got: dict) -> dict:
    """Which expected facts were right. A version matches when it starts with the expected one."""
    facts = got["facts"] or {}
    ok = {}
    for key, want in expected.items():
        have = got["verdict"] if key == "verdict" else str(facts.get(key, ""))
        ok[key] = have == want or (key == "version" and have.startswith(want + "."))
    return ok


def score(case: dict, runs: dict[str, dict]) -> str:
    rows = ["| Program | Correct answer | " + " | ".join(runs) + " |", "|:--|:--|" + ":--|" * len(runs)]
    right = dict.fromkeys(runs, 0)
    facts = {n: [0, 0] for n in runs}
    for p in case["programs"]:
        cells = []
        for name, res in runs.items():
            got = res.get(p["id"])
            if not got:
                cells.append("not run")
                continue
            ok = matches(p["expected"], got)
            right[name] += ok["verdict"]
            facts[name][0] += sum(v for k, v in ok.items() if k != "verdict")
            facts[name][1] += len(ok) - 1
            wrong = [k for k, v in ok.items() if not v and k != "verdict"]
            mark = "✅" if ok["verdict"] else "❌ " + got["verdict"]
            cells.append(mark + (f" (wrong: {', '.join(wrong)})" if wrong else ""))
        rows.append(f"| {p['id']} | {p['expected']['verdict']} | " + " | ".join(cells) + " |")
    n = len(case["programs"])
    rows.append("| **Verdicts right** | | " + " | ".join(f"**{right[r]} of {n}**" for r in runs) + " |")
    rows.append("| **Facts right** | | " + " | ".join(f"**{a} of {b}**" for a, b in facts.values()) + " |")
    return "\n".join(rows)


def what_if(case: dict, results: dict, **change) -> list[tuple[str, str, str]]:
    """Which verdicts change under a different server plan. No model calls."""
    other, out = Policy(**{**case["policy"], **change}), []
    for p in case["programs"]:
        r = results.get(p["id"])
        if r and r["facts"] and not r["problems"]:
            v = decide(Facts(**r["facts"]), other)
            if v.verdict != r["verdict"] or v.reason != r["reason"]:
                out.append((p["id"], r["verdict"], f"{v.verdict}: {v.reason}"))
    return out


def quantum_part(case: dict, answers: dict) -> list[str]:
    """The report's second half: who is quantum-safe after the change, and who only thinks so."""
    title = {
        "not_safe": "Connects, but not quantum-safe", "needs_test": "Needs a test",
        "needs_info": "Needs an answer", "safe": "Quantum-safe",
    }  # fmt: skip
    out = ["## Is the connection quantum-safe?", ""]
    out += [
        "If the server offers the quantum-safe method `X25519MLKEM768` and keeps an older one as a fallback. "
    ]
    out[-1] += "Nothing fails when a program uses the older one, so nobody is told. As of 1 January 2027."
    out += [""]
    for kind, name in title.items():
        hits = [p for p in case["programs"] if answers.get(p["id"], {}).get("answer") == kind]
        if not hits:
            continue
        out += [f"### {name}", ""]
        for p in hits:
            a = answers[p["id"]]
            out += [f"- **{p['id']}**: {a['reason']}" + (f" [Source]({a['source']})" if a["source"] else "")]
            for e in (a["own"] or {}).get("evidence", []):
                path = f"{p.get('subdir', '')}/{e['file']}".strip("/")
                url = f"https://github.com/{p['repo']}/blob/{p['commit']}/{path}#L{e['line']}"
                out += [f"  - [{path}:{e['line']}]({url}): `{e['quote']}`"]
        out += [""]
    return out


def report(case: dict, results: dict, proofs: list[dict], answers: dict | None = None) -> str:
    order = ["breaks", "breaks_on_some", "needs_test", "needs_info", "connects", "not_affected"]
    title = {
        "breaks": "Will be cut off", "breaks_on_some": "Cut off on some versions",
        "needs_test": "Needs a test", "needs_info": "Needs an answer",
        "connects": "Will connect", "not_affected": "Not affected",
    }  # fmt: skip
    out = [f"# {case['name']}", "", case["change"], "", f"Source: {case['source']}", ""]
    by_id = {p["id"]: p for p in case["programs"]}
    for kind in order:
        hits = [(i, r) for i, r in results.items() if r["verdict"] == kind and i in by_id]
        if not hits:
            continue
        out += [f"## {title[kind]}", ""]
        for i, r in hits:
            p = by_id[i]
            out += [f"**{i}** ({p['about']}): {r['reason']}"]
            if p.get("note"):
                out += [f"- Note: {p['note']}"]
            sub = p.get("subdir", "")
            for e in (r["facts"] or {}).get("evidence", []):
                path = f"{sub}/{e['file']}".strip("/")
                url = f"https://github.com/{p['repo']}/blob/{p['commit']}/{path}#L{e['line']}"
                quote = " ".join(e["quote"].split())[:140]
                out += [f"- [{path}:{e['line']}]({url}): `{quote}`"]
            for pr in proofs:
                if pr.get("program") == i:
                    end = "connected" if pr["ok"] else "failed"
                    out += [f"- **Tested:** {pr['what']}: {end} ({pr['detail']})"]
            out += [""]
    changes = what_if(case, results, chain_ends_at="X1")
    if changes:
        out += ["## If the server also links to the older root (ISRG Root X1)", ""]
        out += [f"- **{i}**: {a} → {b}" for i, a, b in changes] + [""]
    if answers:
        out += quantum_part(case, answers)
    return "\n".join(out)


def main(argv=None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(prog="cutover", description=__doc__)
    ap.add_argument("action", choices=["fetch", "script", "agent", "quantum", "score", "report"])
    ap.add_argument("case", type=Path)
    ap.add_argument("--cache", type=Path, default=Path(os.environ.get("CUTOVER_CACHE", ".cache")))
    ap.add_argument("--name", default="", help="name of the result file")
    ap.add_argument("--pause", type=float, default=0, help="seconds before each model call")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--model", default=MODEL)
    a = ap.parse_args(argv)
    case, results = load(a.case), a.case / "results"
    if a.action == "fetch":
        fetch(case, a.cache)
    elif a.action in ("script", "agent"):
        out = results / f"{a.name or a.action}.json"
        run(case, a.cache, a.action, out, a.pause, a.workers, a.model)
    elif a.action == "quantum":
        saved = {n: json.loads((results / f"{n}.json").read_text("utf-8")) for n in ("script", "agent")}
        with ThreadPoolExecutor(6) as pool:
            repos = dict(pool.map(lambda p: (p["id"], program_repo(p, a.cache)), case["programs"]))
        out = {n: {i: quantum.answer(r[i], repos[i]) for i in repos} for n, r in saved.items()}
        (results / "quantum.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), "utf-8")
        print(quantum.score(case, out))
    elif a.action == "score":
        names = a.name.split(",") if a.name else ["script", "agent"]
        runs = {n: json.loads((results / f"{n}.json").read_text("utf-8")) for n in names}
        print(score(case, runs))
    else:
        res = json.loads((results / f"{a.name or 'agent'}.json").read_text("utf-8"))
        lab = results / "lab.json"
        proofs = json.loads(lab.read_text("utf-8")) if lab.exists() else []
        second = results / "quantum.json"
        answers = json.loads(second.read_text("utf-8"))["agent"] if second.exists() else None
        (a.case / "REPORT.md").write_text(report(case, res, proofs, answers), "utf-8")
        print("wrote", a.case / "REPORT.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
