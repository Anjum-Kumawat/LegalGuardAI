import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import streamlit as st
import html
from datetime import datetime
from inference.chat_engine import answer_question, PRESET_QUESTIONS
from ui_common import apply_shared_styles, render_sidebar_nav

st.set_page_config(page_title="Chat with Policy · LegalGuard AI", page_icon="💬", layout="wide")

apply_shared_styles()
render_sidebar_nav()

# Custom CSS for chat page
st.markdown("""
<style>
    .chat-msg-user {
        background: linear-gradient(135deg, rgba(99,102,241,0.2) 0%, rgba(139,92,246,0.2) 100%);
        border: 1px solid rgba(99,102,241,0.4);
        border-radius: 16px 16px 4px 16px;
        padding: 1rem 1.25rem;
        margin: 0.75rem 0 0.75rem 20%;
        color: #e2e8f0;
        line-height: 1.5;
    }
    .chat-msg-bot {
        background: rgba(30,41,59,0.6);
        border: 1px solid rgba(148,163,184,0.15);
        border-left: 4px solid #6366f1;
        border-radius: 16px 16px 16px 4px;
        padding: 1.25rem;
        margin: 0.75rem 20% 0.75rem 0;
        color: #e2e8f0;
        line-height: 1.6;
    }
    .chat-msg-bot strong { color: #a5b4fc; }

    .citation-card {
        background: rgba(15,23,42,0.7);
        border: 1px solid rgba(148,163,184,0.15);
        border-radius: 10px;
        padding: 0.9rem 1rem;
        margin: 0.5rem 0;
        font-size: 0.9rem;
    }
    .citation-card-violation { border-left: 3px solid #ef4444; }
    .citation-card-caution   { border-left: 3px solid #f59e0b; }
    .citation-card-compliant { border-left: 3px solid #22c55e; }
    .citation-label {
        font-size: 0.75rem;
        font-weight: 700;
        padding: 0.15rem 0.5rem;
        border-radius: 6px;
        margin-right: 0.5rem;
    }
    .label-violation { background: rgba(239,68,68,0.2); color: #fca5a5; }
    .label-caution   { background: rgba(245,158,11,0.2); color: #fcd34d; }
    .label-compliant { background: rgba(34,197,94,0.2); color: #86efac; }

    .preset-btn > button {
        background: rgba(99,102,241,0.15) !important;
        color: #a5b4fc !important;
        border: 1px solid rgba(99,102,241,0.35) !important;
        border-radius: 10px !important;
        padding: 0.7rem 1rem !important;
        font-weight: 500 !important;
        font-size: 0.9rem !important;
        box-shadow: none !important;
        text-align: left !important;
    }
    .preset-btn > button:hover {
        background: rgba(99,102,241,0.3) !important;
        transform: translateY(-1px);
    }

    .policy-summary-card {
        background: rgba(30,41,59,0.6);
        border: 1px solid rgba(148,163,184,0.15);
        border-radius: 12px;
        padding: 1rem 1.25rem;
        margin-bottom: 1rem;
    }
</style>
""", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════
# HERO
# ═══════════════════════════════════════════════════════════
st.markdown("""
<div class="hero">
    <h1>💬 Chat with Policy</h1>
    <p>Ask questions in plain English about the last audited policy</p>
</div>
""", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════
# SESSION STATE CHECKS
# ═══════════════════════════════════════════════════════════
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []   # list of {"role": "user"/"bot", "content": str, "citations": [...]}
if "chat_backend" not in st.session_state:
    st.session_state.chat_backend = "local"

# Sidebar additions
with st.sidebar:
    st.markdown("#### 🤖 Backend")
    backend = st.radio(
        "Answer engine",
        options=["local", "claude"],
        index=0 if st.session_state.chat_backend == "local" else 1,
        format_func=lambda b: "🆓 Local (offline, free)" if b == "local" else "⚡ Claude API (needs key)",
        label_visibility="collapsed",
        key="backend_choice",
    )
    st.session_state.chat_backend = backend

    if backend == "claude":
        if not os.environ.get("ANTHROPIC_API_KEY"):
            st.warning("⚠️ No `ANTHROPIC_API_KEY` found. Will fall back to local.")
        else:
            st.success("✅ API key detected.")

    st.divider()

    if st.session_state.chat_history:
        if st.button("🗑️ Clear Chat", use_container_width=True):
            st.session_state.chat_history = []
            st.rerun()

# ═══════════════════════════════════════════════════════════
# CHECK IF WE HAVE A POLICY LOADED
# ═══════════════════════════════════════════════════════════
report = st.session_state.get("last_report")

if report is None:
    st.warning("⚠️ No policy loaded. Run an audit on the **Home** page first.")
    st.page_link("dashboard.py", label="🏠 Go to Home · Audit", use_container_width=True)
    st.stop()

# Show which policy we're chatting about
st.markdown(f"""
<div class="policy-summary-card">
    <b>💬 Chatting about:</b> <code>{st.session_state.get("last_url", "unknown")}</code><br>
    <b>🌍 Region:</b> {st.session_state.get("last_region", "?")}  ·
    <b>📊 Grade:</b> <span style="color:{report['score']['color']}">{report['score']['emoji']} {report['score']['grade']}</span>  ·
    <b>📋 Clauses analysed:</b> {report['total_clauses']}
</div>
""", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════
# HELPER TO RENDER A CITATION CARD
# ═══════════════════════════════════════════════════════════
def render_citation(c):
    label_class = f"label-{c['tab']}"
    card_class = f"citation-card-{c['tab']}"

    matched_html = ""
    if c["matched_phrases"]:
        phrases = " · ".join([f"<i>{html.escape(p)}</i>" for p in c["matched_phrases"][:3]])
        matched_html = f"<br><small>🔎 Keywords: {phrases}</small>"

    st.markdown(f"""
<div class="citation-card {card_class}">
    <span class="citation-label {label_class}">{c['emoji']} {c['label']}</span>
    <b>[{c['index']}]</b> <b>{html.escape(c['category'])}</b>
    · AI {c['confidence']}% · <small>{html.escape(c['regulation'])}</small>
    <br><br>
    <span style="color:#cbd5e1">"{html.escape(c['text'])}"</span>
    {matched_html}
</div>
    """, unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════
# QUICK QUESTIONS
# ═══════════════════════════════════════════════════════════
st.markdown("### 🚀 Quick questions")

cols = st.columns(4)
for i, question in enumerate(PRESET_QUESTIONS):
    with cols[i % 4]:
        # Give each button a unique key
        if st.button(question, key=f"preset_{i}", use_container_width=True):
            # Add user question to history
            st.session_state.chat_history.append({
                "role": "user",
                "content": question,
            })
            # Get answer
            with st.spinner("🤔 Searching the policy..."):
                result = answer_question(
                    question=question,
                    clauses=report["flagged"],
                    policy_text=report.get("english_text", ""),
                    backend=st.session_state.chat_backend,
                )
            st.session_state.chat_history.append({
                "role": "bot",
                "content": result["answer"],
                "citations": result["citations"],
                "backend": result["backend"],
            })
            st.rerun()

st.divider()

# ═══════════════════════════════════════════════════════════
# CHAT HISTORY DISPLAY
# ═══════════════════════════════════════════════════════════
if st.session_state.chat_history:
    st.markdown("### 💬 Conversation")
    for msg in st.session_state.chat_history:
        if msg["role"] == "user":
            st.markdown(
                f'<div class="chat-msg-user">👤 {html.escape(msg["content"])}</div>',
                unsafe_allow_html=True,
            )
        else:
            # Render the bot's answer (it uses markdown so no escaping)
            backend_badge = "🤖 local" if msg.get("backend") == "local" else "⚡ Claude"
            st.markdown(
                f'<div class="chat-msg-bot"><small style="opacity:0.6">{backend_badge}</small><br>{msg["content"]}</div>',
                unsafe_allow_html=True,
            )

            # Citations
            if msg.get("citations"):
                with st.expander(f"📑 Supporting clauses ({len(msg['citations'])})", expanded=False):
                    for c in msg["citations"]:
                        render_citation(c)

# ═══════════════════════════════════════════════════════════
# FREE-FORM INPUT
# ═══════════════════════════════════════════════════════════
st.divider()
st.markdown("### ❓ Ask your own question")

with st.form("chat_form", clear_on_submit=True):
    col_input, col_btn = st.columns([5, 1])
    with col_input:
        user_question = st.text_input(
            "Question",
            placeholder="e.g. Can they track me across websites?",
            label_visibility="collapsed",
        )
    with col_btn:
        submit = st.form_submit_button("💬 Ask", use_container_width=True, type="primary")

if submit and user_question and user_question.strip():
    st.session_state.chat_history.append({
        "role": "user",
        "content": user_question.strip(),
    })
    with st.spinner("🤔 Searching the policy..."):
        result = answer_question(
            question=user_question.strip(),
            clauses=report["flagged"],
            policy_text=report.get("english_text", ""),
            backend=st.session_state.chat_backend,
        )
    st.session_state.chat_history.append({
        "role": "bot",
        "content": result["answer"],
        "citations": result["citations"],
        "backend": result["backend"],
    })
    st.rerun()

# ═══════════════════════════════════════════════════════════
# TIPS AT BOTTOM
# ═══════════════════════════════════════════════════════════
if not st.session_state.chat_history:
    st.info("""
💡 **How this works:**

- **Local backend (default)**: Uses keyword + category matching to retrieve the most relevant clauses from the audited policy, then generates a structured answer. Works offline.
- **Claude backend**: Sends the retrieved clauses + your question to Anthropic's Claude API for a more natural answer. Requires setting the `ANTHROPIC_API_KEY` environment variable.

Try asking:
- *"Does this policy sell my data?"*
- *"How long is my data kept?"*
- *"What happens if I delete my account?"*
- *"Can they change the policy whenever they want?"*
    """)
