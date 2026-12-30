import streamlit as st


CSS = """
<style>
:root {
  --apollo-bg: #0b1220;
  --apollo-panel: #111827;
  --apollo-panel-2: #172033;
  --apollo-blue: #5b8cff;
  --apollo-violet: #8b7cf6;
  --apollo-text: #e5edf7;
}
[data-testid="stAppViewContainer"] {
  background: radial-gradient(circle at top right, #18264a 0, #0b1220 38%, #080d17 100%);
  color: var(--apollo-text);
}
[data-testid="stSidebar"] {
  background: #080f1d;
  border-right: 1px solid rgba(148, 163, 184, 0.12);
}
[data-testid="stSidebar"] [role="radiogroup"] label {
  border-radius: 10px;
  padding: 4px 8px;
  margin: 2px 0;
}
[data-testid="stMetric"] {
  background: linear-gradient(145deg, rgba(23,32,51,.95), rgba(17,24,39,.95));
  border: 1px solid rgba(148,163,184,.12);
  border-radius: 14px;
  padding: 14px;
}
.apollo-card {
  background: rgba(17,24,39,.82);
  border: 1px solid rgba(148,163,184,.12);
  border-radius: 14px;
  padding: 16px;
  margin-bottom: 10px;
}
.apollo-muted { color: #9fb0c7; }
</style>
"""


def apply_style():
    st.set_page_config(
        page_title="APOLLO",
        page_icon="A",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    st.markdown(CSS, unsafe_allow_html=True)
