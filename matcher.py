import re
import unicodedata


def normalise(value):
    """Normalise text for conservative comparisons."""
    value = unicodedata.normalize("NFKD", str(value or ""))
    value = "".join(char for char in value if not unicodedata.combining(char))
    value = value.casefold().strip()
    value = re.sub(r"[^a-z0-9.]+", " ", value)
    return " ".join(value.split())


def event_teams(event):
    """Split a simple 'Home vs Away' event description."""
    parts = re.split(r"\s+vs\.?\s+", event, maxsplit=1, flags=re.I)

    if len(parts) != 2:
        return None

    return normalise(parts[0]), normalise(parts[1])


def match_selection(source, destination_catalog):
    """
    Match one source selection against supplied destination data.

    Each destination row must contain:
    home, away, market, selection, odds.

    This function does not fetch live MSport data.
    """

    teams = event_teams(source.get("event", ""))

    if not teams:
        return {
            "status": "unmatched",
            "reason": "Could not safely identify both teams.",
            "candidates": [],
        }

    source_home, source_away = teams
    matches = []

    for item in destination_catalog:
        dest_home = normalise(item.get("home", ""))
        dest_away = normalise(item.get("away", ""))

        same_order = source_home == dest_home and source_away == dest_away
        reversed_order = source_home == dest_away and source_away == dest_home

        if not (same_order or reversed_order):
            continue

        source_market = normalise(source.get("market", ""))
        dest_market = normalise(item.get("market", ""))

        if source_market != dest_market:
            continue

        source_outcome = normalise(source.get("selection", ""))
        dest_outcome = normalise(item.get("selection", ""))

        # For a reversed fixture, only swap Home and Away
        # for the 1X2 market. Draw remains Draw.
        if reversed_order and source_market == "1x2":
            if source_outcome == "home":
                source_outcome = "away"
            elif source_outcome == "away":
                source_outcome = "home"

        if source_outcome != dest_outcome:
            continue

        matches.append(
            {
                "event": f"{item['home']} vs {item['away']}",
                "market": item["market"],
                "selection": item["selection"],
                "odds": item["odds"],
            }
        )

    if len(matches) == 1:
        return {
            "status": "matched",
            "destination": matches[0],
        }

    if len(matches) > 1:
        return {
            "status": "ambiguous",
            "reason": "Multiple equivalent-looking rows found.",
            "candidates": matches,
        }

    return {
        "status": "unmatched",
        "reason": "No exact event, market and outcome match found.",
        "candidates": [],
    }


if __name__ == "__main__":
    # DEMO DATA ONLY — NOT LIVE MSport ODDS.
    sample_msport_catalog = [
        {
            "home": "Al Quwa Al Jawiya",
            "away": "Pakhtakor",
            "market": "1X2",
            "selection": "Away",
            "odds": 2.15,
        }
    ]

    sample_sportybet_selection = {
        "event": "Al Quwa Al Jawiya vs Pakhtakor",
        "market": "1X2",
        "selection": "Away",
        "odds": 2.20,
    }

    result = match_selection(
        sample_sportybet_selection,
        sample_msport_catalog,
    )

    print("DEMO ONLY — not a live MSport lookup")
    print(result)
