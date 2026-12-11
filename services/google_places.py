import time
from typing import Any
import requests

from config import (
    DETAILS_FIELD_MASK,
    PLACES_DETAILS_BASE_URL,
    PLACES_NEARBY_SEARCH_URL,
    PLACES_TEXT_SEARCH_URL,
    REQUEST_TIMEOUT_SECONDS,
    SEARCH_FIELD_MASK,
    get_api_key,
)
from utils.helpers import format_opening_hours
from utils.location import km_to_meters


class PlacesAPIError(Exception):
    """Custom exception for Google Places API errors."""


class GooglePlacesClient:
    """Client for Google Places API (New): Text Search, Nearby Search, and Place Details."""

    def __init__(self, api_key: str | None = None, session: requests.Session | None = None):
        self.api_key = (api_key if api_key is not None else get_api_key()).strip()
        self.session = session or requests.Session()

    def _validate_key(self) -> None:
        if not self.api_key or self.api_key == "YOUR_API_KEY_HERE":
            raise PlacesAPIError(
                "Google Places API key is missing or still set to the placeholder. "
                "Please add your valid key to the .env file as GOOGLE_PLACES_API_KEY."
            )

    def _headers(self, field_mask: str) -> dict[str, str]:
        return {
            "Content-Type": "application/json",
            "X-Goog-Api-Key": self.api_key,
            "X-Goog-FieldMask": field_mask,
        }

    def _handle_response(self, response: requests.Response) -> dict[str, Any]:
        if response.status_code == 200:
            return response.json()

        try:
            err_data = response.json().get("error", {})
            message = err_data.get("message", response.text)
            status = err_data.get("status", "")
        except Exception:
            message = response.text
            status = ""

        if response.status_code in (401, 403):
            raise PlacesAPIError(
                f"API authentication/permission error ({response.status_code}): {message}. "
                "Verify your Google Places API (New) key and ensure Places API (New) is enabled."
            )
        if response.status_code == 429 or status == "RESOURCE_EXHAUSTED":
            raise PlacesAPIError(
                "Google Places API rate limit or quota exceeded. Please wait and try again later."
            )
        if response.status_code == 400:
            raise PlacesAPIError(f"Invalid search request: {message}")

        raise PlacesAPIError(f"Google Places API error ({response.status_code}): {message}")

    def text_search(
        self,
        text_query: str,
        max_pages: int = 3,
        page_size: int = 20,
    ) -> dict[str, Any]:
        """
        Execute Text Search (New) with pagination support.
        Returns {"places": [...], "pages_fetched": int}.
        """
        self._validate_key()
        if not text_query or not text_query.strip():
            raise PlacesAPIError("Search query cannot be empty.")

        all_places: list[dict[str, Any]] = []
        page_token: str | None = None
        pages_fetched = 0

        for _ in range(max_pages):
            payload: dict[str, Any] = {
                "textQuery": text_query.strip(),
                "pageSize": min(max(page_size, 1), 20),
            }
            if page_token:
                payload["pageToken"] = page_token

            try:
                resp = self.session.post(
                    PLACES_TEXT_SEARCH_URL,
                    headers=self._headers(SEARCH_FIELD_MASK),
                    json=payload,
                    timeout=REQUEST_TIMEOUT_SECONDS,
                )
            except requests.RequestException as exc:
                raise PlacesAPIError(f"Network error contacting Google Places API: {exc}") from exc

            data = self._handle_response(resp)
            pages_fetched += 1
            raw_places = data.get("places", [])
            for raw in raw_places:
                all_places.append(self.parse_place(raw))

            page_token = data.get("nextPageToken")
            if not page_token:
                break
            time.sleep(0.3)

        return {"places": all_places, "pages_fetched": pages_fetched}

    def nearby_search(
        self,
        latitude: float,
        longitude: float,
        radius_km: float = 10.0,
        included_types: list[str] | None = None,
        max_result_count: int = 20,
    ) -> dict[str, Any]:
        """
        Execute Nearby Search (New) around a lat/lng coordinate.
        Returns {"places": [...], "pages_fetched": 1}.
        """
        self._validate_key()
        payload: dict[str, Any] = {
            "locationRestriction": {
                "circle": {
                    "center": {"latitude": latitude, "longitude": longitude},
                    "radius": km_to_meters(radius_km),
                }
            },
            "maxResultCount": min(max(max_result_count, 1), 20),
        }
        if included_types:
            payload["includedTypes"] = included_types

        try:
            resp = self.session.post(
                PLACES_NEARBY_SEARCH_URL,
                headers=self._headers(SEARCH_FIELD_MASK),
                json=payload,
                timeout=REQUEST_TIMEOUT_SECONDS,
            )
        except requests.RequestException as exc:
            raise PlacesAPIError(f"Network error contacting Google Places API: {exc}") from exc

        data = self._handle_response(resp)
        places = [self.parse_place(raw) for raw in data.get("places", [])]
        return {"places": places, "pages_fetched": 1}

    def get_place_details(self, place_id: str) -> dict[str, Any]:
        """Fetch Place Details (New) for a specific Place ID."""
        self._validate_key()
        if not place_id:
            raise PlacesAPIError("Place ID is required.")

        url = f"{PLACES_DETAILS_BASE_URL}/{place_id}"
        try:
            resp = self.session.get(
                url,
                headers=self._headers(DETAILS_FIELD_MASK),
                timeout=REQUEST_TIMEOUT_SECONDS,
            )
        except requests.RequestException as exc:
            raise PlacesAPIError(f"Network error contacting Google Places API: {exc}") from exc

        data = self._handle_response(resp)
        return self.parse_place(data)

    @staticmethod
    def parse_place(raw: dict[str, Any]) -> dict[str, Any]:
        """Normalize a Google Places API (New) place object into application fields."""
        display_name = raw.get("displayName", {})
        name = display_name.get("text") if isinstance(display_name, dict) else None

        primary_type = raw.get("primaryTypeDisplayName", {})
        category = primary_type.get("text") if isinstance(primary_type, dict) else None

        location = raw.get("location", {})
        lat = location.get("latitude")
        lng = location.get("longitude")

        hours_data = raw.get("currentOpeningHours") or raw.get("regularOpeningHours")
        open_time, close_time, open_status = format_opening_hours(hours_data)

        rating = raw.get("rating")
        reviews = raw.get("userRatingCount")

        return {
            "place_id": raw.get("id") or "Not Available",
            "name": name or "Not Available",
            "category": category or "Not Available",
            "phone": raw.get("nationalPhoneNumber") or "Not Available",
            "international_phone": raw.get("internationalPhoneNumber") or "Not Available",
            "address": raw.get("formattedAddress") or "Not Available",
            "rating": rating if rating is not None else "Not Available",
            "reviews": reviews if reviews is not None else "Not Available",
            "opening_time": open_time,
            "closing_time": close_time,
            "open_status": open_status,
            "website": raw.get("websiteUri") or "Not Available",
            "google_maps_url": raw.get("googleMapsUri") or "Not Available",
            "latitude": lat,
            "longitude": lng,
            # Email discovery fields (populated optionally later)
            "email": "Not Checked",
            "email_status": "Not Checked",
            "email_source_url": "Not Available",
            "source": "Google Places API (New)",
        }
