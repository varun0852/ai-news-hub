"""Mobile-friendly Streamlit dashboard for AI News Hub."""

from __future__ import annotations

import os

import requests
import streamlit as st
from streamlit_autorefresh import st_autorefresh


API_URL = os.getenv("API_URL", "http://localhost:8000").rstrip("/")
API_KEY = os.getenv("API_KEY", "")

st.set_page_config(
    page_title="AI News Hub",
    page_icon="AI",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
    .block-container { padding-top: 1rem; max-width: 1100px; }
    .article-card {
        border: 1px solid rgba(128,128,128,.25);
        border-radius: 12px;
        padding: 1rem;
        margin-bottom: 1rem;
    }
    @media (max-width: 700px) {
        .block-container { padding: 0.75rem; }
        .article-card { padding: 0.75rem; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st_autorefresh(interval=30_000, limit=None, key="ai-news-hub-refresh")
st.title("AI News Hub")
st.caption("Updates automatically every 30 seconds")


def load_articles() -> tuple[list[dict], str | None]:
    try:
        response = requests.get(
            f"{API_URL}/articles",
            headers={"X-API-Key": API_KEY},
            timeout=10,
        )
        response.raise_for_status()
        return response.json().get("articles", []), None
    except (requests.RequestException, ValueError) as exc:
        return [], f"Unable to reach the API: {exc}"


articles, error = load_articles()
if error:
    st.error(error)
else:
    st.metric("Collected articles", len(articles))
    if not articles:
        st.info("No articles collected yet.")

    for article in articles:
        source = article.get("source_name", "Unknown source")
        title = article.get("title", "Untitled")
        with st.container():
            st.markdown('<div class="article-card">', unsafe_allow_html=True)
            st.subheader(title)
            st.caption(f"{source} · {article.get('collected_at', '')}")
            status = article.get("publishing_status", "pending")
            st.write(f"Publishing status: **{status}**")
            if article.get("summary"):
                st.write(article["summary"])
            elif article.get("description"):
                st.write(article["description"])
            if article.get("wordpress_url"):
                st.link_button("View WordPress post", article["wordpress_url"])
            st.link_button("View original source", article["link"])
            with st.expander("Details"):
                st.write(f"Source RSS: {article['source_url']}")
                st.write(f"Email status: {article.get('email_status', 'pending')}")
                if article.get("seo_title"):
                    st.write(f"SEO title: {article['seo_title']}")
                if article.get("seo_description"):
                    st.write(f"SEO description: {article['seo_description']}")
            st.markdown("</div>", unsafe_allow_html=True)
