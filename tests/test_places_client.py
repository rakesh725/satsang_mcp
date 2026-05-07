"""Tests for PlacesClient parsing helpers using mocked HTTP responses."""

import pytest
import httpx
from unittest.mock import AsyncMock, patch, MagicMock

from satsang_mcp.models import CenterType
from satsang_mcp.places_client import (
    PlacesClient,
    _parse_center,
    _parse_opening_hours,
    _parse_reviews,
    _maps_url,
)


def _sample_place() -> dict:
    return {
        "id": "ChIJabc",
        "displayName": {"text": "Hare Krishna Temple"},
        "formattedAddress": "1030 N Dearborn St, Chicago, IL 60610",
        "location": {"latitude": 41.9020, "longitude": -87.6310},
        "types": ["hindu_temple", "place_of_worship"],
        "primaryType": "hindu_temple",
        "nationalPhoneNumber": "+1 312-787-5765",
        "websiteUri": "https://chicago.iskcon.com",
        "rating": 4.7,
        "userRatingCount": 890,
        "currentOpeningHours": {"openNow": True},
        "editorialSummary": {"text": "Vibrant ISKCON temple with daily programs."},
        "regularOpeningHours": {
            "weekdayDescriptions": [
                "Monday: 4:30 AM – 9:00 PM",
                "Tuesday: 4:30 AM – 9:00 PM",
                "Wednesday: 4:30 AM – 9:00 PM",
                "Thursday: 4:30 AM – 9:00 PM",
                "Friday: 4:30 AM – 9:30 PM",
                "Saturday: 4:30 AM – 9:30 PM",
                "Sunday: 4:30 AM – 10:00 PM",
            ]
        },
        "reviews": [
            {
                "authorAttribution": {"displayName": "Priya S"},
                "rating": 5,
                "text": {"text": "Wonderful place for spiritual growth."},
                "relativePublishTimeDescription": "2 weeks ago",
            }
        ],
    }


def test_parse_center_basic():
    place = _sample_place()
    center = _parse_center(place)
    assert center.place_id == "ChIJabc"
    assert center.name == "Hare Krishna Temple"
    assert center.rating == 4.7
    assert center.is_open_now is True
    assert center.website == "https://chicago.iskcon.com"
    assert center.summary == "Vibrant ISKCON temple with daily programs."


def test_parse_center_maps_url():
    place = _sample_place()
    center = _parse_center(place)
    assert center.google_maps_url == "https://www.google.com/maps/place/?q=place_id:ChIJabc"


def test_parse_opening_hours():
    place = _sample_place()
    hours = _parse_opening_hours(place)
    assert len(hours) == 7
    assert hours[0].day == "Monday"
    assert "4:30 AM" in hours[0].hours
    assert hours[6].day == "Sunday"


def test_parse_opening_hours_empty():
    hours = _parse_opening_hours({})
    assert hours == []


def test_parse_reviews():
    place = _sample_place()
    reviews = _parse_reviews(place)
    assert len(reviews) == 1
    assert reviews[0]["author"] == "Priya S"
    assert reviews[0]["rating"] == 5
    assert "spiritual" in reviews[0]["text"]


def test_parse_reviews_caps_at_five():
    place = _sample_place()
    place["reviews"] = [place["reviews"][0]] * 10
    reviews = _parse_reviews(place)
    assert len(reviews) == 5


def test_maps_url():
    url = _maps_url("ChIJtest")
    assert url == "https://www.google.com/maps/place/?q=place_id:ChIJtest"


@pytest.mark.asyncio
async def test_geocode_lat_lng_passthrough():
    client = PlacesClient("fake-key")
    lat, lng = await client.geocode("41.8781,-87.6298")
    assert lat == pytest.approx(41.8781)
    assert lng == pytest.approx(-87.6298)
    await client.aclose()


@pytest.mark.asyncio
async def test_geocode_address():
    geocode_response = {
        "status": "OK",
        "results": [
            {
                "geometry": {
                    "location": {"lat": 41.8781, "lng": -87.6298}
                }
            }
        ],
    }

    client = PlacesClient("fake-key")
    with patch.object(client._http, "get", new_callable=AsyncMock) as mock_get:
        mock_resp = MagicMock()
        mock_resp.json.return_value = geocode_response
        mock_resp.raise_for_status = MagicMock()
        mock_get.return_value = mock_resp

        lat, lng = await client.geocode("Chicago, IL")
        assert lat == pytest.approx(41.8781)
        assert lng == pytest.approx(-87.6298)

    await client.aclose()


@pytest.mark.asyncio
async def test_search_centers():
    places_response = {"places": [_sample_place()]}
    client = PlacesClient("fake-key")

    with patch.object(client._http, "post", new_callable=AsyncMock) as mock_post:
        mock_resp = MagicMock()
        mock_resp.json.return_value = places_response
        mock_resp.raise_for_status = MagicMock()
        mock_post.return_value = mock_resp

        results = await client.search_centers(
            lat=41.8781,
            lng=-87.6298,
            radius_meters=16093.0,
            center_type=CenterType.ISKCON,
            keyword=None,
            open_now=None,
            max_results=10,
        )

    assert len(results) == 1
    assert results[0].name == "Hare Krishna Temple"
    await client.aclose()


@pytest.mark.asyncio
async def test_get_place_details():
    client = PlacesClient("fake-key")

    with patch.object(client._http, "get", new_callable=AsyncMock) as mock_get:
        mock_resp = MagicMock()
        mock_resp.json.return_value = _sample_place()
        mock_resp.raise_for_status = MagicMock()
        mock_get.return_value = mock_resp

        detail = await client.get_place_details("ChIJabc")

    assert detail.name == "Hare Krishna Temple"
    assert len(detail.opening_hours) == 7
    assert len(detail.reviews) == 1
    await client.aclose()
