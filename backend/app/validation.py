from datetime import date, timedelta

MAX_RANGE_DAYS = 366
MAX_FORECAST_FUTURE_DAYS = 15
ARCHIVE_START = date(1940, 1, 1)


def validate_date_range(start: date, end: date) -> None:
    if end < start:
        raise ValueError("date_end must be on or after date_start")
    if (end - start).days > MAX_RANGE_DAYS:
        raise ValueError(f"Date range cannot exceed {MAX_RANGE_DAYS} days")
    if start < ARCHIVE_START:
        raise ValueError(f"date_start must be on or after {ARCHIVE_START.isoformat()}")
    today = date.today()
    if end > today + timedelta(days=MAX_FORECAST_FUTURE_DAYS):
        raise ValueError(
            f"date_end cannot be more than {MAX_FORECAST_FUTURE_DAYS} days "
            "beyond today (forecast horizon)"
        )
