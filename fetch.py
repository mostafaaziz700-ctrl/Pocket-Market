import json, time, urllib.request, urllib.parse, xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

SOURCES = {"الشرق بلومبرج": "asharqbusiness.com", "CNBC عربية": "cnbcarabia.com",
           "البورصة": "alborsaanews.com", "المتداول العربي": "arabictrader.com",
           "Investing": "sa.investing.com",
           "العربية Business": "alarabiya.net/aswaq", "أرقام": "argaam.com",
           "الاقتصادية": "aleqt.com", "مباشر": "mubasher.info", "المال": "almalnews.com",
           "CNN الاقتصادية": "cnnbusinessarabic.com",
           "سكاي نيوز عربية اقتصاد": "skynewsarabia.com/business"}
items, seen = [], set()
for name, domain in SOURCES.items():
    q = urllib.parse.quote(f"site:{domain} when:1d")
    url = f"https://news.google.com/rss/search?q={q}&hl=ar&gl=EG&ceid=EG:ar"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        for attempt in range(3):
            time.sleep(5 + attempt * 30)
            try:
                data = urllib.request.urlopen(req, timeout=30).read()
                break
            except Exception:
                if attempt == 2:
                    raise
        root = ET.fromstring(data)
        count = 0
        for it in root.iter("item"):
            title = it.findtext("title", "").rsplit(" - ", 1)[0].strip()
            link, date = it.findtext("link"), it.findtext("pubDate")
            if not (title and link and date) or title in seen:
                continue
            seen.add(title)
            items.append({"s": name, "t": title, "u": link, "d": parsedate_to_datetime(date).isoformat()})
            count += 1
        print(name, count)
    except Exception as e:
        print(name, "فشل:", e)
if not items:
    raise SystemExit("لم يتم سحب أي خبر")
items.sort(key=lambda x: x["d"], reverse=True)
with open("public/news.json", "w", encoding="utf-8") as f:
    json.dump(items[:600], f, ensure_ascii=False)
