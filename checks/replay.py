"""Check the published results again, from the programs' own code. No AI and no key needed.

    python -m cutover fetch cases/mosip-605
    python checks/replay.py cases/mosip-605

The plain script runs again and must give what was saved. The AI agent's saved answers aren't asked
for again: every quote must still be in the file it names, and its facts must lead to the same verdict and
the same quantum-safe answer.

One thing is taken from the saved results: the version inside a container image. Images are rebuilt, so
looking it up again would give a newer version than on the day of the run.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from cutover import quantum, script  # noqa: E402
from cutover.__main__ import load, program_repo  # noqa: E402
from cutover.rules import Facts, Policy, decide  # noqa: E402


def saved_image(facts: dict):
    """Stands in for the image lookup, and gives the version that was found on the day of the run."""
    return lambda image: f"{facts['stack'].upper()}_VERSION={facts['version']}"


def replay(case: dict, cache: Path, saved: dict[str, dict]) -> tuple[list[str], int]:
    """What no longer matches, and how many of the agent's quotes were checked."""
    policy, wrong, checked = Policy(**case["policy"]), [], 0
    for p in case["programs"]:
        name, repo = p["id"], program_repo(p, cache)
        if not repo.files:
            wrong.append(f"{name}: no files. Run fetch first")
            continue

        old = saved["script"][name]
        new = script.inspect(repo, saved_image(old["facts"]))
        if new.to_dict() != old["facts"] or decide(new, policy).verdict != old["verdict"]:
            wrong.append(f"{name}: the script now gives something else: {new.to_dict()}")

        old = saved["agent"][name]
        if not old["facts"] or old["problems"]:
            if old["verdict"] != "needs_info":
                wrong.append(f"{name}: the agent has a verdict without proven facts")
            continue
        facts = Facts(**old["facts"])
        wrong += [f"{name}: {bad}" for bad in facts.problems() + repo.check_evidence(facts.evidence)]
        checked += len(facts.evidence)
        if (verdict := decide(facts, policy).verdict) != old["verdict"]:
            wrong.append(f"{name}: the rules now say {verdict}, saved was {old['verdict']}")
        if (second := quantum.answer(old, repo)) != saved["quantum"]["agent"][name]:
            wrong.append(f"{name}: the quantum-safe answer is now {second}")
        if second["own"]:
            wrong += [f"{name}: {bad}" for bad in repo.check_evidence(second["own"]["evidence"])]
            checked += len(second["own"]["evidence"])
    return wrong, checked


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("case", type=Path)
    ap.add_argument("--cache", type=Path, default=Path(".cache"))
    a = ap.parse_args()
    case, results = load(a.case), a.case / "results"
    saved = {
        n: json.loads((results / f"{n}.json").read_text("utf-8")) for n in ("script", "agent", "quantum")
    }
    wrong, checked = replay(case, a.cache, saved)
    for line in wrong:
        print("DIFF", line)
    print(f"{len(case['programs'])} programs, {checked} quotes checked, {len(wrong)} differences")
    return 1 if wrong else 0


if __name__ == "__main__":
    raise SystemExit(main())
