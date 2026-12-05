"""Тесты чистых помощников мастера настройки (без HA harness)."""

from custom_components.kursometr_cbr.config_flow import (
    HEADER_VALUES,
    _clean_selection,
    _currency_selector,
    _label_of,
)


def test_clean_selection_drops_headers_and_uppercases():
    raw = ["__header_currencies__", "usd", "__header_metals__", "gold", "USD"]
    assert _clean_selection(raw) == ["USD", "GOLD"]


def test_clean_selection_accepts_scalar():
    assert _clean_selection("eur") == ["EUR"]


def test_clean_selection_empty():
    assert _clean_selection(["__header_currencies__", "__header_metals__"]) == []
    assert _clean_selection([]) == []


def test_header_values_are_lowercase():
    assert HEADER_VALUES == {"__header_currencies__", "__header_metals__"}


def test_label_of_currency_and_metal():
    currencies = {"USD": "Доллар США"}
    assert _label_of("USD", currencies) == "USD — Доллар США"
    assert _label_of("GOLD", currencies) == "GOLD — Золото"
    assert _label_of("XXX", {}) == "XXX"


def test_currency_selector_groups_and_metals():
    selector = _currency_selector({"USD": "Доллар США", "EUR": "Евро"})
    options = selector.config["options"]
    values = [o["value"] for o in options]
    assert values[0] == "__header_currencies__"
    assert "__header_metals__" in values
    assert values.index("__header_currencies__") < values.index("USD")
    assert values.index("__header_metals__") < values.index("GOLD")
    labels = {o["value"]: o["label"] for o in options}
    assert labels["GOLD"] == "GOLD — Золото"
    assert labels["SILVER"] == "SILVER — Серебро"
