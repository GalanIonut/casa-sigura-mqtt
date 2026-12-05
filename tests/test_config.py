from pathlib import Path

import pytest

from casa_sigura.common.config import (
    BrokerSettings,
    load_settings,
    parse_number,
    save_settings,
    validate_settings,
)


def test_validate_settings_ok() -> None:
    s = validate_settings(" 192.168.1.10 ", "1883", "/idi13/casa1/")
    assert s == BrokerSettings("192.168.1.10", 1883, "idi13/casa1")


@pytest.mark.parametrize("port", ["abc", "", "0", "70000", "-1", "18.5"])
def test_validate_settings_bad_port(port: str) -> None:
    with pytest.raises(ValueError, match="Port"):
        validate_settings("localhost", port, "p")


@pytest.mark.parametrize(
    "host",
    ["localhost", "127.0.0.1", "::1", "192.168.1.10", "test.mosquitto.org", "laptop-ana.local"],
)
def test_validate_settings_good_hosts(host: str) -> None:
    assert validate_settings(host, "1883", "p").host == host


@pytest.mark.parametrize(
    "host",
    [
        "",
        "   ",
        "a b",
        "192.168.1..10",
        "192.168.1.300",
        "192.168.1",
        "192.168.1.10:1883",
        "http://192.168.1.10",
        "-host",
        "a" * 64,
    ],
)
def test_validate_settings_bad_host(host: str) -> None:
    with pytest.raises(ValueError, match="Host"):
        validate_settings(host, "1883", "p")


@pytest.mark.parametrize("prefix", ["", "a/#", "+", "a//b"])
def test_validate_settings_bad_prefix(prefix: str) -> None:
    with pytest.raises(ValueError, match="Prefix"):
        validate_settings("localhost", "1883", prefix)


def test_save_and_load_settings(tmp_path: Path) -> None:
    path = tmp_path / "s.json"
    save_settings(BrokerSettings("10.0.0.5", 1884, "echipa/x"), path)
    assert load_settings(path) == BrokerSettings("10.0.0.5", 1884, "echipa/x")


def test_load_settings_missing_file_returns_defaults(tmp_path: Path) -> None:
    assert load_settings(tmp_path / "nu-exista.json") == BrokerSettings()


@pytest.mark.parametrize(
    "content", ["{nu e json", "[]", '{"host": 5, "port": "x", "prefix": "a/#"}', ""]
)
def test_load_settings_corrupt_file_returns_defaults(tmp_path: Path, content: str) -> None:
    path = tmp_path / "s.json"
    path.write_text(content, encoding="utf-8")
    assert load_settings(path) == BrokerSettings()


def test_save_settings_to_unwritable_location_does_not_raise(tmp_path: Path) -> None:
    save_settings(BrokerSettings(), tmp_path / "nu" / "exista" / "dir" / "s.json")


def test_parse_number_ok() -> None:
    assert parse_number(" 30,5 ", 0, 100, "Prag") == 30.5
    assert parse_number("75", 0, 100, "Prag") == 75.0


@pytest.mark.parametrize("text", ["", "abc", "nan", "inf", "-1", "101"])
def test_parse_number_rejects(text: str) -> None:
    with pytest.raises(ValueError, match="Prag"):
        parse_number(text, 0, 100, "Prag")


def test_fit_geometry_shrinks_to_small_screens() -> None:
    from casa_sigura.common.gui import fit_geometry

    assert fit_geometry("920x720", 1920, 1080) == "920x720"
    assert fit_geometry("920x720", 1280, 720) == "920x610"  # 1920x1080 la 150%
    assert fit_geometry("920x720", 1366, 768) == "920x658"
    assert fit_geometry("920x720", 600, 400) == "640x460"  # nu sub minim
