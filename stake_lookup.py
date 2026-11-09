import json
import re
from pathlib import Path

# ============================================================
# 1. LOAD STAKE FIXTURE DATA
# ============================================================


def load_fixture():
    """Load a saved Stake fixture and its market information."""

    file_path = Path(__file__).with_name("stake_fixture.json")

    with file_path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    fixture = data.get("fixture")

    if not isinstance(fixture, dict):
        raise ValueError("Fixture data is missing or invalid.")

    fixture = fixture.copy()

    # Markets and groups can appear at the top level
    # of the response or inside the fixture object.
    fixture["groups"] = data.get("groups") or fixture.get("groups") or []

    fixture["markets"] = data.get("markets") or fixture.get("markets") or []

    return fixture


# ============================================================
# 2. IDENTIFY HOME AND AWAY TEAMS
# ============================================================


def get_teams(fixture):
    """Extract the home and away teams from a Stake fixture."""

    competitors = fixture.get("competitors") or []

    if isinstance(competitors, list) and len(competitors) == 2:
        home = competitors[0].get("name", "")
        away = competitors[1].get("name", "")

        if home and away:
            return home.strip(), away.strip()

    # Fallback: extract teams from the fixture name.
    fixture_name = fixture.get("name", "")

    teams = re.split(
        r"\s+-\s+",
        fixture_name,
        maxsplit=1,
    )

    if len(teams) != 2:
        raise ValueError(f"Cannot identify teams from fixture: {fixture_name}")

    home = teams[0].strip()
    away = teams[1].strip()

    return home, away


# ============================================================
# 3. COLLECT ALL BETTING MARKETS
# ============================================================


def get_all_markets(fixture):
    """
    Collect all Stake markets, including markets stored
    inside nested lists and groups.
    """

    all_markets = []
    seen_ids = set()

    def collect(value):
        # Handle lists, including lists inside other lists.
        if isinstance(value, list):
            for item in value:
                collect(item)

        elif isinstance(value, dict):

            # Identify an actual market dictionary.
            if "name" in value and isinstance(value.get("outcomes"), list):
                market_id = value.get("id")

                if market_id is None or market_id not in seen_ids:
                    all_markets.append(value)

                    if market_id is not None:
                        seen_ids.add(market_id)

            # Continue searching nested market collections.
            if "markets" in value:
                collect(value["markets"])

    # Search top-level markets.
    collect(fixture.get("markets", []))

    # Search every group and its nested market lists.
    collect(fixture.get("groups", []))

    return all_markets


# ============================================================
# 4. MATCH SPORTYBET SELECTION TO STAKE
# ============================================================


def match_1x2(fixture, source_event, source_selection):
    """
    Match a SportyBet 1X2 selection with Stake's equivalent.

    Returns a matching selection dictionary or None.
    """

    # Identify the two teams.
    home, away = get_teams(fixture)

    # Extract the teams from the SportyBet event name.
    source_teams = re.split(
        r"\s+vs\.?\s+",
        source_event.strip(),
        maxsplit=1,
        flags=re.IGNORECASE,
    )

    if len(source_teams) != 2:
        return None

    source_home = source_teams[0].strip()
    source_away = source_teams[1].strip()

    # Require matching teams in the same order.
    if (
        source_home.casefold() != home.casefold()
        or source_away.casefold() != away.casefold()
    ):
        return None

    # Collect all available markets.
    all_markets = get_all_markets(fixture)

    # Find standard active 1X2 markets.
    markets = [
        market
        for market in all_markets
        if str(market.get("name", "")).strip().casefold() == "1x2"
        and str(market.get("status", "")).casefold() == "active"
    ]

    if not markets:
        return None

    # Convert SportyBet selections to Stake outcome names.
    selection_names = {
        "home": home,
        "1": home,
        "draw": "Draw",
        "x": "Draw",
        "away": away,
        "2": away,
    }

    expected_selection = selection_names.get(source_selection.strip().casefold())

    if expected_selection is None:
        return None

    matching_outcomes = []

    # Search the matching markets for the selected outcome.
    for market in markets:
        for outcome in market.get("outcomes") or []:

            outcome_name = str(outcome.get("name", "")).strip()

            if (
                outcome_name.casefold() == expected_selection.casefold()
                and outcome.get("active") is True
            ):
                matching_outcomes.append(outcome)

    # Only accept an unambiguous result.
    if len(matching_outcomes) != 1:
        return None

    outcome = matching_outcomes[0]

    return {
        "event": f"{home} vs {away}",
        "market": "1X2",
        "selection": outcome["name"],
        "odds": outcome.get("odds"),
    }


# ============================================================
# 5. DEBUG STAKE FIXTURE DATA
# ============================================================


def debug_fixture(fixture):
    """Display useful diagnostic information."""

    print("\n========== STAKE DEBUG ==========")

    print("Fixture name:", fixture.get("name"))
    print("Competitors:", fixture.get("competitors"))

    groups = fixture.get("groups") or []
    root_markets = fixture.get("markets") or []

    print("\n========== MARKET STRUCTURE ==========")

    print("Number of groups:", len(groups))
    print("Root-level markets:", len(root_markets))

    for group in groups:
        group_markets = group.get("markets") or []

        print(
            "Group:",
            group.get("name"),
            "| Markets:",
            len(group_markets),
        )

    all_markets = get_all_markets(fixture)

    print("Total unique markets:", len(all_markets))

    print("\n========== 1X2 MARKET CHECK ==========")

    found = False

    for market in all_markets:
        market_name = str(market.get("name", "")).strip()

        # Show all markets containing "1x2" for debugging.
        if "1x2" in market_name.casefold():
            found = True

            print("\nMarket:", market_name)
            print("Status:", market.get("status"))

            for outcome in market.get("outcomes") or []:
                print(
                    "Outcome:",
                    outcome.get("name"),
                    "| Active:",
                    outcome.get("active"),
                    "| Odds:",
                    outcome.get("odds"),
                )

    if not found:
        print("No 1X2 market found.")

    print("\n========== DEBUG COMPLETE ==========")


# ============================================================
# 6. MAIN PROGRAM
# ============================================================


def main():

    print("\n======================================")
    print(" FATDAN BOOKIE CODE CONVERTER")
    print(" Stake Selection Matching Test")
    print("======================================")

    try:
        fixture = load_fixture()

        print("\nStake fixture loaded successfully!")

        # Display debugging information.
        debug_fixture(fixture)

        # Sample SportyBet selection.
        source_event = "Tottenham vs Crystal Palace"
        source_selection = "Away"

        print("\n========== MATCHING RESULT ==========")

        result = match_1x2(
            fixture,
            source_event,
            source_selection,
        )

        if result:
            print("\nMATCH FOUND")
            print("Event:", result["event"])
            print("Market:", result["market"])
            print("Selection:", result["selection"])
            print("Stake odds:", result["odds"])

        else:
            print("\nNo verified matching selection found.")

    except (ValueError, OSError, json.JSONDecodeError) as error:
        print("\nERROR:", error)


# ============================================================
# 7. START PROGRAM
# ============================================================

if __name__ == "__main__":
    main()
