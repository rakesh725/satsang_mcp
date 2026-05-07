"""Pydantic models for the Satsang MCP server."""

from __future__ import annotations

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class CenterType(str, Enum):
    """Supported satsang center categories."""

    ALL = "all"
    HINDU_TEMPLE = "hindu_temple"
    ISKCON = "iskcon"
    SWAMINARAYAN = "swaminarayan"
    YOGA_ASHRAM = "yoga_ashram"
    VEDANTA = "vedanta"
    CHINMAYA = "chinmaya"
    ART_OF_LIVING = "art_of_living"
    SAI_BABA = "sai_baba"
    JAIN = "jain"


# Maps each CenterType to search keywords sent to Google Places Text Search.
# The OR operator broadens coverage across naming conventions.
CENTER_TYPE_QUERIES: dict[CenterType, str] = {
    CenterType.ALL: "satsang center OR Hindu temple OR mandir OR yoga ashram OR Indian spiritual center",
    CenterType.HINDU_TEMPLE: "Hindu temple OR mandir OR Hindu mandir",
    CenterType.ISKCON: "ISKCON OR Hare Krishna temple OR ISKCON temple",
    CenterType.SWAMINARAYAN: "Swaminarayan temple OR BAPS Swaminarayan OR Bochasanwasi temple",
    CenterType.YOGA_ASHRAM: "yoga ashram OR yoga center OR Hindu yoga studio OR meditation ashram",
    CenterType.VEDANTA: "Vedanta Society OR Ramakrishna Mission OR Ramakrishna temple",
    CenterType.CHINMAYA: "Chinmaya Mission OR Chinmaya center",
    CenterType.ART_OF_LIVING: "Art of Living center OR Sri Sri Ravi Shankar center",
    CenterType.SAI_BABA: "Sai Baba temple OR Shirdi Sai Baba mandir OR Sai center",
    CenterType.JAIN: "Jain temple OR Jain mandir OR Jain center",
}

CENTER_TYPE_LABELS: dict[CenterType, str] = {
    CenterType.ALL: "All Satsang Centers",
    CenterType.HINDU_TEMPLE: "Hindu Temples & Mandirs",
    CenterType.ISKCON: "ISKCON / Hare Krishna Temples",
    CenterType.SWAMINARAYAN: "Swaminarayan / BAPS Temples",
    CenterType.YOGA_ASHRAM: "Yoga Centers & Ashrams",
    CenterType.VEDANTA: "Vedanta Society / Ramakrishna Mission",
    CenterType.CHINMAYA: "Chinmaya Mission Centers",
    CenterType.ART_OF_LIVING: "Art of Living Centers",
    CenterType.SAI_BABA: "Sai Baba Temples",
    CenterType.JAIN: "Jain Temples",
}


class LatLng(BaseModel):
    latitude: float
    longitude: float


class OpenHoursDay(BaseModel):
    day: str
    hours: str


class SatsangCenter(BaseModel):
    """A single satsang center returned by the search."""

    place_id: str = Field(description="Google Place ID — use with get_center_details for full info")
    name: str
    address: str
    location: LatLng
    phone: Optional[str] = None
    website: Optional[str] = None
    rating: Optional[float] = None
    total_ratings: Optional[int] = None
    types: list[str] = Field(default_factory=list)
    primary_type: Optional[str] = None
    is_open_now: Optional[bool] = None
    summary: Optional[str] = None
    google_maps_url: str = Field(description="Direct Google Maps link")


class SatsangCenterDetail(SatsangCenter):
    """Extended details for a single center, including full hours and reviews."""

    opening_hours: list[OpenHoursDay] = Field(default_factory=list)
    reviews: list[dict] = Field(default_factory=list)
    photo_references: list[str] = Field(default_factory=list)
