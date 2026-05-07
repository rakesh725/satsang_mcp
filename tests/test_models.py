"""Unit tests for models and places_client helpers (no API calls required)."""

import json
import pytest

from satsang_mcp.models import (
    CENTER_TYPE_LABELS,
    CENTER_TYPE_QUERIES,
    CenterType,
    LatLng,
    OpenHoursDay,
    SatsangCenter,
    SatsangCenterDetail,
)


def test_all_center_types_have_query():
    for ct in CenterType:
        assert ct in CENTER_TYPE_QUERIES, f"Missing query for {ct}"
        assert CENTER_TYPE_QUERIES[ct].strip()


def test_all_center_types_have_label():
    for ct in CenterType:
        assert ct in CENTER_TYPE_LABELS, f"Missing label for {ct}"
        assert CENTER_TYPE_LABELS[ct].strip()


def test_satsang_center_serializes():
    center = SatsangCenter(
        place_id="ChIJtest123",
        name="Test Mandir",
        address="123 Main St, Chicago, IL",
        location=LatLng(latitude=41.8781, longitude=-87.6298),
        rating=4.5,
        total_ratings=100,
        google_maps_url="https://www.google.com/maps/place/?q=place_id:ChIJtest123",
    )
    data = center.model_dump()
    assert data["place_id"] == "ChIJtest123"
    assert data["location"]["latitude"] == 41.8781
    assert data["rating"] == 4.5


def test_satsang_center_detail_inherits():
    detail = SatsangCenterDetail(
        place_id="ChIJtest456",
        name="ISKCON Temple",
        address="456 Temple Rd",
        location=LatLng(latitude=37.7749, longitude=-122.4194),
        google_maps_url="https://www.google.com/maps/place/?q=place_id:ChIJtest456",
        opening_hours=[OpenHoursDay(day="Monday", hours="9:00 AM – 8:00 PM")],
        reviews=[{"author": "Hari", "rating": 5, "text": "Beautiful temple!", "relative_time": "a week ago"}],
    )
    assert detail.name == "ISKCON Temple"
    assert detail.opening_hours[0].day == "Monday"
    assert len(detail.reviews) == 1


def test_center_type_enum_values():
    assert CenterType("iskcon") == CenterType.ISKCON
    assert CenterType("all") == CenterType.ALL
    with pytest.raises(ValueError):
        CenterType("invalid_type")
