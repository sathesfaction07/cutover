import pytest

from cutover.rules import Facts, Policy, decide, java_has_tls13, java_trusts_x2, java_version

X2, X1 = Policy(), Policy(chain_ends_at="X1")


def verdict(policy=X2, **facts):
    return decide(Facts(**{"connects": True, "certificate_check": "on", **facts}), policy).verdict


@pytest.mark.parametrize(
    "text, want",
    [("11.0.8", (11, 0, 8)), ("1.8.0_401", (8, 0, 401)), ("8u261", (8, 0, 261)),
     ("jdk-21.0.13.1+2", (21, 0, 13)), ("21", (21, 0, 0)), ("latest", None)],
)  # fmt: skip
def test_java_version(text, want):
    assert java_version(text) == want


@pytest.mark.parametrize(
    "version, trusted",
    [((8, 0, 400), False), ((8, 0, 401), True), ((11, 0, 21), False), ((11, 0, 22), True),
     ((17, 0, 9), False), ((17, 0, 10), True), ((21, 0, 1), False), ((21, 0, 2), True),
     ((22, 0, 0), True), ((16, 0, 2), False)],
)  # fmt: skip
def test_java_roots_match_the_published_list(version, trusted):
    assert java_trusts_x2(version) is trusted


def test_java_tls13():
    assert not java_has_tls13((8, 0, 260)) and java_has_tls13((8, 0, 261))
    assert not java_has_tls13((10, 0, 0)) and java_has_tls13((11, 0, 0))


def test_mosip_desktop_app_breaks_only_because_of_the_root():
    app = dict(stack="java", version="11.0.8", version_kind="exact")
    assert verdict(X2, **app) == "breaks"
    assert verdict(X1, **app) == "connects"


def test_a_lower_limit_is_a_question_not_a_failure():
    assert verdict(stack="java", version="21", version_kind="minimum") == "needs_info"
    assert verdict(stack="java", version="22", version_kind="minimum") == "connects"


def test_no_certificate_check_means_the_root_does_not_matter():
    app = dict(stack="java", version="11.0.8", version_kind="exact")
    assert verdict(**app, certificate_check="off") == "connects"
    assert verdict(**app, certificate_check="optional") == "breaks"
    assert verdict(**app, certificate_check="unknown") == "breaks"


@pytest.mark.parametrize(
    "low, policy, want",
    [("28", X2, "breaks_on_some"), ("33", X2, "breaks_on_some"), ("34", X2, "connects"),
     ("28", X1, "breaks_on_some"), ("29", X1, "connects"), ("", X2, "needs_info")],
)  # fmt: skip
def test_android(low, policy, want):
    assert verdict(policy, stack="android", version=low, version_kind="minimum") == want


def test_android_reason_names_the_versions():
    f = Facts(True, "android", "28", "minimum", "on")
    assert "Android 9 to 13" in decide(f, X2).reason
    assert "Android 9 has TLS 1.3 off" in decide(f, X1).reason


def test_node_and_the_rest():
    assert verdict(stack="node", version="20.10.0", version_kind="exact") == "connects"
    assert verdict(stack="node", version="10", version_kind="exact") == "needs_test"
    assert verdict(stack="node") == "needs_info"
    assert verdict(stack="webview", version="22") == "needs_test"
    assert verdict(stack="other") == "needs_test"
    assert verdict(stack="none") == "needs_info"
    assert verdict(stack="browser") == "connects"
    assert verdict(connects=False, stack="none") == "not_affected"


def test_bad_values_are_reported():
    assert len(Facts(True, "cobol", "1", "maybe", "perhaps").problems()) == 3
