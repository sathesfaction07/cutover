import json
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

from cutover import __main__ as cli
from cutover.agent import MAX_STEPS, Agent
from cutover.repo import Repo, image_version
from cutover.rules import Facts, Policy, decide
from cutover.script import inspect
from cutover.survey import sharpen, survey

CASES = Path(__file__).parents[1] / "cases"


@pytest.fixture
def repo(tmp_path):
    root = tmp_path / "app"
    (root / "src").mkdir(parents=True)
    (root / "node_modules").mkdir()
    (tmp_path / "secret.txt").write_text("secret")
    (root / "build.sh").write_text("#!/bin/sh\nwget zulu-jre11.0.8-win.zip\n")
    (root / "src/Main.java").write_text("class Main {\n  RestTemplate t = new RestTemplate();\n}\n")
    (root / "node_modules/x.js").write_text("axios")
    return Repo(root)


def test_tools_stay_inside_the_program(repo):
    assert repo.files == ["build.sh", "src/Main.java"]
    assert "no such file" in repo.read_file("../secret.txt")
    assert "no such file" in repo.read_file("C:/Windows/win.ini")
    assert repo.search("new RestTemplate") == "src/Main.java:2: RestTemplate t = new RestTemplate();"
    assert "bad regular expression" in repo.search("(")


def test_a_made_up_quote_is_caught(repo):
    good = {"file": "build.sh", "line": 2, "quote": "wget zulu-jre11.0.8-win.zip"}
    assert repo.check_evidence([good]) == []
    assert repo.check_evidence([{**good, "quote": "wget zulu-jre21.0.2"}])
    assert repo.check_evidence([{**good, "line": 90}])
    assert repo.check_evidence([{**good, "file": "nope.sh"}])
    assert repo.check_evidence([{**good, "quote": ""}])


def test_image_lookup_only_goes_to_official_images():
    assert "only official" in image_version("evil.example/x:1")
    assert "only official" in image_version("mosipdev/app:latest")


class Model:
    """Plays back scripted replies."""

    def __init__(self, *turns):
        self.turns, self.seen = list(turns), []
        self.models = self

    def generate_content(self, model, contents, config):
        from google.genai import types

        self.seen.append(list(contents))
        name, args = self.turns.pop(0) if len(self.turns) > 1 else self.turns[0]
        part = types.Part(function_call=types.FunctionCall(name=name, args=args))
        content = types.Content(role="model", parts=[part])
        return NS(candidates=[NS(content=content)], function_calls=[part.function_call])


def facts(quote):
    return {
        "connects": True, "stack": "java", "version": "11.0.8", "version_kind": "exact",
        "certificate_check": "on",
        "evidence": [{"file": "build.sh", "line": 2, "quote": quote, "shows": "the version"}],
    }  # fmt: skip


def test_agent_must_correct_a_made_up_quote(repo):
    model = Model(
        ("read_file", {"file": "build.sh"}),
        ("submit_facts", facts("jre 11.0.8 is used here")),
        ("submit_facts", facts("wget zulu-jre11.0.8-win.zip")),
    )
    got, problems = Agent(model).inspect(repo, "an app")
    assert problems == [] and decide(got, Policy()).verdict == "breaks"
    last = model.seen[-1][-1].parts[0].function_response.response["result"]
    assert last.startswith("Rejected") and "quote not found" in last


def test_agent_that_never_proves_its_facts_gets_no_verdict(repo):
    agent = Agent(Model(("submit_facts", facts("made up"))))
    _, problems = agent.inspect(repo, "an app")
    assert problems and agent.calls == MAX_STEPS


def test_plain_script(repo):
    f = inspect(repo, lookup=lambda _: "")
    assert (f.stack, f.version, f.version_kind, f.connects) == ("java", "11.0.8", "exact", True)


@pytest.mark.parametrize("path", sorted(CASES.glob("*/case.json")), ids=lambda p: p.parent.name)
def test_answer_keys_are_well_formed(path):
    case = json.loads(path.read_text("utf-8"))
    Policy(**case["policy"])
    ids = [p["id"] for p in case["programs"]]
    assert len(set(ids)) == len(ids)
    for p in case["programs"]:
        assert len(p["commit"]) == 40 and p["expected"]["verdict"] in cli_verdicts()


def cli_verdicts():
    from cutover.rules import VERDICTS

    return VERDICTS


