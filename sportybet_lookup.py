import json
import re
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def get_booking_selections(code):
    code = code.strip().upper()

    if not re.fullmatch(r"[A-Z0-9]{4,12}", code):
        raise ValueError("That does not look like a valid booking code.")

    url = "https://www.sportybet.com/api/ng/orders/share/" + code

    request = Request(
        url,
        headers={
            "Accept": "application/json",
            "Content-Type": "application/json",
            "Current-Country": "NG",
        },
        method="GET",
    )

    try:
        with urlopen(request, timeout=15) as response:
            result = json.loads(response.read().decode("utf-8"))

    except HTTPError as error:
        if error.code == 404:
            raise ValueError(
                "The lookup endpoint or booking code was not found."
            ) from error
        if error.code == 429:
            raise ValueError("Too many requests. Wait before trying again.") from error
        raise ValueError(f"SportyBet returned HTTP {error.code}.") from error

    except URLError as error:
        raise ValueError(
            "Could not connect to SportyBet. Check your internet."
        ) from error

    if result.get("bizCode") not in (None, 10000, "10000"):
        raise ValueError(
            "SportyBet rejected the lookup: "
            + str(result.get("message", "Unknown response"))
        )

    data = result.get("data") or {}

    if not data.get("shareCode"):
        raise ValueError(
            "No booking details were returned. "
            "The code may be invalid, expired, or unsupported."
        )

    selections = []

    for leg in data.get("outcomes") or []:
        markets = leg.get("markets") or []
        market = markets[0] if markets else {}
        outcomes = market.get("outcomes") or []
        outcome = outcomes[0] if outcomes else {}

        home = leg.get("homeTeamName", "")
        away = leg.get("awayTeamName", "")
        event = f"{home} vs {away}".strip(" vs")

        selections.append(
            {
                "event": event or "Event unavailable",
                "market": (
                    market.get("desc") or market.get("name") or "Market unavailable"
                ),
                "selection": outcome.get("desc", "Selection unavailable"),
                "odds": outcome.get("odds", "Unavailable"),
            }
        )

    if not selections:
        raise ValueError("The code was found, but no selections could be read.")

    return selections


if __name__ == "__main__":
    code = input("Enter a SportyBet booking code: ").strip()

    try:
        selections = get_booking_selections(code)

        print(f"\nRetrieved {len(selections)} selection(s):")

        for number, item in enumerate(selections, start=1):
            print(f"\n{number}. {item['event']}")
            print(f"   Market: {item['market']}")
            print(f"   Selection: {item['selection']}")
            print(f"   Odds: {item['odds']}")

    except (ValueError, TimeoutError, OSError) as error:
        print(f"\nLookup failed: {error}")
    except json.JSONDecodeError:
        print("\nLookup failed: SportyBet returned an unreadable response.")
