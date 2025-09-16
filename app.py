import streamlit as st
import pandas as pd
import numpy as np
import requests
import os
from datetime import datetime, timedelta

st.set_page_config(page_title="MIS Dashboard (India Startup News)", layout="wide")
st.title("📊 MIS Dashboard — India Startup & VC News Ticker")

# ----------------------
# API Key (use env var NEWSAPI_KEY, otherwise fallback)
# ----------------------
# Provided fallback key (you gave this). For security, prefer setting NEWSAPI_KEY as an environment variable.
FALLBACK_KEY = "881617db80914f0baab6c9c41bb3b918"
NEWSAPI_KEY = os.getenv("NEWSAPI_KEY", FALLBACK_KEY)

# ----------------------
# File upload: Excel/CSV
# ----------------------
uploaded_file = st.file_uploader("Upload your MIS Excel/CSV", type=["xlsx","xls","csv"])
df = None
if uploaded_file is not None:
    try:
        if uploaded_file.name.lower().endswith(".csv"):
            df = pd.read_csv(uploaded_file)
        else:
            df = pd.read_excel(uploaded_file)
    except Exception as e:
        st.error("Could not read the file. Make sure it's a valid Excel/CSV. Error: " + str(e))

if df is None:
    st.info("Upload a MIS file to see charts. A sample structure: first column categories (Total Revenue, Stores, Direct...), monthly columns named like Apr'24, May'24, etc.")
else:
    st.subheader("Raw Data Preview")
    st.dataframe(df.head(20))

    # Basic KPI extraction - try to find the Total Revenue row (assumes first column contains labels)
    label_col = df.columns[0]
    try:
        total_row = df[df[label_col].str.contains("Total Revenue", case=False, na=False)].iloc[0]
        st.metric("Total Revenue (sample)", value=f"{total_row.get('FY24', total_row.iloc[-1])}")
    except Exception:
        st.info("Could not auto-find 'Total Revenue'. You can still view charts below.")

    # Monthly trend: look for columns that look like months (e.g., Apr'24 or Apr_24)
    month_cols = [c for c in df.columns if (("'" in str(c)) or (any(m in str(c) for m in ['Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec','Jan','Feb','Mar'])))]
    if month_cols:
        st.subheader("Monthly Trend (first row assumed Total Revenue)")
        try:
            revenue_series = df.iloc[0][month_cols].astype(float)
            # Try parse to dates where possible (best-effort)
            revenue_series.index = pd.to_datetime([str(m).replace("'", ' ').strip() for m in month_cols], errors='coerce')
            revenue_series = revenue_series.sort_index()
            st.line_chart(revenue_series)
        except Exception:
            # fallback: plot by column order
            st.line_chart(df.iloc[0][month_cols])

    # Category breakdown for latest month available
    if month_cols:
        latest_month = month_cols[-1]
        st.subheader(f"Category Breakdown — {latest_month}")
        try:
            breakdown = df.set_index(label_col)[latest_month].dropna()
            st.bar_chart(breakdown)
        except Exception:
            st.info("Could not create breakdown. Check column names and data types.")

# ----------------------
# India-only News via NewsAPI (startup / funding / acquisition)
# ----------------------
st.markdown("---")
st.subheader("India Startup & VC — Live News Ticker (click a headline to open)")

def fetch_india_startup_news(api_key, page_size=30):
    url = "https://newsapi.org/v2/everything"
    # Query focused on funding, funding rounds, acquisition, raised, Series A/B/Seed, VC, investor, acquired, merger
    query = "(startup OR startups OR funding OR funded OR \"raised\" OR \"Series A\" OR \"Series B\" OR seed OR acquired OR acquisition OR \"acquired by\" OR \"merger\" OR \"mergers\" OR investor OR vc OR \"venture capital\") AND (India OR Indian OR Bengaluru OR Bangalore OR Mumbai OR Delhi OR Hyderabad OR Chennai OR Pune OR Gurgaon OR Gurugram)"
    params = {
        "q": query,
        "language": "en",
        "sortBy": "publishedAt",
        "pageSize": page_size,
        "apiKey": api_key
    }
    try:
        r = requests.get(url, params=params, timeout=10)
        data = r.json()
        articles = data.get("articles", [])
        results = []
        for a in articles:
            title = a.get("title", "").strip()
            url = a.get("url", "")
            src = a.get("source", {}).get("name", "")
            published = a.get("publishedAt", "")
            # Keep only those with title and url
            if title and url:
                results.append({"title": title, "url": url, "source": src, "publishedAt": published})
        return results
    except Exception as e:
        return []

# Fetch on each page load (NewsAPI free tier allows some requests). Display top 20.
articles = fetch_india_startup_news(NEWSAPI_KEY, page_size=20)

# Build HTML ticker text
if articles:
    # Create clickable HTML links
    parts = []
    for art in articles:
        # Format: [source] title (time)
        time_str = ""
        try:
            # show relative minutes/hours
            dt = datetime.fromisoformat(art['publishedAt'].replace('Z', '+00:00'))
            diff = datetime.utcnow() - dt
            mins = int(diff.total_seconds() // 60)
            if mins < 60:
                time_str = f"{mins}m ago"
            else:
                hrs = mins // 60
                time_str = f"{hrs}h ago"
        except Exception:
            time_str = ""
        part = f"<a href='{art['url']}' target='_blank' style='color:white;text-decoration:none;margin-right:40px;'>{art['source']}: {art['title']} {time_str}</a>"
        parts.append(part)
    news_html = " &#10072; ".join(parts)
else:
    news_html = "No India startup news available right now."

# Ticker CSS (fixed bottom)
st.markdown(f"""
    <style>
    .ticker {{
        position: fixed;
        bottom: 0;
        left: 0;
        width: 100%;
        background-color: #0b0b0b;
        color: white;
        padding: 8px 12px;
        font-size: 15px;
        font-weight: 600;
        overflow: hidden;
        white-space: nowrap;
        box-sizing: border-box;
        z-index: 9999;
    }}
    .ticker-text {{
        display: inline-block;
        padding-left: 100%;
        animation: ticker 45s linear infinite;
    }}
    @keyframes ticker {{
        0%   {{ transform: translateX(0%); }}
        100% {{ transform: translateX(-100%); }}
    }}
    a:hover {{ text-decoration: underline; }}
    </style>
    <div class="ticker"><div class="ticker-text">
        {news_html}
    </div></div>
""", unsafe_allow_html=True)

st.write('')  # spacer so content doesn't hide under ticker
