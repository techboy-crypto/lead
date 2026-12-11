from datetime import datetime, timezone


def format_opening_hours(opening_hours: dict | None) -> tuple[str, str, str]:
    """
    Extract today's opening time, closing time, and current open/closed status
    from Google Places API (New) regularOpeningHours / currentOpeningHours.
    Returns (opening_time, closing_time, open_status).
    """
    if not opening_hours or not isinstance(opening_hours, dict):
        return "Not Available", "Not Available", "Not Available"

    open_now = opening_hours.get("openNow")
    if open_now is True:
        status = "Open"
    elif open_now is False:
        status = "Closed"
    else:
        status = "Not Available"

    # Try to parse today's weekday description or periods
    periods = opening_hours.get("periods", [])
    if periods:
        # Google Places (New) day: 0=Sunday .. 6=Saturday
        # Python weekday(): 0=Monday .. 6=Sunday -> convert to Google day
        py_weekday = datetime.now().weekday()
        google_day = (py_weekday + 1) % 7

        for period in periods:
            open_info = period.get("open", {})
            close_info = period.get("close", {})
            if open_info.get("day") == google_day:
                open_time = _format_time_obj(open_info)
                close_time = _format_time_obj(close_info) if close_info else "24 Hours"
                return open_time, close_time, status

        # If 24/7 (single period with day 0, hour 0, minute 0, no close)
        if len(periods) == 1 and not periods[0].get("close"):
            return "00:00", "24 Hours", status

    return "Not Available", "Not Available", status


def _format_time_obj(time_obj: dict) -> str:
    """Format {hour: int, minute: int} into HH:MM."""
    if not time_obj or "hour" not in time_obj:
        return "Not Available"
    hour = int(time_obj.get("hour", 0))
    minute = int(time_obj.get("minute", 0))
    return f"{hour:02d}:{minute:02d}"


def current_utc_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
