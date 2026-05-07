"""Google Places API v1 client used by the Satsang MCP server."""

from __future__ import annotations

import logging
from typing import Any, Optional
from urllib.parse import urlencode

import httpx

from .models import (
    CENTER_TYPE_QUERIES,
    CenterType,
    LatLng,
    OpenHoursDay,
    SatsangCenter,
    SatsangCenterDetail,
)

logger = logging.getLogger(__name__)

PLACES_BASE = "https://places.googleapis.com/v1"
GEOCODE_URL = "https://maps.googleapis.com/maps/api/geocode/json"

# Fields requested for list results — keeps response size small.
SEARCH_FIELD_MASK = ",".join([
    "places.id",
    "places.displayName",
    "places.formattedAddress",
    "places.shortFormattedAddress",
    "places.location",
    "places.types",
    "places.primaryType",
    "places.nationalPhoneNumber",
    "places.websiteUri",
    "places.rating",
    "places.userRatingCount",
    "places.currentOpeningHours.openNow",
    "places.editorialSummary",
])

# Fields requested for a single place detail call.
DETAIL_FIELD_MASK = ",".join([
    "id",
    "displayName",
    "formattedAddress",
    "location",
    "types",
    "primaryType",
    "nationalPhoneNumber",
    "websiteUri",
    "rating",
    "userRatingCount",
    "currentOpeningHours",
    "regularOpeningHours",
    "editorialSummary",
    "reviews",
    "photos",
])

_DAY_NAMES = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]


def _maps_url(place_id: str) -> str:
    return f"https://www.google.com/maps/place/?q=place_id:{place_id}"


def _parse_center(place: dict[str, Any]) -> SatsangCenter:
    loc = place.get("location", {})
    open_info = place.get("currentOpeningHours", {})
    summary = place.get("editorialSummary", {})

    return SatsangCenter(
        place_id=place.get("id", ""),
        name=place.get("displayName", {}).get("text", "Unknown"),
        address=place.get("formattedAddress") or place.get("shortFormattedAddress", ""),
        location=LatLng(
            latitude=loc.get("latitude", 0.0),
            longitude=loc.get("longitude", 0.0),
        ),
        phone=place.get("nationalPhoneNumber"),
        website=place.get("websiteUri"),
        rating=place.get("rating"),
        total_ratings=place.get("userRatingCount"),
        types=place.get("types", []),
        primary_type=place.get("primaryType"),
        is_open_now=open_info.get("openNow"),
        summary=summary.get("text") if summary else None,
        google_maps_url=_maps_url(place.get("id", "")),
    )


def _parse_opening_hours(place: dict[str, Any]) -> list[OpenHoursDay]:
    hours_data = place.get("regularOpeningHours") or place.get("currentOpeningHours", {})
    weekday_text: list[str] = hours_data.get("weekdayDescriptions", [])
    if not weekday_text:
        return []
    # weekdayDescriptions starts from Monday (index 0 = Monday in the API)
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    result = []
    for i, text in enumerate(weekday_text):
        day = days[i] if i < len(days) else f"Day {i}"
        # The API returns e.g. "Monday: 9:00 AM – 5:00 PM"
        hours_part = text.split(": ", 1)[-1] if ": " in text else text
        result.append(OpenHoursDay(day=day, hours=hours_part))
    return result


def _parse_reviews(place: dict[str, Any]) -> list[dict]:
    reviews = []
    for r in place.get("reviews", [])[:5]:  # cap at 5
        reviews.append({
            "author": r.get("authorAttribution", {}).get("displayName", "Anonymous"),
            "rating": r.get("rating"),
            "text": r.get("text", {}).get("text", ""),
            "relative_time": r.get("relativePublishTimeDescription", ""),
        })
    return reviews


def _parse_photos(place: dict[str, Any]) -> list[str]:
    return [p.get("name", "") for p in place.get("photos", [])[:5]]


class PlacesClient:
    """Async wrapper around Google Places API v1 and Geocoding API."""

    def __init__(self, api_key: str) -> None:
        self._api_key = api_key
        self._http = httpx.AsyncClient(timeout=15.0)

    async def aclose(self) -> None:
        await self._http.aclose()

    async def geocode(self, location_str: str) -> tuple[float, float]:
        """Convert a human-readable location to (lat, lng). Raises ValueError on failure."""
        # Fast path: already "lat,lng"
        parts = location_str.strip().split(",")
        if len(parts) == 2:
            try:
                return float(parts[0].strip()), float(parts[1].strip())
            except ValueError:
                pass

        params = {"address": location_str, "key": self._api_key}
        resp = await self._http.get(GEOCODE_URL, params=params)
        resp.raise_for_status()
        data = resp.json()

        if data.get("status") != "OK" or not data.get("results"):
            raise ValueError(
                f"Could not geocode location '{location_str}': {data.get('status', 'unknown error')}"
            )

        loc = data["results"][0]["geometry"]["location"]
        return loc["lat"], loc["lng"]

    async def search_centers(
        self,
        lat: float,
        lng: float,
        radius_meters: float,
        center_type: CenterType,
        keyword: Optional[str],
        open_now: Optional[bool],
        max_results: int,
    ) -> list[SatsangCenter]:
        """Search for satsang centers and return a deduplicated list."""
        base_query = CENTER_TYPE_QUERIES[center_type]
        text_query = f"{base_query} {keyword}".strip() if keyword else base_query

        payload: dict[str, Any] = {
            "textQuery": text_query,
            "maxResultCount": min(max_results, 20),
            "locationBias": {
                "circle": {
                    "center": {"latitude": lat, "longitude": lng},
                    "radius": radius_meters,
                }
            },
        }
        if open_now is True:
            payload["openNow"] = True

        headers = {
            "X-Goog-Api-Key": self._api_key,
            "X-Goog-FieldMask": SEARCH_FIELD_MASK,
            "Content-Type": "application/json",
        }

        resp = await self._http.post(
            f"{PLACES_BASE}/places:searchText",
            json=payload,
            headers=headers,
        )
        resp.raise_for_status()
        data = resp.json()

        centers = [_parse_center(p) for p in data.get("places", [])]
        logger.info("Places API returned %d results for query '%s'", len(centers), text_query)
        return centers

    async def get_place_details(self, place_id: str) -> SatsangCenterDetail:
        """Fetch full details for a single place by its Google Place ID."""
        headers = {
            "X-Goog-Api-Key": self._api_key,
            "X-Goog-FieldMask": DETAIL_FIELD_MASK,
        }

        resp = await self._http.get(
            f"{PLACES_BASE}/places/{place_id}",
            headers=headers,
        )
        resp.raise_for_status()
        place = resp.json()

        base = _parse_center(place)
        return SatsangCenterDetail(
            **base.model_dump(),
            opening_hours=_parse_opening_hours(place),
            reviews=_parse_reviews(place),
            photo_references=_parse_photos(place),
        )
