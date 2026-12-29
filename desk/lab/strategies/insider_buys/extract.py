"""Keeps the insider buys of the stocks in the price file. python3 -I extract.py insider-trades.csv filings.csv.gz PRICES.csv buys.csv.gz
Source: Arkanum Data (arkanumdata.com), US Insider Trades (SEC Form 4), CC BY-NC 4.0, made from the SEC's public files."""
import sys, pandas as pd
src, fil, pr, out = sys.argv[1:5]
t = pd.read_csv(src, dtype=str); t = t[(t.transaction == "buy") & t.value_over_2b_check_filing.isna() & (t.filing_date >= "2013-01-01") & (t.filing_date <= "2018-02-28")].copy()
f = pd.read_csv(fil, dtype=str).drop_duplicates("symbol"); names = set(pd.read_csv(pr, usecols=["Name"]).Name); f = f[f.symbol.isin(names)]; f["cik"] = f.cik.astype(int)
f = f.sort_values("symbol").drop_duplicates("cik")   # one share class per company
t["cik"] = t.company_cik.astype(int); t = t.merge(f[["symbol", "cik"]], on="cik"); t["value_usd"] = pd.to_numeric(t.value_usd, errors="coerce")
r = t.role.fillna("").str.upper(); t["chief"] = r.str.contains(r"\bCEO\b|\bCFO\b|CHIEF EXECUTIVE|CHIEF FINANCIAL|PRINCIPAL EXECUTIVE|PRINCIPAL FINANCIAL", regex=True)
t = t.dropna(subset=["value_usd"]).drop_duplicates(["accession_number", "insider_cik"])[["symbol", "cik", "filing_date", "trade_date", "insider_cik", "chief", "value_usd", "accession_number"]].sort_values(["symbol", "filing_date", "accession_number", "insider_cik"])
t.to_csv(out, index=False); print(len(t), "buys,", t.symbol.nunique(), "stocks,", int(t.chief.sum()), "by a chief")
