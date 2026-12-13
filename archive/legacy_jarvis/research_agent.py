THEMES = {
    "AI": {
        "demand": 95,
        "capital": 96,
        "bottleneck": 88,
        "catalyst": 94,
        "early_stage": 45,
    },

    "Semiconductors": {
        "demand": 94,
        "capital": 95,
        "bottleneck": 92,
        "catalyst": 90,
        "early_stage": 55,
    },

    "Power / Grid": {
        "demand": 96,
        "capital": 88,
        "bottleneck": 97,
        "catalyst": 91,
        "early_stage": 82,
    },

    "Nuclear": {
        "demand": 90,
        "capital": 84,
        "bottleneck": 94,
        "catalyst": 90,
        "early_stage": 78,
    },

    "Copper": {
        "demand": 93,
        "capital": 82,
        "bottleneck": 96,
        "catalyst": 87,
        "early_stage": 74,
    },

    "Critical Minerals": {
        "demand": 88,
        "capital": 76,
        "bottleneck": 97,
        "catalyst": 86,
        "early_stage": 80,
    },

    "Robotics": {
        "demand": 88,
        "capital": 86,
        "bottleneck": 78,
        "catalyst": 82,
        "early_stage": 84,
    },

    "eVTOL / Air Taxi": {
        "demand": 75,
        "capital": 78,
        "bottleneck": 72,
        "catalyst": 88,
        "early_stage": 94,
    },

    "Defense": {
        "demand": 91,
        "capital": 89,
        "bottleneck": 80,
        "catalyst": 92,
        "early_stage": 63,
    },

    "Space": {
        "demand": 84,
        "capital": 87,
        "bottleneck": 76,
        "catalyst": 86,
        "early_stage": 90,
    },

    "Biotech": {
        "demand": 82,
        "capital": 78,
        "bottleneck": 70,
        "catalyst": 94,
        "early_stage": 91,
    },

    "Quantum": {
        "demand": 78,
        "capital": 80,
        "bottleneck": 74,
        "catalyst": 83,
        "early_stage": 95,
    },

    "Energy Storage": {
        "demand": 90,
        "capital": 84,
        "bottleneck": 89,
        "catalyst": 87,
        "early_stage": 82,
    },

    "Data Centers": {
        "demand": 96,
        "capital": 94,
        "bottleneck": 93,
        "catalyst": 91,
        "early_stage": 58,
    },
}


def calculate_score(data):

    score = (
        data["demand"] * 0.25
        + data["capital"] * 0.20
        + data["bottleneck"] * 0.25
        + data["catalyst"] * 0.15
        + data["early_stage"] * 0.15
    )

    return round(score, 2)


def classify(score):

    if score >= 90:
        return "🔥 STRONG"

    if score >= 80:
        return "🟢 HIGH POTENTIAL"

    if score >= 70:
        return "🟡 WATCH"

    return "⚪ EARLY"


def main():

    print()
    print("=" * 90)
    print("          J A R V I S  CAPITAL ROTATION RESEARCH")
    print("=" * 90)
    print()

    results = []

    for theme, data in THEMES.items():

        score = calculate_score(data)

        results.append({
            "Theme": theme,
            "Score": score,
            "Classification": classify(score),
        })

    results.sort(
        key=lambda x: x["Score"],
        reverse=True
    )

    for rank, result in enumerate(
        results,
        start=1
    ):

        print(
            f"{rank:2}. "
            f"{result['Theme']:25} "
            f"{result['Score']:6.2f}/100   "
            f"{result['Classification']}"
        )

    print()
    print("=" * 90)

    print(
        "IMPORTANT:"
    )

    print(
        "This is a research framework, "
        "not a prediction engine yet."
    )

    print("=" * 90)


if __name__ == "__main__":
    main()