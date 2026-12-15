"""Reusable Streamlit UI helpers."""
import streamlit as st

CSS = """
<style>
.block-container {padding-top: 2rem; max-width: 1100px;}
.sm-card {border:1px solid #d9e2ec; border-radius:10px; padding:1rem 1.2rem; background:#f8fafc;}
.sm-eq {font-size:2.2rem; font-family: 'Cambria Math','Times New Roman',serif; text-align:center;
        padding:1.2rem; border-radius:12px; background:#eef4ff; border:1px solid #c7d7fe; color:#1e3a8a;}
.sm-good {border-left:6px solid #16a34a; background:#f0fdf4; padding:.8rem 1rem; border-radius:6px;}
.sm-bad  {border-left:6px solid #dc2626; background:#fef2f2; padding:.8rem 1rem; border-radius:6px;}
.sm-hint {border-left:6px solid #d97706; background:#fffbeb; padding:.8rem 1rem; border-radius:6px;}
.sm-badge {display:inline-block; padding:.15rem .6rem; border-radius:999px; background:#e0e7ff;
           color:#3730a3; font-size:.8rem; margin-right:.3rem;}
</style>
"""


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def equation_card(text: str) -> None:
    st.markdown(f"<div class='sm-eq'>{text}</div>", unsafe_allow_html=True)


def callout(kind: str, html: str) -> None:
    st.markdown(f"<div class='sm-{kind}'>{html}</div>", unsafe_allow_html=True)


def badge(text: str) -> str:
    return f"<span class='sm-badge'>{text}</span>"
