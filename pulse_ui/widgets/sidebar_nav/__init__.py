from pathlib import Path

import streamlit as st

_HERE = Path(__file__).parent
_LOGO_LINK = "https://www3.cs.stonybrook.edu/~icdm2025/"


def sidebar_nav(pages: list[st.Page]) -> None:
    """The ICDM 2025 logo, a link to each page, and a divider evenly spaced between the links and what follows."""
    st.html(_HERE / "style.css")
    st.image(_HERE / "icdm2025logo.png", alt="ICDM 2025", width="stretch", link=_LOGO_LINK)
    for page in pages:
        st.page_link(page)
    with st.container(key="sidebar_nav_divider"):
        st.divider()
