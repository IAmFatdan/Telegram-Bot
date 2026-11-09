import json
from pathlib import Path

from stake_lookup import match_1x2

BASE_DIR = Path(__file__).resolve().parent
FIXTURES_DIR = BASE_DIR / "stake_fixtures"


def load_saved_fixtures():
    """Load saved Stake fixture JSON files."""

    paths = [BASE_DIR / "stake_fixture.json"]

    if FIXTURES_DIR.exists():
        paths.extend(sorted(FIXTURES_DIR.glob("*.json")))

    fixtures = []

    for path in paths:
        if not path.is_file():
            continue

        try:
            with path.open("r", encoding="utf-8") as file:
                data = json.load(file)

            fixture = data.get("fixture")

            if not isinstance(fixture, dict):
                print(f"Skipping {path.name}: no fixture")
                continue

            fixture = fixture.copy()
            fixture["groups"] = data.get("groups") or fixture.get("groups") or []
            fixture["markets"] = data.get("markets") or fixture.get("markets") or []

            fixtures.append(
                {
                    "filename": path.name,
                    "fixture": fixture,
                }
            )

        except (OSError, ValueError) as error:
            print(f"Skipping {path.name}: {error}")

    return fixtures


def find_matching_selections(
    source_event,
    source_selection,
    saved_fixtures,
):
    """Find candidate 1X2 matches across saved fixtures."""

    results = []

    for entry in saved_fixtures:
        fixture = entry["fixture"]

        try:
            match = match_1x2(
                fixture,
                source_event,
                source_selection,
            )

        except (ValueError, KeyError, TypeError):
            continue

        if match:
            results.append(
                {
                    **match,
                    "fixture_id": fixture.get("id"),
                    "start_time": fixture.get("startTime"),
                    "source_file": entry["filename"],
                }
            )

    return results


def main():
    print("FATDAN BOOKIE CODE CONVERTER")
    print("Multi-Fixture Matching Test\n")

    fixtures = load_saved_fixtures()

    print(f"Loaded {len(fixtures)} saved fixture(s).\n")

    if not fixtures:
        print("No fixture data available.")
        return

    # Test selection
    source_event = "Tottenham vs Crystal Palace"
    source_selection = "Away"

    matches = find_matching_selections(
        source_event,
        source_selection,
        fixtures,
    )

    if not matches:
        print("No matching selection found.")
        return

    print(f"Found {len(matches)} candidate match(es).\n")

    for number, match in enumerate(matches, start=1):
        print(f"Candidate {number}")
        print("Event:", match["event"])
        print("Market:", match["market"])
        print("Selection:", match["selection"])
        print("Saved odds:", match["odds"])
        print("Fixture ID:", match["fixture_id"])
        print("Start time:", match["start_time"])
        print("Source file:", match["source_file"])
        print()

    print("Saved-data candidates only.")
    print("Fixture timing and competition require verification.")


if __name__ == "__main__":
    main()
