"""One-off: can the GitHub runner reach the injury pages, and how are they built?"""
import re
import requests

UA = {"User-Agent": "elfa/0.1 (personal fantasy tooling)"}
URLS = [
    "https://basketnews.com/robots.txt",
    "https://basketnews.com/news-212393-euroleague-injury-report-updated.html",
    "https://www.euroleaguebasketball.net/robots.txt",
    "https://www.euroleaguebasketball.com/en/news/injury-report-round-20-el2627",
    "https://www.pirscout.com/robots.txt",
    "https://www.pirscout.com/en/injuries",
    "https://basketballsphere.com/robots.txt",
    "https://basketballsphere.com/en/injuries/euroleague/",
]
for u in URLS:
    try:
        r = requests.get(u, headers=UA, timeout=30)
    except requests.RequestException as e:
        print("=====", u, type(e).__name__)
        continue
    print("=====", u, r.status_code, len(r.text))
    if u.endswith("robots.txt"):
        print(r.text[:1200])
        continue
    m = re.search(r"Larkin|Bolmaro|Marinkovic", r.text)
    if m:
        print(r.text[max(0, m.start() - 1500): m.start() + 1200])
    print("tables:", r.text.count("<table"), "rows:", r.text.count("<tr"), "json-ld:", r.text.count("ld+json"), "next-data:", "__NEXT_DATA__" in r.text)
