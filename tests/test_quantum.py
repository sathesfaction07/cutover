import json
from pathlib import Path

import pytest

from cutover import quantum as q
from cutover.repo import Repo
from cutover.rules import Facts

CASES = Path(__file__).parents[1] / "cases"
NAMES = ["mosip-605", "health-field-tools", "home-and-media"]


def ask(own=None, **facts):
    return q.decide_quantum(Facts(**{"connects": True, "version_kind": "exact", **facts}), own).verdict


@pytest.mark.parametrize(
    "version, offers",
    [("8u514", False), ("11.0.8", False), ("11.0.33.1", False), ("17.0.22", False), ("17.0.23", True),
     ("21.0.13.1", False), ("21.0.14", True), ("24.0.2", False), ("25.0.4", False), ("25.0.5", True),
     ("26.0.1", False), ("27", True)],
)  # fmt: skip
def test_java(version, offers):
    assert ask(stack="java", version=version) == ("safe" if offers else "not_safe")


@pytest.mark.parametrize(
    "version, offers",
    [("10.24.1", False), ("20.20.2", False), ("22.19.0", False), ("22.20.0", True), ("23.11.1", False),
     ("24.4.1", False), ("24.5.0", True), ("25.0.0", True)],
)  # fmt: skip
def test_node(version, offers):
    assert ask(stack="node", version=version) == ("safe" if offers else "not_safe")


def test_a_lower_limit_counts_only_if_every_later_version_offers_it():
    low = dict(version_kind="minimum")
    assert ask(stack="java", version="25.0.5", **low) == "needs_info"  # Java 26 doesn't offer it
    assert ask(stack="java", version="27", **low) == "safe"
    assert ask(stack="node", version="22.20.0", **low) == "needs_info"  # Node 23 doesn't offer it
    assert ask(stack="node", version="24.5.0", **low) == "safe"


def test_what_is_not_known_is_never_called_safe():
    for stack in ("java", "node", "none", "other", "webview"):
        assert ask(stack=stack, version="", version_kind="unknown") in ("needs_info", "needs_test")
    for version in ("21", "31", "36", ""):
        assert ask(stack="android", version=version, version_kind="minimum") == "not_safe"
    assert ask(stack="browser") == "safe"
    assert ask(stack="java", version="27", connects=False) == "not_affected"


def app(tmp_path, code, build=""):
    (tmp_path / "src").mkdir()
    (tmp_path / "gradle").mkdir()
    (tmp_path / "src/App.kt").write_text(code)
    (tmp_path / "gradle/libs.versions.toml").write_text(build)
    return Repo(tmp_path)


@pytest.mark.parametrize("version, want", [("2.6.3", "not_safe"), ("2.7.0", "safe"), ("2.10.0", "safe")])
def test_an_app_with_its_own_library_does_not_follow_android(tmp_path, version, want):
    repo = app(
        tmp_path, "Security.insertProviderAt(Conscrypt.newProvider(), 1)", f'conscrypt = "{version}"\n'
    )
    own = q.own_tls(repo)
    assert own["version"] == version and repo.check_evidence(own["evidence"]) == []
    assert ask(own, stack="android", version="23") == want


def test_a_library_of_unknown_version_or_an_own_list_needs_a_test(tmp_path):
    own = q.own_tls(app(tmp_path, "val p = Conscrypt.newProvider()"))
    assert ask(own, stack="android", version="23") == "needs_test"
    assert ask({"what": "own list", "version": ""}, stack="java", version="27") == "needs_test"


def test_only_a_mention_of_the_library_is_not_enough(tmp_path):
    assert q.own_tls(app(tmp_path, "// Conscrypt is part of Android", 'conscrypt = "2.6.3"\n')) is None


def test_an_own_list_is_found(tmp_path):
    own = q.own_tls(app(tmp_path, 'System.setProperty("jdk.tls.namedGroups", "x25519")'))
    assert own["what"] == "own list" and own["evidence"][0]["line"] == 1


def test_a_program_without_code_gets_no_answer(tmp_path):
    result = {"facts": Facts(True, "android", "24", "minimum").to_dict(), "problems": []}
    with pytest.raises(SystemExit, match="Run fetch first"):
        q.answer(result, Repo(tmp_path))


@pytest.mark.parametrize("name", NAMES)
def test_every_program_has_an_answer_in_the_key(name):
    case = json.loads((CASES / name / "case.json").read_text("utf-8"))
    assert all(p["quantum"]["expected"] in q.ANSWERS for p in case["programs"])


def test_the_readme_gives_the_saved_quantum_scores():
    right, wrongly_safe, key = dict.fromkeys(("script", "agent"), 0), 0, []
    for name in NAMES:
        case = json.loads((CASES / name / "case.json").read_text("utf-8"))
        saved = json.loads((CASES / name / "results/quantum.json").read_text("utf-8"))
        for p in case["programs"]:
            want = p["quantum"]["expected"]
            key.append(want)
            for who in right:
                got = saved[who][p["id"]]["answer"]
                right[who] += got == want
                wrongly_safe += got == "safe" != want
    readme = (CASES.parent / "README.md").read_text("utf-8")
    assert wrongly_safe == 0
    assert f"| Quantum-safe answers: all 32 | {right['script']} of 32 | {right['agent']} of 32 |" in readme
    connect = len(key) - key.count("not_affected")
    assert f"Of the {connect} programs that connect, only {key.count('safe')} are ready" in readme
    assert f"{key.count('not_safe')} will keep using the older method" in readme
    assert f"The other {key.count('needs_info') + key.count('needs_test')} need" in readme
