import html, json, os, re, time, urllib.request, urllib.parse, xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

SOURCES = {"الشرق بلومبرج": "asharqbusiness.com", "CNBC عربية": "cnbcarabia.com",
           "البورصة": "alborsaanews.com", "المتداول العربي": "arabictrader.com",
           "Investing": "sa.investing.com",
           "العربية Business": "alarabiya.net/aswaq", "أرقام": "argaam.com",
           "الاقتصادية": "aleqt.com", "مباشر": "mubasher.info", 
           "CNN الاقتصادية": "cnnbusinessarabic.com",
           "سكاي نيوز عربية اقتصاد": "skynewsarabia.com (اقتصاد OR أسعار OR النفط OR الذهب OR الدولار OR البورصة OR البنك)"}
items, seen = [], set()

def feed(name, url, must=""):
    out = []
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "PocketMarketBot/1.0"})
        for it in ET.fromstring(urllib.request.urlopen(req, timeout=30).read()).iter("item"):
            title, link, date = [(it.findtext(k) or "").strip() for k in ("title", "link", "pubDate")]
            text = max((c.text or "" for c in it if c.tag.split("}")[-1] in ("description", "encoded")), key=len, default="")
            text = " ".join(re.sub("<[^>]+>", " ", html.unescape(text)).split())[:3000]
            if title and link and date and must in link:
                out.append({"s": name, "t": title, "u": link, "x": text, "d": parsedate_to_datetime(date).isoformat()})
    except Exception as e:
        print(name, "تغذية فشلت:", e)
    return out

for i in feed("البورصة", "https://alborsaanews.com/feed") + feed("سكاي نيوز عربية اقتصاد", "https://www.skynewsarabia.com/rss.xml", "/business/"):
    seen.add(i["t"])
    items.append(i)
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
FOREIGN = {"Reuters": "reuters.com/business", "CNBC": "cnbc.com", "MarketWatch": "marketwatch.com", "GuruFocus": "gurufocus.com", "Morningstar": "morningstar.com", "Seeking Alpha": "seekingalpha.com"}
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
    foreign += [dict(i, o=i["t"]) for i in feed("Benzinga", "https://www.benzinga.com/feed")]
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

# الملخصات: للمصادر التي تنشر نصاً في تغذيتها فقط، والجديد فقط
API = os.environ.get("TRANSLATE_URL")
done = {}
try:
    old = json.load(urllib.request.urlopen("https://mostafaaziz700-ctrl.github.io/Pocket-Market/news.json", timeout=30))
    done = {i["u"]: i["p"] for i in old if i.get("p")}
except Exception as e:
    print("لا توجد ملخصات سابقة:", e)
todo = [i for i in items if len(i.get("x", "")) >= 150 and i["u"] not in done][:10]
if API and todo:
    try:
        req = urllib.request.Request(API + "&m=sum", data=json.dumps([i["x"] for i in todo]).encode(),
                                     headers={"Content-Type": "application/json"})
        for i, points in zip(todo, json.load(urllib.request.urlopen(req, timeout=120))):
            done[i["u"]] = points
        print("ملخصات جديدة:", len(todo))
    except Exception as e:
        print("فشل التلخيص:", e)
for i in items:
    i.pop("x", None)
    if i["u"] in done:
        i["p"] = done[i["u"]]
with open("public/news.json", "w", encoding="utf-8") as f:
    json.dump(items[:1500], f, ensure_ascii=False)
