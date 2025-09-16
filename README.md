MIS Dashboard (India Startup News)
---------------------------------

How to run locally:
1) (Optional) Create virtual env:
   python -m venv .venv
   source .venv/bin/activate   # Windows: .venv\Scripts\activate

2) Install dependencies:
   pip install -r requirements.txt

3) Run:
   streamlit run app.py

Notes:
- The app reads NEWSAPI_KEY from environment variable NEWSAPI_KEY if present.
- If NEWSAPI_KEY is not set, a fallback key provided during setup is used.
- For production, set the API key as an environment variable on Streamlit Cloud or your host.
- This dashboard is India-focused: the NewsAPI query filters for India-related startup/VC terms.
