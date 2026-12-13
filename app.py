import streamlit as st
import pandas as pd
from math import comb
from collections import Counter
import requests
from io import StringIO
st.set_page_config(page_title="LI-PH",page_icon="📊",layout="wide")
st.title("LI-PH | Lotto Intelligence Philippines")
games={"Ultra Lotto":58,"Grand Lotto":55,"Super Lotto":49,"Megalotto":45}
game=st.selectbox("Lottery game",list(games))
n=games[game]
st.metric("Possible combinations",f"{comb(n,6):,}")
st.caption("Every individual combination has equal probability in a fair draw.")
st.link_button("Official PCSO results","https://www.pcso.gov.ph/SearchLottoResult.aspx")
st.info("Official automatic synchronization is not configured. Import a CSV of verified results to explore historical statistics.")
f=st.file_uploader("CSV with columns game,date,n1,n2,n3,n4,n5,n6",type="csv")
if f:
    try:
        df=pd.read_csv(f)
        cols=[f"n{i}" for i in range(1,7)]
        df=df[df.game.astype(str).str.contains(f"6/{n}",regex=False)].copy()
        df["date"]=pd.to_datetime(df.date,errors="raise")
        for c in cols:
            df[c]=pd.to_numeric(df[c],errors="raise")
        valid=df[cols].apply(lambda r: len(set(r))==6 and all(1<=x<=n and x==int(x) for x in r),axis=1)
        df=df[valid].drop_duplicates("date").sort_values("date",ascending=False)
        st.metric("Imported valid draws",len(df))
        if len(df):
            st.dataframe(df[["date"]+cols],hide_index=True)
            long=Counter(df[cols].to_numpy().flatten())
            short=Counter(df.head(30)[cols].to_numpy().flatten())
            stats=pd.DataFrame({"Number":range(1,n+1),"All draws":[long[i] for i in range(1,n+1)],"Recent 30":[short[i] for i in range(1,n+1)]})
            st.bar_chart(stats.set_index("Number"))
            st.caption("Descriptive frequencies only; not predictive. Imported records are not independently verified.")
    except Exception as e:
        st.error(f"Invalid CSV: {e}")
