import folium
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

from config import (
    APP_SUBTITLE,
    APP_TITLE,
    BUSINESS_CATEGORIES,
    RADIUS_OPTIONS_KM,
    is_api_key_configured,
)
from services.email_finder import discover_email_for_website
from services.export_service import to_csv_bytes, to_excel_bytes
from services.google_places import GooglePlacesClient, PlacesAPIError
from utils.location import build_search_query

st.set_page_config(
    page_title=APP_TITLE,
    page_icon="📍",
    layout="wide",
)

# Custom CSS: White background, dark navy headings, blue accent
st.markdown(
    """
    <style>
        .stApp {
            background-color: #FFFFFF;
        }
        h1, h2, h3, .navy-heading {
            color: #0F2942 !important;
        }
        .stButton > button[kind="primary"] {
            background-color: #2563EB;
            border-color: #2563EB;
            color: #FFFFFF;
        }
        .stButton > button[kind="primary"]:hover {
            background-color: #1D4ED8;
            border-color: #1D4ED8;
        }
        .subtitle-text {
            color: #475569;
            font-size: 1rem;
            margin-top: -0.5rem;
            margin-bottom: 1.5rem;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

# Initialize session state
if "search_results" not in st.session_state:
    st.session_state.search_results = []
if "search_meta" not in st.session_state:
    st.session_state.search_meta = {}

st.title(APP_TITLE)
st.markdown(f'<p class="subtitle-text">{APP_SUBTITLE}</p>', unsafe_allow_html=True)

tab_search, tab_results, tab_settings = st.tabs(
    ["Business Search", "Search Results", "Settings"]
)

# ---------------------------------------------------------------------------
# 1. BUSINESS SEARCH
# ---------------------------------------------------------------------------
with tab_search:
    st.subheader("Find Local Businesses")

    if not is_api_key_configured():
        st.warning(
            "Google Places API key is not configured yet. "
            "Please add your key to the `.env` file (`GOOGLE_PLACES_API_KEY=...`) "
            "and check the **Settings** tab."
        )

    with st.form("business_search_form"):
        col1, col2 = st.columns(2)
        with col1:
            location_input = st.text_input(
                "Location (City, Area, PIN code, or Full Address)",
                placeholder="e.g., Kolkata, West Bengal, India",
            )
            category_input = st.selectbox(
                "Business Category",
                options=BUSINESS_CATEGORIES,
                index=0,
            )
            custom_category = ""
            if category_input == "Custom business category":
                custom_category = st.text_input(
                    "Custom Category Name",
                    placeholder="e.g., Pet Grooming",
                )

        with col2:
            keyword_input = st.text_input(
                "Search Keyword (Optional)",
                placeholder="e.g., seat covers, 24 hours, wholesale",
            )
            radius_km = st.selectbox(
                "Search Radius",
                options=RADIUS_OPTIONS_KM,
                index=3,  # Default 10 km
                format_func=lambda x: f"{x} km",
            )

        submitted = st.form_submit_button("Find Businesses", type="primary")

    if submitted:
        effective_category = (
            custom_category.strip()
            if category_input == "Custom business category"
            else category_input
        )

        if not location_input.strip():
            st.error("Please enter a location (city, area, PIN code, or address).")
        elif category_input == "Custom business category" and not effective_category:
            st.error("Please enter a custom business category.")
        else:
            query = build_search_query(location_input, effective_category, keyword_input)
            with st.spinner(f"Searching Google Places for: '{query}'..."):
                try:
                    client = GooglePlacesClient()
                    response = client.text_search(text_query=query, max_pages=3)
                    places = response["places"]
                    st.session_state.search_results = places
                    st.session_state.search_meta = {
                        "query": query,
                        "location": location_input.strip(),
                        "category": effective_category,
                        "radius_km": radius_km,
                        "pages_fetched": response["pages_fetched"],
                        "total_found": len(places),
                    }
                    if places:
                        st.success(
                            f"Discovered **{len(places)}** businesses across "
                            f"**{response['pages_fetched']}** API page(s). "
                            "Switch to the **Search Results** tab to view, filter, map, and export."
                        )
                    else:
                        st.info(
                            "No businesses were found for this query. "
                            "Try a broader location, category, or keyword."
                        )
                except PlacesAPIError as exc:
                    st.error(str(exc))
                except Exception as exc:
                    st.error(f"Unexpected error during search: {exc}")

# ---------------------------------------------------------------------------
# 2. SEARCH RESULTS
# ---------------------------------------------------------------------------
with tab_results:
    results = st.session_state.search_results
    meta = st.session_state.search_meta

    if not results:
        st.info("No search results yet. Run a search in the **Business Search** tab.")
    else:
        st.subheader("Discovered Businesses")
        st.caption(
            f"Query: **{meta.get('query', '')}** | "
            f"Target Radius: **{meta.get('radius_km', '')} km** | "
            f"Total Discovered: **{len(results)}**"
        )

        # Optional Email Discovery
        websites_count = sum(
            1 for r in results if r.get("website") and r.get("website") != "Not Available"
        )
        col_email_btn, col_email_info = st.columns([1, 2])
        with col_email_btn:
            run_email_discovery = st.button(
                f"Discover Public Emails ({websites_count} websites)",
                disabled=(websites_count == 0),
            )
        with col_email_info:
            st.caption(
                "Visits publicly accessible business websites (respecting robots.txt & SSRF rules) "
                "to find published contact emails. All discovered emails are marked Unverified."
            )

        if run_email_discovery:
            progress = st.progress(0, text="Starting public email discovery...")
            total = len(results)
            for idx, biz in enumerate(results):
                website = biz.get("website", "Not Available")
                if website != "Not Available" and biz.get("email_status") == "Not Checked":
                    email_info = discover_email_for_website(website)
                    biz["email"] = email_info["email"]
                    biz["email_status"] = email_info["email_status"]
                    biz["email_source_url"] = email_info["email_source_url"]
                progress.progress((idx + 1) / total, text=f"Checked {idx + 1}/{total} businesses...")
            progress.empty()
            st.success("Public email discovery completed.")

        st.divider()

        # Filters & Search within results
        f_col1, f_col2, f_col3, f_col4, f_col5 = st.columns([2, 1, 1, 1, 1])
        with f_col1:
            text_filter = st.text_input("Search within results", placeholder="Name, address, phone...")
        with f_col2:
            sort_by_rating = st.checkbox("Sort by rating (high → low)", value=False)
        with f_col3:
            only_phone = st.checkbox("Has phone", value=False)
        with f_col4:
            only_website = st.checkbox("Has website", value=False)
        with f_col5:
            only_email = st.checkbox("Has public email", value=False)

        filtered = list(results)
        if text_filter.strip():
            q = text_filter.strip().lower()
            filtered = [
                r for r in filtered
                if q in str(r.get("name", "")).lower()
                or q in str(r.get("address", "")).lower()
                or q in str(r.get("phone", "")).lower()
                or q in str(r.get("category", "")).lower()
            ]
        if only_phone:
            filtered = [r for r in filtered if r.get("phone") != "Not Available"]
        if only_website:
            filtered = [r for r in filtered if r.get("website") != "Not Available"]
        if only_email:
            filtered = [
                r for r in filtered
                if r.get("email") not in ("Not Available", "Not Checked", None, "")
            ]
        if sort_by_rating:
            filtered = sorted(
                filtered,
                key=lambda r: float(r["rating"]) if isinstance(r.get("rating"), (int, float)) else -1.0,
                reverse=True,
            )

        st.write(f"Showing **{len(filtered)}** of **{len(results)}** businesses")

        # Build Display Table
        table_rows = []
        for r in filtered:
            table_rows.append({
                "Business Name": r.get("name", "Not Available"),
                "Category": r.get("category", "Not Available"),
                "Phone": r.get("phone", "Not Available"),
                "Email": r.get("email", "Not Checked"),
                "Email Status": r.get("email_status", "Not Checked"),
                "Website": r.get("website", "Not Available"),
                "Address": r.get("address", "Not Available"),
                "Rating": r.get("rating", "Not Available"),
                "Reviews": r.get("reviews", "Not Available"),
                "Opening Time": r.get("opening_time", "Not Available"),
                "Closing Time": r.get("closing_time", "Not Available"),
                "Open/Closed": r.get("open_status", "Not Available"),
                "Source": r.get("source", "Google Places API (New)"),
            })

        df_display = pd.DataFrame(table_rows)
        st.dataframe(
            df_display,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Website": st.column_config.LinkColumn(
                    "Website",
                    help="Click to open business website in a new tab",
                    display_text="Open Website",
                ),
            },
        )

        # Export Buttons
        st.subheader("Export Eligible Contact Records")
        st.caption(
            "Exports include business names, websites, independently discovered public emails, "
            "source URLs, Google Maps listing links, and collection timestamps."
        )
        exp_col1, exp_col2, _ = st.columns([1, 1, 4])
        with exp_col1:
            st.download_button(
                label="Export CSV",
                data=to_csv_bytes(filtered),
                file_name="business_contacts.csv",
                mime="text/csv",
                disabled=(len(filtered) == 0),
            )
        with exp_col2:
            st.download_button(
                label="Export Excel",
                data=to_excel_bytes(filtered),
                file_name="business_contacts.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                disabled=(len(filtered) == 0),
            )

        # Interactive Map View (OpenStreetMap via Folium)
        st.subheader("Map View")
        mappable = [
            r for r in filtered
            if isinstance(r.get("latitude"), (int, float))
            and isinstance(r.get("longitude"), (int, float))
        ]
        if mappable:
            center_lat = sum(r["latitude"] for r in mappable) / len(mappable)
            center_lng = sum(r["longitude"] for r in mappable) / len(mappable)
            m = folium.Map(
                location=[center_lat, center_lng],
                zoom_start=12,
                tiles="OpenStreetMap",
            )
            for r in mappable:
                popup_html = (
                    f"<b>{r.get('name', 'Not Available')}</b><br>"
                    f"{r.get('category', '')}<br>"
                    f"Phone: {r.get('phone', 'Not Available')}<br>"
                    f"Rating: {r.get('rating', 'Not Available')}"
                )
                folium.Marker(
                    location=[r["latitude"], r["longitude"]],
                    popup=folium.Popup(popup_html, max_width=250),
                    tooltip=r.get("name", "Business"),
                    icon=folium.Icon(color="blue", icon="info-sign"),
                ).add_to(m)

            st_folium(m, width=None, height=450, returned_objects=[])
        else:
            st.info("No geographic coordinates available to display on the map.")

# ---------------------------------------------------------------------------
# 3. SETTINGS
# ---------------------------------------------------------------------------
with tab_settings:
    st.subheader("Application Settings & Configuration")

    if is_api_key_configured():
        st.success("Google Places API Key: **Configured** (loaded securely from `.env`)")
    else:
        st.error("Google Places API Key: **Not Configured or Placeholder**")

    st.markdown(
        """
        ### How to Configure Your API Key
        1. Open the `.env` file in the project root directory.
        2. Replace `YOUR_API_KEY_HERE` with your actual Google Places API (New) key:
           ```env
           GOOGLE_PLACES_API_KEY=your_actual_api_key
           ```
        3. Save the file and refresh this page.

        > **Security Note:** Your API key is never displayed in the UI, never hardcoded,
        > and `.env` is excluded from Git via `.gitignore`.

        ### Data & Privacy Compliance
        - Business discovery uses **Google Places API (New)** with minimal required FieldMasks.
        - Missing fields are shown as `Not Available` and are never fabricated.
        - Optional email discovery only visits publicly accessible pages, respects `robots.txt`,
          blocks private/localhost/metadata IPs (SSRF protection), and marks found emails as **Unverified**.
        """
    )
