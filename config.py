import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv(override=True)

APP_TITLE = "Business Lead Finder"
APP_SUBTITLE = "Local Business Discovery & Public Contact Finder"

# Google Places API (New) endpoints
PLACES_TEXT_SEARCH_URL = "https://places.googleapis.com/v1/places:searchText"
PLACES_NEARBY_SEARCH_URL = "https://places.googleapis.com/v1/places:searchNearby"
PLACES_DETAILS_BASE_URL = "https://places.googleapis.com/v1/places"

# Required FieldMasks (only request fields needed for the application)
SEARCH_FIELD_MASK = ",".join([
    "places.id",
    "places.displayName",
    "places.primaryTypeDisplayName",
    "places.formattedAddress",
    "places.location",
    "places.rating",
    "places.userRatingCount",
    "places.nationalPhoneNumber",
    "places.internationalPhoneNumber",
    "places.websiteUri",
    "places.googleMapsUri",
    "places.regularOpeningHours",
    "places.currentOpeningHours",
    "nextPageToken",
])

DETAILS_FIELD_MASK = ",".join([
    "id",
    "displayName",
    "primaryTypeDisplayName",
    "formattedAddress",
    "location",
    "rating",
    "userRatingCount",
    "nationalPhoneNumber",
    "internationalPhoneNumber",
    "websiteUri",
    "googleMapsUri",
    "regularOpeningHours",
    "currentOpeningHours",
])

# Business categories mapping to Google Places types / search terms
BUSINESS_CATEGORIES = [
    "Car Accessories Shops",
    "Mobile Shops",
    "Restaurants",
    "Dental Clinics",
    "Beauty Salons",
    "Bouquet",
    "Boutique",
    "Abacus",
    "Law Firms",
    "Cafe",
    "Hotels",
    "Real Estate Agencies",
    "Furniture Shops",
    "Electronics Shops",
    "Clothing Stores",
    "Custom business category",
]

CATEGORY_TO_INCLUDED_TYPE = {
    "Car Accessories Shops": "auto_parts_store",
    "Mobile Shops": "electronics_store",
    "Restaurants": "restaurant",
    "Dental Clinics": "dentist",
    "Beauty Salons": "beauty_salon",
    "Hotels": "lodging",
    "Real Estate Agencies": "real_estate_agency",
    "Furniture Shops": "furniture_store",
    "Electronics Shops": "electronics_store",
    "Clothing Stores": "clothing_store",
}

RADIUS_OPTIONS_KM = [1, 2, 5, 10, 25]

# Request timeouts and rate limiting
REQUEST_TIMEOUT_SECONDS = 15
EMAIL_CRAWL_TIMEOUT_SECONDS = 8
EMAIL_CRAWL_DELAY_SECONDS = 0.5
MAX_EMAIL_PAGES_PER_SITE = 4
USER_AGENT = "BusinessLeadFinder/1.0 (Local Desktop Research Tool)"


def get_api_key() -> str:
    """Retrieve Google Places API key from environment without exposing it."""
    load_dotenv(override=True)
    key = os.getenv("GOOGLE_PLACES_API_KEY", "").strip()
    return key


def is_api_key_configured() -> bool:
    """Check if a non-placeholder API key is configured."""
    key = get_api_key()
    return bool(key) and key != "YOUR_API_KEY_HERE"
