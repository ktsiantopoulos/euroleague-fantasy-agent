"""One-off: fetch candidate injury pages from the runner and keep them for parser work (temporary branch)."""
import pathlib
import requests

UA = {"User-Agent": "elfa/0.1 (personal fantasy tooling)"}
URLS = {
    "basketnews": "https://basketnews.com/news-212393-euroleague-injury-report-updated.html",
    "bsphere": "https://basketballsphere.com/en/injuries/euroleague/",
    "official": "https://www.euroleaguebasketball.com/en/news/injury-report-round-20-el2627",
    "official21": "https://www.euroleaguebasketball.com/en/news/injury-report-round-21-el2627",
    "official_robots": "https://www.euroleaguebasketball.com/robots.txt",
    "ebs": "https://eurobasketstats.com/en/injury-report/",
    "ebs_robots": "https://eurobasketstats.com/robots.txt",
    "efh": "https://eurofantasyhoops.com/injuries/",
    "efh_robots": "https://eurofantasyhoops.com/robots.txt",
    "rotowire": "https://www.rotowire.com/euro/news.php?view=injuries",
    "rotowire_robots": "https://www.rotowire.com/robots.txt",
}
out = pathlib.Path("probe")
out.mkdir(exist_ok=True)
for name, u in URLS.items():
    try:
        r = requests.get(u, headers=UA, timeout=30)
    except requests.RequestException as e:
        print("=====", name, type(e).__name__)
        continue
    print("=====", name, r.status_code, len(r.text))
    if r.ok:
        (out / f"{name}.html").write_text(r.text, encoding="utf-8")
