import json, os, time, urllib.request, urllib.parse, xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

SOURCES = {"الشرق بلومبرج": "asharqbusiness.com", "CNBC عربية": "cnbcarabia.com",
           "البورصة": "alborsaanews.com", "المتداول العربي": "arabictrader.com",
           "Investing": "sa.investing.com",
           "العربية Business": "alarabiya.net/aswaq", "أرقام": "argaam.com",
           "الاقتصادية": "aleqt.com", "مباشر": "mubasher.info", 
           "CNN الاقتصادية": "cnnbusinessarabic.com",
           "سكاي نيوز عربية اقتصاد": "skynewsarabia.com (اقتصاد OR أسعار OR النفط OR الذهب OR الدولار OR البورصة OR البنك)"}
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
# المصادر الأجنبية: تُترجم العناوين الجديدة فقط
API = os.environ.get("TRANSLATE_URL")
FOREIGN = {"Reuters": "reuters.com/business", "CNBC": "cnbc.com", "MarketWatch": "marketwatch.com", "GuruFocus": "gurufocus.com", "Morningstar": "morningstar.com", "Benzinga": "benzinga.com", "Seeking Alpha": "seekingalpha.com"}
if API:
    cache = {}
    try:
        old = json.load(urllib.request.urlopen("https://mostafaaziz700-ctrl.github.io/Pocket-Market/news.json", timeout=30))
        cache = {i["o"]: i["t"] for i in old if "o" in i}
    except Exception as e:
        print("لا توجد ترجمات سابقة:", e)
    foreign = []
    for name, domain in FOREIGN.items():
        q = urllib.parse.quote(f"site:{domain} when:1d")
        url = f"https://news.google.com/rss/search?q={q}&hl=en-US&gl=US&ceid=US:en"
        try:
            time.sleep(5)
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            root = ET.fromstring(urllib.request.urlopen(req, timeout=30).read())
            found = []
            for it in root.iter("item"):
                title = it.findtext("title", "").rsplit(" - ", 1)[0].strip()
                link, date = it.findtext("link"), it.findtext("pubDate")
                if title and link and date:
                    found.append({"s": name, "o": title, "u": link, "d": parsedate_to_datetime(date).isoformat()})
            found.sort(key=lambda x: x["d"], reverse=True)
            foreign += found[:40]
            print(name, len(found[:40]))
        except Exception as e:
            print(name, "فشل:", e)
    new = list(dict.fromkeys(i["o"] for i in foreign if i["o"] not in cache))
    try:
        for n in range(0, len(new), 40):
            part = new[n:n + 40]
            req = urllib.request.Request(API, data=json.dumps(part).encode(),
                                         headers={"Content-Type": "application/json"})
            for t, ar in zip(part, json.load(urllib.request.urlopen(req, timeout=120))):
                cache[t] = ar
        print("عناوين مترجمة جديدة:", len(new))
    except Exception as e:
        print("فشلت الترجمة:", e)
    items += [dict(i, t=cache[i["o"]]) for i in foreign if i["o"] in cache]
else:
    print("لا يوجد لينك ترجمة، تم تخطي المصادر الأجنبية")

if not items:
    raise SystemExit("لم يتم سحب أي خبر")
items.sort(key=lambda x: x["d"], reverse=True)
with open("public/news.json", "w", encoding="utf-8") as f:
    json.dump(items[:1500], f, ensure_ascii=False)
