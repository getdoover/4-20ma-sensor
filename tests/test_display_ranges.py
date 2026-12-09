"""Optional display ranges: coloured gauge bands on the reading."""

import pytest

from sensor_4_20ma.app_config import Sensor420maConfig
from sensor_4_20ma.app_tags import Sensor420maTags
from sensor_4_20ma.app_ui import Sensor420maUI

BASE = {
    "ai_pin_number": 2,
    "input_name": "Water Level",
    "min_range": 0.0,
    "max_range": 20.0,
    "measurement_units": "m",
    "alarm": {"alarm_enabled": False},
}

BANDS = [
    {"label": "Low", "min_val": 0, "max_val": 1.3, "colour": "red"},
    {"label": "Normal", "min_val": 1.3, "max_val": 2.3, "colour": "green"},
    {"label": "High", "min_val": 2.3, "max_val": 3.5, "colour": "blue"},
]


def make_config(**overrides):
    config = Sensor420maConfig()
    config._inject_deployment_config({**BASE, **overrides})
    return config


async def reading(**overrides):
    """The reading element as published, after UI setup."""
    ui = Sensor420maUI(make_config(**overrides), Sensor420maTags, "4_20ma_sensor_1")
    await ui.setup()
    return ui.curr_val.to_dict()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "overrides", [{}, {"display_ranges": []}, {"display_ranges": None}]
)
async def test_no_ranges_leaves_a_plain_reading(overrides):
    element = await reading(**overrides)
    assert "form" not in element
    assert not element.get("ranges")


@pytest.mark.asyncio
async def test_ranges_draw_a_radial_gauge_by_default():
    element = await reading(display_ranges=BANDS)
    assert element["form"] == "radialGauge"
    assert [
        (r["label"], r["min"], r["max"], r["colour"]) for r in element["ranges"]
    ] == [
        ("Low", 0.0, 1.3, "red"),
        ("Normal", 1.3, 2.3, "green"),
        ("High", 2.3, 3.5, "blue"),
    ]


@pytest.mark.asyncio
async def test_gauge_type_can_be_linear():
    element = await reading(display_ranges=BANDS, gauge_type="Linear")
    assert element["form"] == "linearGauge"
    assert len(element["ranges"]) == 3


@pytest.mark.asyncio
async def test_gauge_type_alone_does_nothing():
    element = await reading(gauge_type="Linear")
    assert "form" not in element


def test_incomplete_rows_are_skipped():
    config = make_config(
        display_ranges=[
            {"label": "No ends"},
            {"label": "No top", "min_val": 1.0},
            {"label": "No width", "min_val": 2.0, "max_val": 2.0},
            {"label": "Kept", "min_val": 0, "max_val": 1},
        ]
    )
    assert config.gauge_ranges == [("Kept", 0.0, 1.0, "green")]


def test_bands_are_ordered_and_turned_the_right_way_round():
    config = make_config(
        display_ranges=[
            {"label": "B", "min_val": 5, "max_val": 2, "colour": "yellow"},
            {"min_val": 0, "max_val": 2},
        ]
    )
    assert config.gauge_ranges == [
        ("", 0.0, 2.0, "green"),
        ("B", 2.0, 5.0, "yellow"),
    ]


@pytest.mark.asyncio
async def test_a_blank_label_is_not_published():
    element = await reading(display_ranges=[{"min_val": 0, "max_val": 2}])
    assert element["form"] == "radialGauge"
    assert not element["ranges"][0].get("label")
