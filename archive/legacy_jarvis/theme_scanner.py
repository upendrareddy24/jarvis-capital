from theme_universe import THEME_UNIVERSE
from company_research import research_company


def main():

    print()
    print("=" * 100)
    print(
        "        J A R V I S THEME → COMPANY RESEARCH"
    )
    print("=" * 100)
    print()

    all_results = []

    for theme, tickers in THEME_UNIVERSE.items():

        print()
        print(
            f"========== {theme} =========="
        )

        theme_results = []

        for ticker in tickers:

            print(
                f"Researching {ticker}..."
            )

            result = research_company(
                ticker
            )

            if result:

                result["Theme"] = theme

                theme_results.append(
                    result
                )

                all_results.append(
                    result
                )

        theme_results.sort(
            key=lambda x: x["Score"],
            reverse=True
        )

        print()

        print(
            "TOP CANDIDATES:"
        )

        for result in theme_results[:5]:

            print(
                f"  {result['Ticker']:6} "
                f"Score: {result['Score']:3}/100 "
                f"20D: {result['20D']:7.2f}% "
                f"6M: {result['6M']:7.2f}%"
            )

    print()
    print("=" * 100)
    print(
        "              JARVIS GLOBAL CANDIDATES"
    )
    print("=" * 100)

    all_results.sort(
        key=lambda x: x["Score"],
        reverse=True
    )

    print()

    for result in all_results[:30]:

        print(
            f"{result['Ticker']:6} | "
            f"{result['Theme']:25} | "
            f"Score {result['Score']:3}/100 | "
            f"20D {result['20D']:7.2f}% | "
            f"6M {result['6M']:7.2f}%"
        )

    print()
    print("=" * 100)

    print(
        "RESEARCH MODE — NOT TRADE EXECUTION"
    )

    print("=" * 100)


if __name__ == "__main__":

    main()