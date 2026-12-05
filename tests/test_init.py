"""Тесты манифеста и слияния интервала опроса (без HA harness)."""

import json
from pathlib import Path
from types import SimpleNamespace

from homeassistant.const import CONF_SCAN_INTERVAL

from custom_components.kursometr_cbr import _scan_interval
from custom_components.kursometr_cbr.const import DEFAULT_SCAN_INTERVAL

MANIFEST_PATH = (
    Path(__file__).resolve().parent.parent
    / "custom_components"
    / "kursometr_cbr"
    / "manifest.json"
)


def test_manifest_key_order():
    """Требование hassfest: domain, name, затем остальные ключи по алфавиту."""
    keys = list(json.loads(MANIFEST_PATH.read_text(encoding="utf-8")))
    assert keys[:2] == ["domain", "name"]
    assert keys[2:] == sorted(keys[2:])


def test_manifest_has_no_external_requirements():
    # aiohttp и сам homeassistant входят в HA — в requirements их быть не должно
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    assert manifest["requirements"] == []
    assert manifest["dependencies"] == []


def test_scan_interval_options_override_data():
    entry = SimpleNamespace(
        data={CONF_SCAN_INTERVAL: 3600}, options={CONF_SCAN_INTERVAL: 120}
    )
    assert _scan_interval(entry) == 120


def test_scan_interval_falls_back_to_data():
    entry = SimpleNamespace(data={CONF_SCAN_INTERVAL: 900}, options={})
    assert _scan_interval(entry) == 900


def test_scan_interval_default():
    entry = SimpleNamespace(data={}, options={})
    assert _scan_interval(entry) == DEFAULT_SCAN_INTERVAL
