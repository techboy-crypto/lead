from unittest.mock import MagicMock
import pytest

from services.google_places import GooglePlacesClient, PlacesAPIError
from utils.location import build_search_query
from utils.validators import extract_emails_from_text, is_safe_public_url


def test_build_search_query():
    assert (
        build_search_query("Kolkata, West Bengal, India", "Car Accessories Shops", "")
        == "Car Accessories Shops in Kolkata, West Bengal, India"
    )
    assert (
        build_search_query("Mumbai", "Custom business category", "Pet Grooming")
        == "Pet Grooming in Mumbai"
    )


def test_ssrf_protection_blocks_private_and_metadata():
    assert is_safe_public_url("http://localhost:8000")[0] is False
    assert is_safe_public_url("http://127.0.0.1/admin")[0] is False
    assert is_safe_public_url("http://169.254.169.254/latest/meta-data/")[0] is False
    assert is_safe_public_url("ftp://example.com")[0] is False


def test_extract_emails_from_text():
    text = "Contact us at info@example.com or support@example.com. Ignore logo@2x.png."
    emails = extract_emails_from_text(text)
    assert emails == ["info@example.com", "support@example.com"]


def test_google_places_missing_key_raises():
    client = GooglePlacesClient(api_key="YOUR_API_KEY_HERE")
    with pytest.raises(PlacesAPIError):
        client.text_search("Car Accessories Shops in Kolkata")


def test_google_places_text_search_mock():
    mock_session = MagicMock()
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "places": [
            {
                "id": "ChIJ123",
                "displayName": {"text": "Apex Car Accessories"},
                "primaryTypeDisplayName": {"text": "Auto Parts Store"},
                "formattedAddress": "123 Park St, Kolkata",
                "location": {"latitude": 22.55, "longitude": 88.35},
                "rating": 4.5,
                "userRatingCount": 42,
                "nationalPhoneNumber": "033 1234 5678",
                "websiteUri": "https://example.com",
                "googleMapsUri": "https://maps.google.com/?cid=123",
            }
        ]
    }
    mock_session.post.return_value = mock_resp

    client = GooglePlacesClient(api_key="test-key-123", session=mock_session)
    result = client.text_search("Car Accessories Shops in Kolkata")

    assert result["pages_fetched"] == 1
    assert len(result["places"]) == 1
    place = result["places"][0]
    assert place["name"] == "Apex Car Accessories"
    assert place["phone"] == "033 1234 5678"
    assert place["rating"] == 4.5
    assert place["email"] == "Not Checked"
