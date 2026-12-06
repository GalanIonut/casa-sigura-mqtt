import json
import math

import pytest

from casa_sigura.common.messages import (
    STATUS_OFFLINE,
    STATUS_ONLINE,
    ConsumerReading,
    describe_message,
    encode_consumer,
    encode_reading,
    parse_bool,
    parse_consumer,
    parse_door_open,
    parse_float,
    parse_status_online,
)


def test_messages_roundtrip_float() -> None:
    payload = encode_reading(23.5, "C", ts="2026-12-05T12:00:00")
    assert json.loads(payload) == {"valoare": 23.5, "unitate": "C", "ts": "2026-12-05T12:00:00"}
    assert parse_float(payload) == 23.5


def test_messages_roundtrip_bool_and_door() -> None:
    assert parse_bool(encode_reading(False)) is False
    assert parse_bool(encode_reading(True)) is True
    assert parse_door_open(encode_reading("deschisa")) is True
    assert parse_door_open(encode_reading("inchisa")) is False


def test_messages_roundtrip_consumer() -> None:
    payload = encode_consumer(True, 2000, ts="x")
    assert json.loads(payload) == {"pornit": True, "putere_w": 2000, "ts": "x"}
    assert parse_consumer(payload) == ConsumerReading(pornit=True, putere_w=2000)


def test_encode_adds_timestamp_by_default() -> None:
    assert "ts" in json.loads(encode_reading(1.0))


def test_parse_float_accepts_int_and_numeric_text() -> None:
    assert parse_float(b'{"valoare": 30}') == 30.0
    assert parse_float(b"42.5") == 42.5  # payload brut, ex. din mosquitto_pub


@pytest.mark.parametrize(
    "payload",
    [
        b"",
        b"{",
        b"null",
        b'{"valoare": "cald"}',
        b'{"valoare": true}',
        b'{"altceva": 1}',
        b'{"valoare": NaN}',
        b'{"valoare": Infinity}',
        b"nan",
        b"\xff\xfe",
        b"[1, 2]",
    ],
)
def test_parse_float_rejects_invalid(payload: bytes) -> None:
    assert parse_float(payload) is None


@pytest.mark.parametrize("payload", [b"", b'{"valoare": 1}', b'{"valoare": "da"}', b"\xff"])
def test_parse_bool_rejects_invalid(payload: bytes) -> None:
    assert parse_bool(payload) is None


def test_parse_bool_accepts_raw_text() -> None:
    assert parse_bool(b"true") is True
    assert parse_bool(b"false") is False


@pytest.mark.parametrize("payload", [b'{"valoare": "intredeschisa"}', b'{"valoare": 1}', b"x"])
def test_parse_door_rejects_invalid(payload: bytes) -> None:
    assert parse_door_open(payload) is None


def test_parse_door_accepts_raw_text_and_case() -> None:
    assert parse_door_open(b"DESCHISA") is True
    assert parse_door_open('{"valoare": "Închisă"}'.encode()) is False


@pytest.mark.parametrize(
    "payload",
    [
        b"{}",
        b'{"pornit": true}',
        b'{"pornit": "da", "putere_w": 10}',
        b'{"pornit": true, "putere_w": -5}',
        b'{"pornit": true, "putere_w": "mult"}',
        b'{"pornit": true, "putere_w": 1e12}',
        b'{"pornit": true, "putere_w": NaN}',
        b"garbage",
    ],
)
def test_parse_consumer_rejects_invalid(payload: bytes) -> None:
    assert parse_consumer(payload) is None


def test_parse_consumer_rounds_float_power() -> None:
    assert parse_consumer(b'{"pornit": false, "putere_w": 150.4}') == ConsumerReading(False, 150)


def test_status_parsing() -> None:
    assert parse_status_online(STATUS_ONLINE) is True
    assert parse_status_online(STATUS_OFFLINE) is False
    assert parse_status_online(b"poate") is None
    assert not math.isnan(0.0)


# ---- descrierea mesajelor pentru jurnal ------------------------------------------------
@pytest.mark.parametrize(
    ("topic", "payload", "expected"),
    [
        (
            "idi13/casa1/temperatura/ambient",
            b'{"valoare": 23.5, "unitate": "C", "ts": "2026-12-05T12:00:01"}',
            "temperatura/ambient = 23.5 °C (trimis 12:00:01)",
        ),
        (
            "idi13/casa1/consum/aragaz",
            b'{"pornit": true, "putere_w": 1500, "ts": "2026-12-05T12:00:02"}',
            "consum/aragaz: pornit, 1500 W (trimis 12:00:02)",
        ),
        ("idi13/casa1/consum/tv", b'{"pornit": false, "putere_w": 150}', "consum/tv: oprit, 150 W"),
        ("idi13/casa1/prezenta", b'{"valoare": false}', "prezenta = nu"),
        ("idi13/casa1/usa/stare", b'{"valoare": "deschisa"}', "usa/stare = deschisa"),
        ("idi13/casa1/status", b"online", "status: online"),
        ("idi13/casa1/usa/stare", b"", "usa/stare: (mesaj gol)"),
        ("idi13/casa1/usa/stare", b"\xff\xfe", "usa/stare: (date binare, 2 octeți)"),
        ("idi13/casa1/x", b'{"a": 1}', 'x: {"a": 1}'),
    ],
)
def test_describe_message(topic: str, payload: bytes, expected: str) -> None:
    assert describe_message(topic, payload, "idi13/casa1") == expected


def test_describe_message_truncates_long_text() -> None:
    text = describe_message("t", b"a" * 500)
    assert len(text) < 120