def test_scoring_and_what_if():
    case = {
        "name": "n", "source": "s", "change": "c", "policy": {},
        "programs": [{"id": "a", "about": "x", "repo": "o/r", "commit": "c",
                      "expected": {"verdict": "breaks", "version": "11.0"}}],
    }  # fmt: skip
    f = Facts(True, "java", "11.0.8", "exact", "on")
    f.evidence = [{"file": "f", "line": 1, "quote": "q"}]
    got = {"verdict": "breaks", "reason": "r", "facts": f.to_dict(), "problems": []}
    assert cli.matches(case["programs"][0]["expected"], got) == {"verdict": True, "version": True}
    assert not cli.matches({"version": "11.0.80"}, got)["version"]
    assert "**1 of 1**" in cli.score(case, {"agent": {"a": got}})
    assert cli.what_if(case, {"a": got}, chain_ends_at="X1")[0][2].startswith("connects")
    text = cli.report(case, {"a": got}, [{"program": "a", "what": "w", "ok": False, "detail": "d"}])
    assert "Will be cut off" in text and "**Tested:** w: failed" in text


def test_survey_gathers_clues_and_skips_tests(tmp_path):
    (tmp_path / "test").mkdir()
    (tmp_path / "Dockerfile").write_text("FROM node:20-alpine\n")
    (tmp_path / "api.js").write_text("const r = await fetch(url)\n")
    (tmp_path / "test/api.js").write_text("process.env.NODE_TLS_REJECT_UNAUTHORIZED = 0\n")
    text = survey(Repo(tmp_path), lookup=lambda i: "NODE_VERSION=20.1.0")
    assert "node:20-alpine contains NODE_VERSION=20.1.0" in text and "api.js:1" in text
    assert "REJECT" not in text and text.endswith("nothing found")


def test_exact_versions_are_read_from_the_quoted_line():
    def sharp(quote, version, stack="java", found="JAVA_VERSION=jdk-21.0.13.1+2"):
        f = Facts(True, stack, version, "minimum", "on", [{"quote": quote}])
        f = sharpen(f, lookup=lambda _: found)
        return f.version, f.version_kind

    assert sharp("FROM eclipse-temurin:21-jre-alpine", "21") == ("21.0.13.1", "exact")
    assert sharp("wget zulu11.41.23-ca-fx-jre11.0.8-win_x64.zip", "11") == ("11.0.8", "exact")
    assert sharp("FROM node:20", "21") == ("21.0.13.1", "exact")
    assert sharp("FROM node:20 as build", "20", "java", "NODE_VERSION=20.1.0") == ("20", "minimum")
    assert sharp("<java.version>21</java.version>", "21") == ("21", "minimum")
    assert sharp("wget jre11.0.8.zip", "17") == ("17", "minimum")


def _right(name: str) -> dict[str, int]:
    case = json.loads((CASES / name / "case.json").read_text("utf-8"))
    out = {"n": len(case["programs"])}
    for who in ("script", "agent"):
        saved = json.loads((CASES / name / "results" / f"{who}.json").read_text("utf-8"))
        ok = [cli.matches(p["expected"], saved[p["id"]])["verdict"] for p in case["programs"]]
        out[who] = sum(ok)
    return out


def test_the_readme_gives_the_saved_scores():
    readme = (CASES.parent / "README.md").read_text("utf-8")
    built_on, a, b = (_right(c) for c in ("mosip-605", "health-field-tools", "home-and-media"))
    unseen = {k: a[k] + b[k] for k in a}
    for row, r in (("MOSIP: 12 programs", built_on), ("**Unseen: 20 programs", unseen)):
        line = next(x for x in readme.splitlines() if x.startswith(f"| {row}"))
        cells = [c.strip(" *") for c in line.strip("|").split("|")]
        assert cells[1:] == [f"{r['script']} of {r['n']}", f"{r['agent']} of {r['n']}"]


@pytest.mark.parametrize("name", ["mosip-605", "health-field-tools", "home-and-media"])
def test_the_reports_match_the_saved_answers(name):
    results = CASES / name / "results"
    lab = results / "lab.json"
    proofs = json.loads(lab.read_text("utf-8")) if lab.exists() else []
    answers = json.loads((results / "agent.json").read_text("utf-8"))
    second = json.loads((results / "quantum.json").read_text("utf-8"))["agent"]
    text = cli.report(json.loads((CASES / name / "case.json").read_text("utf-8")), answers, proofs, second)
    assert text == (CASES / name / "REPORT.md").read_text("utf-8")
