import streamlit as st
import pandas as pd
import requests
import re
from bs4 import BeautifulSoup
from collections import Counter
from datetime import datetime
from zoneinfo import ZoneInfo
from math import comb
URL="https://www.pcso.gov.ph/SearchLottoResult.aspx"
GAMES={"Ultra Lotto 6/58":58,"Grand Lotto 6/55":55,"Super Lotto 6/49":49,"Megalotto 6/45":45}
st.set_page_config(page_title="LI-PH",page_icon="📊",layout="wide")
@st.cache_data(ttl=900)
def fetch_official():
    r=requests.get(URL,timeout=25,headers={"User-Agent":"LI-PH historical results dashboard"})
    r.raise_for_status()
    rows={}
    for tr in BeautifulSoup(r.text,"html.parser").select("tr"):
        cells=[c.get_text(" ",strip=True) for c in tr.find_all("td",recursive=False)]
        if len(cells)<3: continue
        m=re.search(r"6/(58|55|49|45)\b",cells[0])
        if not m: continue
        n=int(m.group(1))
        nums=tuple(sorted(map(int,re.findall(r"\d+",cells[1]))))
        if len(nums)!=6 or len(set(nums))!=6 or min(nums)<1 or max(nums)>n: continue
        date=pd.to_datetime(cells[2],format="%m/%d/%Y",errors="coerce")
        if pd.isna(date): continue
        key=(n,date)
        if key in rows and rows[key]!=nums: raise ValueError("Conflicting official records")
        rows[key]=nums
    if not rows: raise ValueError("No valid official result rows returned")
    return [(n,d,nums) for (n,d),nums in rows.items()],datetime.now(ZoneInfo("Asia/Manila"))
@st.cache_data(ttl=900)
def fetch_archive():
    url="https://huggingface.co/datasets/lottotayo/pcso-lotto-results/resolve/main/draws.csv"
    from io import StringIO
    response=requests.get(url,timeout=35)
    response.raise_for_status()
    df=pd.read_csv(StringIO(response.text),dtype=str)
    rows={}
    for row in df.to_dict("records"):
        if row["game"] not in ("6-58","6-55","6-49","6-45"): continue
        n=int(row["game"].split("-")[1])
        try:
            date=pd.to_datetime(row["draw_date"],format="%Y-%m-%d")
            nums=tuple(sorted(int(row[f"n{i}"]) for i in range(1,7)))
        except (ValueError,TypeError): continue
        if len(set(nums))!=6 or min(nums)<1 or max(nums)>n or pd.isna(date): continue
        key=(n,date)
        if key in rows and rows[key]!=nums: raise ValueError("Conflicting archive rows")
        rows[key]=nums
    if not rows: raise ValueError("Empty archive")
    return [(n,d,nums) for (n,d),nums in rows.items()]
st.title("LI-PH | Lotto Intelligence Philippines")
game=st.selectbox("Lottery game",list(GAMES))
n=GAMES[game]
st.metric("Possible combinations",f"{comb(n,6):,}")
st.caption("Every specific combination has equal probability in a fair draw.")
st.link_button("Official PCSO source",URL)
if st.button("Refresh results"):
    fetch_official.clear()
    fetch_archive.clear()
official={}
archive={}
errors=[]
try:
    data,_=fetch_official()
    official={(g,d):nums for g,d,nums in data}
except Exception as e:
    errors.append("PCSO: "+type(e).__name__+": "+str(e)[:180])
try:
    archive={(g,d):nums for g,d,nums in fetch_archive()}
except Exception as e:
    errors.append("Archive: "+type(e).__name__+": "+str(e)[:180])
merged={**archive,**official}
if merged:
    st.session_state["snapshot"]=(merged,official,datetime.now(ZoneInfo("Asia/Manila")))
elif "snapshot" not in st.session_state:
    st.error("Both sources unavailable.")
    st.write(errors)
    st.stop()
else:
    st.warning("Showing last successful session snapshot.")
merged,official,stamp=st.session_state["snapshot"]
records=[(g,d,nums) for (g,d),nums in merged.items()]
if errors:
    st.warning("One or more sources unavailable. Archive records are not independently verified.")
    with st.expander("Connection diagnostics"):
        st.write(errors)
st.caption("Historical archive: Lotto Tayo (lottotayo.ph), CC BY 4.0.")
st.link_button("Historical data source","https://huggingface.co/datasets/lottotayo/pcso-lotto-results")
st.caption("Last dashboard data load: "+stamp.strftime("%Y-%m-%d %H:%M:%S PHT"))
st.caption("Sources are checked on page interaction or reopening after the 15-minute cache expires.")
draws=sorted([(d,nums) for g,d,nums in records if g==n],reverse=True)
if not draws:
    st.warning("No official records for this game in the current response.")
    st.stop()
st.subheader("Latest available result")
st.caption("Direct PCSO match" if (n,draws[0][0]) in official else "Third-party archive — not independently verified")
st.write(draws[0][0].strftime("%B %d, %Y"))
for col,num in zip(st.columns(6),draws[0][1]):
    col.metric("Number",f"{num:02d}")
st.metric("Available official draws",len(draws))
st.caption("Coverage is limited to available source records; historical archive begins in 2024.")
counts=Counter(x for _,nums in draws for x in nums)
recent=Counter(x for _,nums in draws[:30] for x in nums)
st.subheader("Historical frequency heatmap")
for start in range(1,n+1,8):
    for col,num in zip(st.columns(8),range(start,min(start+8,n+1))):
        shade=counts[num]/max(counts.values())
        col.markdown(f'<div style="background:rgba(0,150,136,{0.12+0.7*shade});padding:10px;text-align:center;border-radius:8px"><b>{num:02d}</b><br>{counts[num]} draws</div>',unsafe_allow_html=True)
st.bar_chart(pd.DataFrame({"All available": [counts[i] for i in range(1,n+1)],"Recent 30":[recent[i] for i in range(1,n+1)]},index=range(1,n+1)))
st.subheader("Historical draw records")
st.dataframe(pd.DataFrame([{"Date":d.date(),"Source":"PCSO direct" if (n,d) in official else "Third-party archive","Numbers":" - ".join(f"{x:02d}" for x in nums)} for d,nums in draws]),hide_index=True)
st.subheader("Randomness benchmark")
st.write(f"Expected matches for any fixed six-number sample: {36/n:.3f} per draw.")
st.caption("Historical frequency and balanced patterns do not improve the probability of any individual combination. Model performance history requires a larger persistent archive and is not yet configured.")
