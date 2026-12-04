"""Publish public end-of-day prices for ALL Indian listed stocks and ALL mutual funds.

stocks.json : every NSE equity's latest closing price (from the NSE daily bhavcopy)
mf.json     : every mutual fund scheme's latest NAV (from AMFI's NAVAll.txt)

Nothing personal goes in here: the files list the whole market, and each visitor's
own holdings stay in their browser / their own account. Each source is optional:
if one fails, the old file is kept.
"""
import csv, io, json, datetime, urllib.request, zipfile

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36",
      "Accept": "*/*", "Accept-Language": "en-US,en;q=0.9", "Referer": "https://www.nseindia.com/"}


def fetch(url, timeout=40):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def write(path, data):
    try:
        old = json.load(open(path))
    except Exception:
        old = None
    if old == data:
        print(path, "unchanged"); return
    with open(path, "w") as f:
        json.dump(data, f, separators=(",", ":"), ensure_ascii=False); f.write("\n")
    print(path, "updated")


today = datetime.datetime.now(IST).date()

# ---- stocks: NSE bhavcopy + BSE bhavcopy (try today and the previous few trading days) ----
KEEP = ("EQ", "BE", "BZ", "SM", "ST", "IV", "RR", "GB")   # equity, trade-for-trade, SME, InvITs, REITs, gold bonds
prices, names, isins, series, nse_date = {}, {}, {}, {}, ""
for back in range(0, 8):
    d = today - datetime.timedelta(days=back)
    if d.weekday() >= 5:
        continue
    url = f"https://nsearchives.nseindia.com/content/cm/BhavCopy_NSE_CM_0_0_0_{d:%Y%m%d}_F_0000.csv.zip"
    try:
        z = zipfile.ZipFile(io.BytesIO(fetch(url)))
        rows = list(csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]), encoding="utf-8")))
        p0, n0, i0, s0 = {}, {}, {}, {}
        for r in rows:
            sym, ser = (r.get("TckrSymb") or "").strip(), (r.get("SctySrs") or "").strip()
            if not sym or ser not in KEEP:
                continue
            try:
                p = float(r.get("ClsPric") or r.get("LastPric") or 0)
            except ValueError:
                continue
            if p > 0 and (sym not in p0 or ser == "EQ"):
                p0[sym] = round(p, 2); n0[sym] = (r.get("FinInstrmNm") or "").strip()[:60]
                if ser != "EQ": s0[sym] = ser
                isin = (r.get("ISIN") or "").strip()
                if isin: i0[isin] = sym
        if len(p0) > 500:
            prices, names, isins, series, nse_date = p0, n0, i0, s0, d.isoformat()
            print("NSE", d, len(p0)); break
    except Exception as e:
        print("NSE", d, "failed:", e)

# BSE: adds shares that are listed only on BSE (key "BSE:<scrip code>"), and BSE ISINs
bse_date, bse_n = "", 0
BUA = dict(UA, Referer="https://www.bseindia.com/", Origin="https://www.bseindia.com")
for back in range(0, 8):
    d = today - datetime.timedelta(days=back)
    if d.weekday() >= 5:
        continue
    try:
        req = urllib.request.Request(f"https://www.bseindia.com/download/BhavCopy/Equity/BhavCopy_BSE_CM_0_0_0_{d:%Y%m%d}_F_0000.CSV", headers=BUA)
        with urllib.request.urlopen(req, timeout=40) as r:
            txt = r.read().decode("utf-8", "replace")
        rows = list(csv.DictReader(io.StringIO(txt)))
        if len(rows) < 500:
            print("BSE", d, "too few rows", len(rows)); continue
        for r in rows:
            isin = (r.get("ISIN") or "").strip()
            code, sym = (r.get("FinInstrmId") or "").strip(), (r.get("TckrSymb") or "").strip()
            try:
                p = float(r.get("ClsPric") or r.get("LastPric") or 0)
            except ValueError:
                continue
            if p <= 0 or not code:
                continue
            if isin and isin in isins:
                continue                       # also on NSE: keep the NSE price
            key = "BSE:" + code
            prices[key] = round(p, 2); names[key] = ((r.get("FinInstrmNm") or "").strip() or sym)[:60] + (f" ({sym})" if sym else "")
            if isin: isins[isin] = key
            bse_n += 1
        bse_date = d.isoformat(); print("BSE", d, "BSE-only:", bse_n); break
    except Exception as e:
        print("BSE", d, "failed:", e)

if len(prices) > 500:
    write("stocks.json", {"date": nse_date or bse_date, "bse_date": bse_date, "source": "NSE + BSE bhavcopy",
                          "p": dict(sorted(prices.items())), "n": dict(sorted(names.items())),
                          "i": dict(sorted(isins.items())), "s": dict(sorted(series.items()))})

# ---- mutual funds: AMFI NAVAll.txt ----
for url in ("https://portal.amfiindia.com/spages/NAVAll.txt", "https://www.amfiindia.com/spages/NAVAll.txt"):
    try:
        txt = fetch(url).decode("utf-8", "replace")
        schemes, latest, isinmap = [], "", {}
        for line in txt.splitlines():
            parts = line.split(";")
            if len(parts) < 6 or not parts[0].strip().isdigit():
                continue
            if len(parts) >= 8:   # newer layout: code;isin;isin;name;plan;option;nav;date
                code, nav, dt = parts[0].strip(), parts[6].strip(), parts[7].strip()
                name = " - ".join(x.strip() for x in parts[3:6] if x.strip() and x.strip() != "-")
            else:
                code, name, nav, dt = parts[0].strip(), parts[3].strip(), parts[4].strip(), parts[5].strip()
            try:
                navf = float(nav)
                iso = datetime.datetime.strptime(dt, "%d-%b-%Y").date().isoformat()
            except ValueError:
                continue
            schemes.append([int(code), name[:110], navf, dt])
            for isin in (parts[1].strip(), parts[2].strip()):
                if len(isin) == 12 and isin.startswith("INF"):
                    isinmap[isin] = int(code)
            latest = max(latest, iso)
        # keep the previous NAV so the site can show each fund's daily change
        try:
            old = {r[0]: r for r in json.load(open("mf.json")).get("s", [])}
        except Exception:
            old = {}
        for r in schemes:
            o = old.get(r[0])
            if o and o[3] != r[3]:
                r.append(o[2])                      # NAV changed date: yesterday's NAV is the old one
            elif o and len(o) > 4:
                r.append(o[4])                      # same date as before: keep the stored previous NAV
                print("AMFI", url, "schemes:", len(schemes), "bytes:", len(txt))
        if not schemes:
            print("sample:", [l[:160] for l in txt.splitlines()[:8]])
        if len(schemes) > 1000:
            write("mf.json", {"date": latest, "source": "AMFI", "s": schemes})
            write("mfisin.json", isinmap)
            break
    except Exception as e:
        print("AMFI", url, "failed:", e)
