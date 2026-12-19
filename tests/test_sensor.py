"""Тесты сенсоров: иконки, статусы и доступность (без HA harness)."""

from types import SimpleNamespace

from homeassistant.components.sensor import SensorStateClass

from custom_components.kursometr_cbr.const import DOMAIN
from custom_components.kursometr_cbr.coordinator import RateData
from custom_components.kursometr_cbr.sensor import (
    ICONS,
    STATUS_OK,
    STATUS_PENDING,
    KursometrForecastSensor,
    KursometrHistorySensor,
    KursometrSensor,
)

USD = RateData(
    rate=83.3782,
    name="Доллар США",
    nominal=1,
    value=83.3782,
    date="2026-12-07",
    unit="RUB",
)


def test_icons_cover_metals_and_major_currencies():
    assert ICONS["GOLD"] == "mdi:gold"
    assert ICONS["SILVER"] == "mdi:silver"
    assert ICONS["USD"] == "mdi:currency-usd"
    assert ICONS["EUR"] == "mdi:currency-eur"


def test_main_sensor_value_and_attributes():
    sensor = KursometrSensor.__new__(KursometrSensor)
    sensor.coordinator = SimpleNamespace(currency="USD", data=USD)
    assert sensor.native_value == 83.3782
    assert sensor.native_unit_of_measurement == "RUB"
    attrs = sensor.extra_state_attributes
    assert attrs["currency"] == "USD"
    assert attrs["currency_name"] == "Доллар США"
    assert attrs["date"] == "2026-12-07"


def test_forecast_unavailable_without_data():
    sensor = KursometrForecastSensor.__new__(KursometrForecastSensor)
    sensor.coordinator = SimpleNamespace(currency="USD")
    sensor._extra = None
    assert sensor.available is False
    assert sensor.native_value is None
    assert sensor.extra_state_attributes["status"] == STATUS_PENDING


def test_forecast_available_with_data():
    sensor = KursometrForecastSensor.__new__(KursometrForecastSensor)
    sensor.coordinator = SimpleNamespace(currency="USD")
    sensor._extra = USD
    assert sensor.available is True
    assert sensor.native_value == 83.3782
    assert sensor.native_unit_of_measurement == "RUB"
    attrs = sensor.extra_state_attributes
    assert attrs["status"] == STATUS_OK
    assert attrs["date"] == "2026-12-07"


def test_sensors_keep_measurement_for_statistics():
    # measurement даёт долгосрочную статистику; device_class monetary
    # запрещает measurement, поэтому его у курсов быть не должно.
    # Проверяем на экземплярах: метaclass HA превращает _attr_* класса
    # в property, на классе значение не прочитать.
    entry = SimpleNamespace(entry_id="entry1", title="USD → RUB")
    coord = SimpleNamespace(currency="USD", data=USD)
    for sensor in (
        KursometrSensor(coord, entry),
        KursometrHistorySensor(coord, entry),
        KursometrForecastSensor(coord, entry),
    ):
        assert sensor.state_class == SensorStateClass.MEASUREMENT
        assert sensor.device_class is None


def test_all_sensors_share_one_device():
    entry = SimpleNamespace(entry_id="entry1", title="USD → RUB")
    coord = SimpleNamespace(currency="USD", data=USD)
    main = KursometrSensor(coord, entry)
    history = KursometrHistorySensor(coord, entry)
    forecast = KursometrForecastSensor(coord, entry)
    for sensor in (main, history, forecast):
        info = sensor.device_info
        assert info["identifiers"] == {(DOMAIN, "entry1")}
        assert info["name"] == "USD → RUB"
        assert info["manufacturer"] == "Банк России"
        assert info["model"] == "USD"
