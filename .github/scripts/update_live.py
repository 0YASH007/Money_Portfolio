"""Intraday share prices (about 15-minute delay) for the NIFTY 500 stocks -> live.json

Public, market-wide data only: the same list for everyone, so it says nothing about
anyone's holdings. Stocks outside the NIFTY 500 fall back to the daily NSE close
in stocks.json. Uses Yahoo Finance's chart endpoint (the same one the rate job uses).
"""
import csv, io, json, time, datetime, urllib.request
from concurrent.futures import ThreadPoolExecutor

UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36",
      "Accept": "*/*", "Referer": "https://www.nseindia.com/"}


def fetch(url, timeout=25):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return r.read()


# symbol list: NIFTY 500 (refreshed from NSE when possible, cached in the repo)
syms = []
try:
    txt = fetch("https://nsearchives.nseindia.com/content/indices/ind_nifty500list.csv").decode("utf-8", "replace")
    syms = [r["Symbol"].strip() for r in csv.DictReader(io.StringIO(txt)) if r.get("Symbol")]
    if len(syms) > 400:
        open("nifty500.txt", "w").write("\n".join(syms) + "\n")
except Exception as e:
    print("NIFTY 500 list fetch failed:", e)
if len(syms) < 400:
    try:
        syms = [s.strip() for s in open("nifty500.txt") if s.strip()]
    except Exception:
        syms = []
try:   # also InvITs / REITs / gold bonds traded on NSE (e.g. PGINVIT)
    extra = [k for k, v in json.load(open("stocks.json")).get("s", {}).items() if v in ("IV", "RR") and not k.startswith("BSE:")]
    syms = list(dict.fromkeys(syms + extra))
except Exception as e:
    print("extra symbols failed:", e)
print("symbols:", len(syms))


YUA = {"User-Agent": "iphone-18-funded-rate-bot/1.0 (+https://github.com/0YASH007/iphone-18-funded)", "Accept": "application/json"}
ERRS = []


def yget(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=YUA), timeout=20) as r:
        return r.read()


def one(sym):
    q = urllib.parse.quote(sym + ".NS")
    for host in ("query1", "query2", "query1"):
        try:
            j = json.loads(yget(f"https://{host}.finance.yahoo.com/v8/finance/chart/{q}?interval=5m&range=1d"))
            m = j["chart"]["result"][0]["meta"]
            p, pc, t = float(m["regularMarketPrice"]), float(m.get("chartPreviousClose") or m.get("previousClose") or 0), int(m.get("regularMarketTime") or 0)
            if p > 0 and t > time.time() - 4 * 86400:   # skip stale quotes (e.g. symbols Yahoo stopped updating)
                return sym, [round(p, 2), round(pc, 2), t]
            return sym, None
        except Exception as e:
            if len(ERRS) < 5: ERRS.append(f"{sym}: {e}")
            time.sleep(1.0)
    return sym, None


import urllib.parse
out, newest = {}, 0
with ThreadPoolExecutor(max_workers=6) as ex:
    for sym, v in ex.map(one, syms):
        if v:
            out[sym] = v; newest = max(newest, v[2])
print("prices:", len(out)); print("errors:", ERRS)
if len(out) > 100:
    data = {"t": newest, "at": int(time.time()), "source": "Yahoo Finance (≈15 min delay)", "p": dict(sorted(out.items()))}
    try:
        old = json.load(open("live.json"))
    except Exception:
        old = None
    if not old or old.get("p") != data["p"]:
        with open("live.json", "w") as f:
            json.dump(data, f, separators=(",", ":")); f.write("\n")
        print("live.json updated", datetime.datetime.fromtimestamp(newest, datetime.timezone.utc))
    else:
        print("live.json unchanged")
