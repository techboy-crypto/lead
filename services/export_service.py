from io import BytesIO
import pandas as pd

from utils.helpers import current_utc_iso


def build_export_dataframe(results: list[dict]) -> pd.DataFrame:
    """
    Build a compliant DataFrame for export.
    Includes independently sourced public contact info (website, discovered email,
    source URL, collection date) and Google Maps attribution/listing link,
    without exporting restricted Google Places database fields as an unrestricted lead DB.
    """
    collected_at = current_utc_iso()
    rows = []
    for item in results:
        rows.append({
            "Business Name": item.get("name", "Not Available"),
            "Category": item.get("category", "Not Available"),
            "Website": item.get("website", "Not Available"),
            "Discovered Email": item.get("email", "Not Checked"),
            "Email Verification Status": item.get("email_status", "Not Checked"),
            "Email Source URL": item.get("email_source_url", "Not Available"),
            "Google Maps URL": item.get("google_maps_url", "Not Available"),
            "Collection Date (UTC)": collected_at,
            "Attribution": "Google Places API (New) & Public Website Discovery",
        })
    return pd.DataFrame(rows)


def to_csv_bytes(results: list[dict]) -> bytes:
    """Export eligible results to UTF-8 CSV bytes."""
    df = build_export_dataframe(results)
    return df.to_csv(index=False).encode("utf-8-sig")


def to_excel_bytes(results: list[dict]) -> bytes:
    """Export eligible results to Excel (.xlsx) bytes using OpenPyXL."""
    df = build_export_dataframe(results)
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Business Contacts")
    return output.getvalue()
