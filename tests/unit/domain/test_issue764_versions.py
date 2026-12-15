import pytest

from spec_dock.runtime.domain.installation_version import VersionComparison, compare_versions


@pytest.mark.parametrize(
    ("package", "checkout", "relation"),
    [
        ("0.9.9", "0.9.10", "package_older"),
        ("0.9.10", "0.9.9", "checkout_older"),
        ("0.10.0", "0.9.99", "checkout_older"),
        ("1.0.0", "0.99.99", "checkout_older"),
        ("0.0.0", "0.0.0", "match"),
        ("1" * 59 + ".0.0", "1" * 59 + ".0.0", "match"),
    ],
)
def test_numeric_versions(package: str, checkout: str, relation: str) -> None:
    result = compare_versions(package, checkout.encode() + b"\n")
    assert (result.package, result.checkout, result.relation, result.reason) == (package, checkout, relation, None)


@pytest.mark.parametrize(
    "value",
    [
        "",
        " ",
        " 1.0.0",
        "+1.0.0",
        "-1.0.0",
        "v1.0.0",
        "1.00.0",
        "0.1",
        "1.2.3.4",
        "０.0.0",
        "\ufeff0.0.0",
        "1.0.0\0",
        "1.0.0.dev1",
        "1.0.0rc1",
        "0.0.0+unknown",
        "1.0.0\n",
        "1.0.0\r",
        "1" * 60 + ".0.0",
    ],
)
def test_invalid_values(value: str) -> None:
    raw = value.encode() + b"\n"
    assert compare_versions(value, raw) == VersionComparison(None, None, "undetermined", "package_invalid")
    assert compare_versions(value, b"0.1.0\n") == VersionComparison(None, "0.1.0", "undetermined", "package_invalid")
    assert compare_versions("0.1.0", raw) == VersionComparison("0.1.0", None, "undetermined", "invalid")


@pytest.mark.parametrize("marker", [b"1.0.0", b"\xff\n", b"", b"0.1.0\r\n"])
def test_invalid_marker(marker: bytes) -> None:
    assert compare_versions("0.1.0", marker) == VersionComparison("0.1.0", None, "undetermined", "invalid")


def test_missing_marker() -> None:
    assert compare_versions("bad", "missing") == VersionComparison(None, None, "undetermined", "package_invalid")
    assert compare_versions("1.0.0", "missing") == VersionComparison("1.0.0", None, "undetermined", "missing")
