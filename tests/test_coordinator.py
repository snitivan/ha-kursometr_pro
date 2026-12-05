"""Тесты координатора: извлечение курса и кеши «вчера»/«на завтра»."""

import asyncio
from datetime import date
from types import SimpleNamespace

import pytest
from homeassistant.helpers.update_coordinator import UpdateFailed

from custom_components.kursometr_cbr import coordinator as coord_mod
from custom_components.kursometr_cbr.coordinator import KursometrCoordinator, _extract
from custom_components.kursometr_cbr.xml_api import (
    DailyRates,
    MetalRate,
    XmlConnectionError,
)


def run_coro(coro):
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        return runner.run(coro)


RATES = DailyRates(
    date="2026-12-07",
    currencies={
        "USD": ("Доллар США", 1, 83.3782),
        "JPY": ("Иена", 100, 0.515246),
    },
    metals={
        "GOLD": MetalRate("GOLD", "Золото", "RUB/g", 10926.51),
        "SILVER": MetalRate("SILVER", "Серебро", "RUB/g", 139.67),
    },
)


def rates_for(day: date) -> DailyRates:
    return DailyRates(
        date=day.isoformat(), currencies=RATES.currencies, metals=RATES.metals
    )


def make_coordinator(currency="USD", api=None):
    coord = KursometrCoordinator.__new__(KursometrCoordinator)
    coord.api = api
    coord.currency = currency
    coord.is_metal = currency in ("GOLD", "SILVER")
    coord._yesterday_cache = None
    coord._tomorrow_cache = None
    return coord


def test_extract_currency():
    data = _extract(RATES, "USD", False)
    assert data.rate == pytest.approx(83.3782)
    assert data.nominal == 1
    assert data.value == pytest.approx(83.3782)
    assert data.unit == "RUB"
    assert data.date == "2026-12-07"


def test_extract_currency_nominal_multiplies_value():
    data = _extract(RATES, "JPY", False)
    assert data.nominal == 100
    assert data.value == pytest.approx(51.5246)


def test_extract_metal():
    data = _extract(RATES, "GOLD", True)
    assert data.rate == pytest.approx(10926.51)
    assert data.unit == "RUB/g"
    assert data.nominal == 1


def test_extract_missing_returns_none():
    assert _extract(RATES, "ZZZ", False) is None
    empty = DailyRates(date="2026-12-07", currencies={}, metals={})
    assert _extract(empty, "GOLD", True) is None


def test_update_data_returns_rate():
    async def fake_daily():
        return RATES

    coord = make_coordinator("USD", SimpleNamespace(async_get_daily_rates=fake_daily))
    data = run_coro(coord._async_update_data())
    assert data.rate == pytest.approx(83.3782)


def test_update_data_unknown_currency_raises():
    async def fake_daily():
        return DailyRates(date="2026-12-07", currencies={}, metals={})

    coord = make_coordinator("ZZZ", SimpleNamespace(async_get_daily_rates=fake_daily))
    with pytest.raises(UpdateFailed):
        run_coro(coord._async_update_data())


def test_update_data_metal_without_price_raises():
    async def fake_daily():
        return DailyRates(date="2026-12-07", currencies={}, metals={})

    coord = make_coordinator("GOLD", SimpleNamespace(async_get_daily_rates=fake_daily))
    with pytest.raises(UpdateFailed):
        run_coro(coord._async_update_data())


# --- Вчера ------------------------------------------------------------------


def test_yesterday_is_calendar_day_and_cached(monkeypatch):
    monkeypatch.setattr(coord_mod, "moscow_today", lambda: date(2026, 12, 7))
    calls = []

    async def fake_rates_on(day):
        calls.append(day)
        return rates_for(day)

    coord = make_coordinator(
        "USD", SimpleNamespace(async_get_rates_on_date=fake_rates_on)
    )
    first = run_coro(coord.async_get_yesterday())
    second = run_coro(coord.async_get_yesterday())
    assert first.date == "2026-12-06"
    assert second.date == "2026-12-06"
    assert calls == [date(2026, 12, 6)]  # повторный вызов — из кеша


def test_yesterday_falls_back_to_cache_on_error(monkeypatch):
    today = [date(2026, 12, 7)]
    monkeypatch.setattr(coord_mod, "moscow_today", lambda: today[0])

    async def fake_rates_on(day):
        return rates_for(day)

    coord = make_coordinator(
        "USD", SimpleNamespace(async_get_rates_on_date=fake_rates_on)
    )
    run_coro(coord.async_get_yesterday())  # наполнили кеш за 2026-12-06

    async def failing(day):
        raise XmlConnectionError("offline")

    today[0] = date(2026, 12, 8)  # сменились сутки, кеш промахнулся
    coord.api = SimpleNamespace(async_get_rates_on_date=failing)
    data = run_coro(coord.async_get_yesterday())
    assert data is not None
    assert data.date == "2026-12-06"  # отдали последнее известное значение


# --- Завтра -----------------------------------------------------------------


def test_tomorrow_cached_when_known(monkeypatch):
    monkeypatch.setattr(coord_mod, "moscow_today", lambda: date(2026, 12, 6))
    calls = []

    async def fake_tomorrow():
        calls.append(1)
        return rates_for(date(2026, 12, 7))

    coord = make_coordinator(
        "USD", SimpleNamespace(async_get_tomorrow_rates=fake_tomorrow)
    )
    first = run_coro(coord.async_get_tomorrow())
    second = run_coro(coord.async_get_tomorrow())
    assert first.date == "2026-12-07"
    assert second.date == "2026-12-07"
    assert len(calls) == 1  # определённый курс кешируется


def test_tomorrow_retries_while_pending(monkeypatch):
    monkeypatch.setattr(coord_mod, "moscow_today", lambda: date(2026, 12, 7))
    calls = []

    async def fake_tomorrow():
        calls.append(1)
        return None

    coord = make_coordinator(
        "USD", SimpleNamespace(async_get_tomorrow_rates=fake_tomorrow)
    )
    assert run_coro(coord.async_get_tomorrow()) is None
    assert run_coro(coord.async_get_tomorrow()) is None
    assert len(calls) == 2  # пока курс не определён — пробуем снова
