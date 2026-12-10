"""Exchange rates from the European Central Bank (ECB), via the free Frankfurter API (answers in JSON).

Used by views/split.py: an expense paid in EUR, USD or GBP is converted to CHF once,
at the rate of the day it was paid, and then stored in CHF in the database.
"""
# Code written alone. tested and improved with AI.

import requests
import streamlit as st

CURRENCIES = ["CHF", "EUR", "USD", "GBP"]  # currencies offered in the "New expense" form


# Remember each answer for 6 hours, so the same currency + date is not requested again on every
# Streamlit rerun. Past rates never change; the limit only matters for today's rate, which the ECB
# publishes around 16:00.
@st.cache_data(ttl=6 * 3600)
def rate_to_chf(currency: str, day: str) -> float:
    """How many CHF one unit of `currency` was worth on `day` (ECB reference rate).

    `day` is a date string like '2026-12-09'. The ECB publishes no rates on weekends and holidays;
    for those dates the API returns the rate of the last working day before.
    """
    if currency == "CHF":
        return 1.0  # CHF to CHF: nothing to convert, no API call needed
    # base=currency, symbols=CHF -> the answer is "1 <currency> = x CHF", exactly the factor we need.
    # timeout=8: give up after 8 seconds instead of freezing the app
    resp = requests.get(f"https://api.frankfurter.dev/v1/{day}",
                        params={"base": currency, "symbols": "CHF"}, timeout=8)
    resp.raise_for_status()  # HTTP error (e.g. API down) -> raise an exception; split.py catches it and shows a warning
    # the JSON answer looks like {"base": "EUR", "date": ..., "rates": {"CHF": x}} -> we only need x
    return resp.json()["rates"]["CHF"]
