import pytest

from casa_sigura.common.topics import Topics, normalize_prefix


def test_topics_built_from_default_prefix() -> None:
    t = Topics("idi13/casa1")
    assert t.ambient == "idi13/casa1/temperatura/ambient"
    assert t.apa_calda == "idi13/casa1/temperatura/apa_calda"
    assert t.usa == "idi13/casa1/usa/stare"
    assert t.prezenta == "idi13/casa1/prezenta"
    assert t.status == "idi13/casa1/status"
    assert t.consum("fier_de_calcat") == "idi13/casa1/consum/fier_de_calcat"
    assert t.consum_wildcard == "idi13/casa1/consum/+"
    assert t.temperatura_wildcard == "idi13/casa1/temperatura/#"
    assert t.all_wildcard == "idi13/casa1/#"


def test_topics_prefix_slashes_and_spaces_normalized() -> None:
    assert Topics(" /idi13/casa1/ ").ambient == "idi13/casa1/temperatura/ambient"


def test_topics_consumer_from_topic() -> None:
    t = Topics("idi13/casa1")
    assert t.consumer_from_topic("idi13/casa1/consum/tv") == "tv"
    assert t.consumer_from_topic("idi13/casa1/consum/") is None
    assert t.consumer_from_topic("idi13/casa1/consum/a/b") is None
    assert t.consumer_from_topic("alt/prefix/consum/tv") is None
    assert t.consumer_from_topic("idi13/casa1/prezenta") is None


@pytest.mark.parametrize("bad", ["", "   ", "/", "a/#", "a/+/b", "a//b"])
def test_normalize_prefix_rejects_invalid(bad: str) -> None:
    with pytest.raises(ValueError):
        normalize_prefix(bad)


def test_consum_rejects_invalid_slug() -> None:
    with pytest.raises(ValueError):
        Topics("p").consum("a/b")
