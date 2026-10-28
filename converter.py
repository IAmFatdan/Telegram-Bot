def parse_selections(text):
    """
    Expected format, one selection per line:
    Event | Market | Selection | Odds

    Example:
    Al Quwa Al Jawiya vs Pakhtakor | 1X2 | Away | 2.20
    """

    selections = []

    for line_number, line in enumerate(text.strip().splitlines(), start=1):
        if not line.strip():
            continue

        parts = [part.strip() for part in line.split("|")]

        if len(parts) != 4 or any(not part for part in parts):
            raise ValueError(
                f"Line {line_number} is invalid.\n"
                "Use: Event | Market | Selection | Odds"
            )

        event, market, selection, odds_text = parts

        try:
            odds = float(odds_text)
            if odds <= 1:
                raise ValueError
        except ValueError:
            raise ValueError(
                f"Line {line_number}: odds must be a number greater than 1."
            )

        selections.append(
            {
                "event": event,
                "market": market,
                "selection": selection,
                "odds": odds,
            }
        )

    if not selections:
        raise ValueError("Please enter at least one selection.")

    return selections


def display_selections(selections):
    for number, item in enumerate(selections, start=1):
        print(f"\nSelection {number}")
        print(f"  Event:     {item['event']}")
        print(f"  Market:    {item['market']}")
        print(f"  Selection: {item['selection']}")
        print(f"  Odds:      {item['odds']:.2f}")


if __name__ == "__main__":
    sample_data = "Al Quwa Al Jawiya vs Pakhtakor | 1X2 | Away | 2.20"

    try:
        results = parse_selections(sample_data)
        print("Selections processed successfully!")
        display_selections(results)
    except ValueError as error:
        print(f"Input error: {error}")
