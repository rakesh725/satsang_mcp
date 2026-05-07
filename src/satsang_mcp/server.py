"""Satsang MCP Server — exposes tools for discovering satsang centers via Google Places."""

from __future__ import annotations

import json
import logging
import os
from typing import Optional

from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

from .models import CENTER_TYPE_LABELS, CenterType
from .places_client import PlacesClient

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

mcp = FastMCP(
    "Satsang Center Finder",
    instructions=(
        "Use this server to discover satsang centers — Hindu temples, mandirs, yoga ashrams, "
        "and centers run by Indian spiritual organizations — near any location. "
        "Start with search_satsang_centers, then call get_center_details for richer info on a specific place."
    ),
)

_client: Optional[PlacesClient] = None


def _get_client() -> PlacesClient:
    global _client
    if _client is None:
        api_key = os.environ.get("GOOGLE_PLACES_API_KEY", "")
        if not api_key:
            raise RuntimeError(
                "GOOGLE_PLACES_API_KEY environment variable is not set. "
                "See README for setup instructions."
            )
        _client = PlacesClient(api_key)
    return _client


@mcp.tool()
async def search_satsang_centers(
    location: str,
    radius_miles: float = 10.0,
    center_type: str = "all",
    open_now: Optional[bool] = None,
    keyword: Optional[str] = None,
    max_results: int = 10,
) -> str:
    """Find satsang centers near a location using Google Places.

    Args:
        location: Address, city/state, zip code, or "lat,lng" coordinates.
                  Examples: "Chicago, IL", "94102", "37.7749,-122.4194"
        radius_miles: Search radius in miles (default 10, max 50).
        center_type: Category filter. One of: all, hindu_temple, iskcon, swaminarayan,
                     yoga_ashram, vedanta, chinmaya, art_of_living, sai_baba, jain.
        open_now: If true, return only centers that are currently open.
        keyword: Optional extra keyword to narrow results — e.g. a guru name ("Swami Vivekananda"),
                 organization ("Divine Life Society"), or feature ("meditation classes").
        max_results: Maximum number of results to return (1–20, default 10).

    Returns:
        JSON string with a list of matching satsang centers and their details.
    """
    # Validate center_type
    try:
        ct = CenterType(center_type)
    except ValueError:
        valid = ", ".join(t.value for t in CenterType)
        return json.dumps({"error": f"Invalid center_type '{center_type}'. Valid values: {valid}"})

    # Validate radius
    radius_miles = max(0.5, min(radius_miles, 50.0))
    radius_meters = radius_miles * 1609.344

    # Validate max_results
    max_results = max(1, min(max_results, 20))

    client = _get_client()

    try:
        lat, lng = await client.geocode(location)
    except ValueError as e:
        return json.dumps({"error": str(e)})
    except Exception as e:
        logger.exception("Geocoding failed")
        return json.dumps({"error": f"Geocoding error: {e}"})

    try:
        centers = await client.search_centers(
            lat=lat,
            lng=lng,
            radius_meters=radius_meters,
            center_type=ct,
            keyword=keyword,
            open_now=open_now,
            max_results=max_results,
        )
    except Exception as e:
        logger.exception("Places search failed")
        return json.dumps({"error": f"Places API error: {e}"})

    result = {
        "query": {
            "location": location,
            "resolved_coordinates": {"latitude": lat, "longitude": lng},
            "radius_miles": radius_miles,
            "center_type": ct.value,
            "center_type_label": CENTER_TYPE_LABELS[ct],
            "keyword": keyword,
            "open_now_filter": open_now,
        },
        "total_found": len(centers),
        "centers": [c.model_dump() for c in centers],
    }

    return json.dumps(result, indent=2)


@mcp.tool()
async def get_center_details(place_id: str) -> str:
    """Get full details for a specific satsang center by its Google Place ID.

    Args:
        place_id: The Google Place ID returned by search_satsang_centers
                  (found in each center's 'place_id' field).

    Returns:
        JSON string with complete details including opening hours, reviews, and photos.
    """
    if not place_id or not place_id.strip():
        return json.dumps({"error": "place_id must not be empty."})

    client = _get_client()

    try:
        detail = await client.get_place_details(place_id.strip())
    except Exception as e:
        logger.exception("get_place_details failed for place_id=%s", place_id)
        return json.dumps({"error": f"Could not retrieve details: {e}"})

    return json.dumps(detail.model_dump(), indent=2)


@mcp.tool()
async def list_center_types() -> str:
    """Return all supported satsang center category types and their descriptions.

    Use the 'value' field as the center_type argument in search_satsang_centers.

    Returns:
        JSON list of supported center types with labels and example organizations.
    """
    examples: dict[str, str] = {
        CenterType.ALL: "Any Hindu temple, mandir, yoga ashram, or spiritual center",
        CenterType.HINDU_TEMPLE: "Generic Hindu temples and mandirs of any tradition",
        CenterType.ISKCON: "ISKCON temples and Hare Krishna centers",
        CenterType.SWAMINARAYAN: "BAPS Swaminarayan temples and Bochasanwasi centers",
        CenterType.YOGA_ASHRAM: "Yoga studios, ashrams, and meditation centers with Hindu roots",
        CenterType.VEDANTA: "Vedanta Society and Ramakrishna Mission centers",
        CenterType.CHINMAYA: "Chinmaya Mission satsang centers",
        CenterType.ART_OF_LIVING: "Sri Sri Ravi Shankar's Art of Living centers",
        CenterType.SAI_BABA: "Shirdi Sai Baba temples and Sathya Sai centers",
        CenterType.JAIN: "Jain temples and Jain centers (Digambara, Shvetambara, etc.)",
    }

    types = [
        {
            "value": ct.value,
            "label": CENTER_TYPE_LABELS[ct],
            "description": examples[ct],
        }
        for ct in CenterType
    ]

    return json.dumps({"center_types": types}, indent=2)


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
