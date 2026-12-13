import feedparser
import urllib.parse
from datetime import datetime


TICKERS = [
    "MU",
    "SNDK",
    "NVDA",
    "AMD",
    "AVGO",
    "GEV",
    "ETN",
    "VRT",
    "PWR",
    "CCJ",
    "UEC",
    "OKLO",
    "SMR",
    "FCX",
    "MP",
    "JOBY",
    "ACHR",
    "RKLB",
    "PLTR",
    "CRWD",
]


def search_news(query):

    encoded_query = urllib.parse.quote(
        query
    )

    url = (
        "https://news.google.com/rss/search?"
        f"q={encoded_query}"
        "&hl=en-US"
        "&gl=US"
        "&ceid=US:en"
    )

    try:

        feed = feedparser.parse(
            url
        )

        results = []

        for entry in feed.entries[:10]:

            title = entry.get(
                "title",
                ""
            )

            published = entry.get(
                "published",
                ""
            )

            link = entry.get(
                "link",
                ""
            )

            results.append({

                "title": title,

                "published":
                    published,

                "link": link

            })

        return results

    except Exception as error:

        print(
            f"News error: {error}"
        )

        return []


def classify_catalyst(title):

    title_lower = title.lower()

    catalyst_types = {

        "Earnings": [
            "earnings",
            "revenue",
            "profit",
            "guidance",
            "quarter"
        ],

        "Contract": [
            "contract",
            "award",
            "agreement",
            "deal"
        ],

        "Government": [
            "government",
            "department of defense",
            "pentagon",
            "federal",
            "subsidy",
            "grant"
        ],

        "Expansion": [
            "factory",
            "facility",
            "expansion",
            "capacity",
            "plant"
        ],

        "Partnership": [
            "partnership",
            "partner",
            "collaboration"
        ],

        "Acquisition": [
            "acquire",
            "acquisition",
            "merger"
        ],

        "Product": [
            "launch",
            "product",
            "technology",
            "platform"
        ],

        "Regulatory": [
            "approval",
            "regulatory",
            "faa",
            "fda",
            "license"
        ],

        "Supply": [
            "shortage",
            "supply",
            "inventory",
            "production"
        ],

        "AI": [
            "artificial intelligence",
            "ai",
            "data center",
            "gpu",
            "compute"
        ],

        "Energy": [
            "nuclear",
            "uranium",
            "power",
            "electricity",
            "grid",
            "energy"
        ],

        "Metals": [
            "copper",
            "lithium",
            "rare earth",
            "metal",
            "mineral"
        ],

        "Defense": [
            "defense",
            "military",
            "missile",
            "drone"
        ],

        "Space": [
            "space",
            "rocket",
            "satellite",
            "launch"
        ],

        "Air Taxi": [
            "evtol",
            "air taxi",
            "electric aircraft",
            "aviation"
        ],
    }

    detected = []

    for category, keywords in (
        catalyst_types.items()
    ):

        for keyword in keywords:

            if keyword in title_lower:

                detected.append(
                    category
                )

                break

    return detected


def calculate_catalyst_score(
    catalyst_types
):

    score = 0

    high_value = {

        "Contract": 15,

        "Government": 15,

        "Regulatory": 15,

        "Acquisition": 12,

        "Expansion": 10,

        "Partnership": 10,

        "Earnings": 10,

        "Supply": 10,

        "AI": 8,

        "Energy": 8,

        "Metals": 8,

        "Defense": 8,

        "Space": 8,

        "Air Taxi": 8,

        "Product": 6,

    }

    for catalyst in catalyst_types:

        score += high_value.get(
            catalyst,
            5
        )

    return min(
        score,
        100
    )


def research_ticker(ticker):

    print(
        f"\nResearching {ticker}..."
    )

    news = search_news(
        ticker
    )

    results = []

    for article in news:

        title = article["title"]

        types = classify_catalyst(
            title
        )

        if not types:

            continue

        score = (
            calculate_catalyst_score(
                types
            )
        )

        results.append({

            "Ticker":
                ticker,

            "Title":
                title,

            "Published":
                article["published"],

            "Types":
                ", ".join(types),

            "Score":
                score,

            "Link":
                article["link"]
        })

    return results


def main():

    print()

    print("=" * 110)

    print(
        "             J A R V I S"
    )

    print(
        "             CATALYST AGENT"
    )

    print("=" * 110)

    print()

    all_results = []

    for ticker in TICKERS:

        results = research_ticker(
            ticker
        )

        all_results.extend(
            results
        )

    all_results.sort(
        key=lambda x: x["Score"],
        reverse=True
    )

    print()

    print("=" * 110)

    print(
        "              TOP CATALYSTS"
    )

    print("=" * 110)

    print()

    for result in all_results[:30]:

        print(
            f"{result['Ticker']:6} | "
            f"Score: "
            f"{result['Score']:3}/100"
        )

        print(
            f"       {result['Types']}"
        )

        print(
            f"       {result['Title']}"
        )

        print(
            f"       {result['Published']}"
        )

        print()

    print("=" * 110)

    print(
        "RESEARCH MODE"
    )

    print(
        "News signals require verification "
        "against primary sources."
    )

    print("=" * 110)


if __name__ == "__main__":

    main()