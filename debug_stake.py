import json
from pathlib import Path

# Load the saved Stake response
file_path = Path(__file__).with_name("stake_fixture.json")

with open(file_path, "r", encoding="utf-8") as file:
    data = json.load(file)

fixture = data.get("fixture", {})

print("\n========== FIXTURE INFORMATION ==========")
print("Fixture name:", fixture.get("name"))
print("Competitors:", fixture.get("competitors"))

print("\n========== MARKET STRUCTURE ==========")

groups = fixture.get("groups") or []
root_markets = fixture.get("markets") or []

print("Number of groups:", len(groups))
print("Root-level markets:", len(root_markets))

all_markets = list(root_markets)

for group in groups:
    markets = group.get("markets") or []

    print("\nGroup:", group.get("name"))
    print("Markets in group:", len(markets))
    print("Sample market names:", [m.get("name") for m in markets[:8]])

    all_markets.extend(markets)

print("\n========== 1X2 MARKETS ==========")

found = False

for market in all_markets:
    name = str(market.get("name", "")).strip()

    if name.casefold() == "1x2":
        found = True

        print("\nMarket:", name)
        print("Market status:", market.get("status"))

        for outcome in market.get("outcomes") or []:
            print(
                "Outcome:",
                outcome.get("name"),
                "| Odds:",
                outcome.get("odds"),
                "| Active:",
                outcome.get("active"),
            )

if not found:
    print("No standard 1X2 market found.")

print("\n========== DEBUG COMPLETE ==========")
