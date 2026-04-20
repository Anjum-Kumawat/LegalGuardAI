# app/ui_common.py — Shared UI components used across all pages

import streamlit as st


SHARED_CSS = """
<style>
    .stApp { background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%); }
    #MainMenu, footer {visibility: hidden;}

    header[data-testid="stHeader"] {
        background: rgba(0, 0, 0, 0);
    }

    [data-testid="stSidebarNav"] {
        display: none !important;
    }

    .hero {
        background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 50%, #ec4899 100%);
        padding: 2rem; border-radius: 16px; margin-bottom: 2rem;
        text-align: center; box-shadow: 0 20px 60px rgba(99, 102, 241, 0.3);
    }
    .hero h1 { color: white; font-size: 2.5rem; font-weight: 800; margin: 0; letter-spacing: -0.02em; }
    .hero p  { color: rgba(255,255,255,0.9); margin-top: 0.5rem; }

    .stTextInput > div > div > input {
        background-color: #1e293b; color: white;
        border: 2px solid #334155; border-radius: 12px;
        padding: 0.9rem 1.2rem; font-size: 1rem; transition: all 0.2s;
    }
    .stTextInput > div > div > input:focus {
        border-color: #6366f1; box-shadow: 0 0 0 3px rgba(99,102,241,0.2);
    }

    .stButton > button {
        background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%);
        color: white; border: none; border-radius: 12px;
        padding: 0.9rem 2rem; font-weight: 600; font-size: 1rem;
        transition: all 0.2s; box-shadow: 0 4px 15px rgba(99,102,241,0.3);
    }
    .stButton > button:hover { transform: translateY(-2px); box-shadow: 0 8px 25px rgba(99,102,241,0.4); }

    .stDownloadButton > button {
        background: linear-gradient(135deg, #22c55e 0%, #16a34a 100%);
        color: white; border: none; border-radius: 12px;
        padding: 0.9rem 2rem; font-weight: 600; font-size: 1rem;
        box-shadow: 0 4px 15px rgba(34,197,94,0.3);
    }

    [data-testid="stMetric"] {
        background: rgba(30, 41, 59, 0.6); backdrop-filter: blur(10px);
        padding: 1.5rem; border-radius: 16px;
        border: 1px solid rgba(148, 163, 184, 0.1); transition: transform 0.2s;
    }
    [data-testid="stMetric"]:hover { transform: translateY(-4px); border-color: rgba(99, 102, 241, 0.3); }
    [data-testid="stMetricValue"] { font-size: 2.5rem !important; font-weight: 800 !important; }
    [data-testid="stMetricLabel"] { font-size: 0.95rem !important; font-weight: 500 !important; opacity: 0.8; }

    .streamlit-expanderHeader {
        background: rgba(30, 41, 59, 0.6) !important;
        border-radius: 12px !important;
        border: 1px solid rgba(148, 163, 184, 0.1) !important;
        font-weight: 500 !important;
    }

    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0f172a 0%, #1e293b 100%);
        border-right: 1px solid rgba(148, 163, 184, 0.1);
    }

    .stAlert { border-radius: 12px; border: none; padding: 1rem 1.25rem; }
    hr { border-color: rgba(148, 163, 184, 0.15) !important; }

    .section-title { font-size: 1.5rem; font-weight: 700; color: white; margin: 2rem 0 1rem 0; }

    .pill {
        display: inline-block; padding: 0.25rem 0.75rem;
        border-radius: 999px; font-size: 0.8rem; font-weight: 600;
        margin-right: 0.5rem; margin-bottom: 0.25rem;
    }
    .pill-red    { background: rgba(239, 68, 68, 0.2);  color: #fca5a5; border: 1px solid rgba(239, 68, 68, 0.4); }
    .pill-yellow { background: rgba(245, 158, 11, 0.2); color: #fcd34d; border: 1px solid rgba(245, 158, 11, 0.4); }
    .pill-green  { background: rgba(34, 197, 94, 0.2);  color: #86efac; border: 1px solid rgba(34, 197, 94, 0.4); }
    .pill-blue   { background: rgba(99, 102, 241, 0.2); color: #a5b4fc; border: 1px solid rgba(99, 102, 241, 0.4); }
    .pill-purple { background: rgba(168, 85, 247, 0.2); color: #d8b4fe; border: 1px solid rgba(168, 85, 247, 0.4); }

    .keyword-tag {
        display: inline-block;
        background: rgba(239, 68, 68, 0.15); color: #fca5a5;
        padding: 0.2rem 0.6rem; border-radius: 6px;
        font-family: 'Courier New', monospace; font-size: 0.85rem;
        margin: 0.2rem 0.3rem 0.2rem 0;
        border: 1px solid rgba(239, 68, 68, 0.3);
    }

    .citation-highlight {
        background: rgba(239, 68, 68, 0.25); color: #fecaca;
        padding: 1px 4px; border-radius: 3px;
        font-weight: 600; border-bottom: 2px solid #ef4444;
    }
    .citation-highlight-search {
        background: rgba(245, 158, 11, 0.35); color: #fde68a;
        padding: 1px 4px; border-radius: 3px; font-weight: 600;
    }

    .score-card {
        background: linear-gradient(135deg, rgba(99,102,241,0.15) 0%, rgba(139,92,246,0.15) 100%);
        border: 2px solid rgba(99,102,241,0.3);
        border-radius: 20px; padding: 2rem; text-align: center;
        margin-bottom: 1.5rem;
    }
    .score-grade { font-size: 6rem; font-weight: 900; line-height: 1; margin: 0; letter-spacing: -0.03em; }
    .score-number { font-size: 1.5rem; color: rgba(255,255,255,0.8); margin-top: 0.25rem; font-weight: 600; }
    .score-desc { font-size: 1.1rem; color: rgba(255,255,255,0.7); margin-top: 0.75rem; }

    .history-item {
        background: rgba(30,41,59,0.5);
        border: 1px solid rgba(148,163,184,0.15);
        border-radius: 10px; padding: 0.75rem;
        margin-bottom: 0.5rem; font-size: 0.85rem;
    }

    .clause-quote {
        background: rgba(15, 23, 42, 0.6);
        border-left: 3px solid #6366f1;
        padding: 0.75rem 1rem; border-radius: 6px;
        color: #e2e8f0; margin: 0.5rem 0; line-height: 1.6;
    }
</style>
"""


def apply_shared_styles():
    st.markdown(SHARED_CSS, unsafe_allow_html=True)


def render_sidebar_nav():
    """Renders consistent navigation links in the sidebar."""
    with st.sidebar:
        st.markdown("### ⚖️ LegalGuard AI")
        st.caption("Navigation")

        st.page_link("dashboard.py",                           label="🏠 Home · Audit",         use_container_width=True)
        st.page_link("pages/1_📊_Compare_Sites.py",            label="📊 Compare Sites",        use_container_width=True)
        st.page_link("pages/2_📈_Dataset_Statistics.py",       label="📈 Dataset Statistics",   use_container_width=True)
        st.page_link("pages/3_📚_Keyword_Library.py",          label="📚 Keyword Library",      use_container_width=True)
        st.page_link("pages/4_💬_Chat_With_Policy.py",         label="💬 Chat with Policy",     use_container_width=True)
        st.page_link("pages/5_🏆_Benchmark.py",                label="🏆 Benchmark",            use_container_width=True)

        st.divider()
