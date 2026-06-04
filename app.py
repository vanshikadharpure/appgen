import streamlit as st
import json
from pipeline import run_pipeline

st.set_page_config(
    page_title="AppGen — AI App Blueprint Generator",
    page_icon="⚙️",
    layout="wide"
)

st.title("⚙️ AppGen — AI App Blueprint Generator")
st.caption("Describe your app → get a complete blueprint (DB + API + UI + Auth)")

with st.sidebar:
    st.header("🔑 Configuration")
    api_key = st.secrets.get("GROQ_API_KEY", "")
    if not api_key:
        api_key = st.text_input("Groq API Key", type="password",
                                 placeholder="gsk_...")
        st.markdown("Get your free key at [console.groq.com](https://console.groq.com)")
    else:
        st.success("✅ API Key loaded!")

    st.divider()
    st.header("📋 Example Prompts")
    examples = [
        "Build a CRM with login, contacts, dashboard, role-based access, and premium plan with payments. Admins can see analytics.",
        "Create a project management tool like Trello with boards, cards, teams, and notifications.",
        "Build an e-commerce store with products, cart, checkout, order tracking, and admin panel.",
        "Create a blog platform with posts, comments, categories, and author profiles."
    ]
    for ex in examples:
        if st.button(ex[:55] + "...", use_container_width=True):
            st.session_state.prompt = ex

prompt = st.text_area(
    "Describe your app",
    value=st.session_state.get("prompt", ""),
    height=120,
    placeholder="e.g. Build a CRM with login, contacts, dashboard, and role-based access..."
)

if st.button("🚀 Generate App Blueprint", type="primary", use_container_width=True):
    if not api_key:
        st.error("Please enter your Groq API key in the sidebar.")
    elif not prompt.strip():
        st.error("Please enter an app description.")
    else:
        status = st.empty()
        progress = st.progress(0)
        stages = {
            "Stage 1: Extracting intent...": 25,
            "Stage 2: Designing architecture...": 50,
            "Stage 3: Generating schemas...": 75,
            "Stage 4: Validating + repairing...": 90,
        }

        def update_progress(msg):
            status.info(f"⏳ {msg}")
            pct = stages.get(msg, 90)
            progress.progress(pct)

        try:
            result = run_pipeline(prompt, api_key=api_key, progress_callback=update_progress)
            progress.progress(100)
            status.success("✅ Blueprint generated successfully!")

            meta = result.get("_meta", {})
            col1, col2, col3, col4 = st.columns(4)
            col1.metric("⏱ Latency", f"{meta.get('latency_seconds', 0)}s")
            col2.metric("🔁 Retries", meta.get("retries", 0))
            col3.metric("🔧 Errors Fixed", len(meta.get("validation_errors_before", [])))
            col4.metric("✅ Status", meta.get("status", "unknown").upper())

            if meta.get("validation_errors_before"):
                with st.expander("🔧 Errors that were auto-repaired"):
                    for e in meta["validation_errors_before"]:
                        st.warning(e)

            tabs = st.tabs(["🎯 Intent", "🏗 Architecture", "🗄 Database", "🔌 API", "🖥 UI", "🔐 Auth", "📄 Full JSON"])

            with tabs[0]:
                st.subheader("Extracted Intent")
                st.json(result.get("intent", {}))
                assumptions = result.get("intent", {}).get("assumptions", [])
                if assumptions:
                    st.info("**Assumptions made:** " + ", ".join(assumptions))

            with tabs[1]:
                st.subheader("App Architecture")
                st.json(result.get("architecture", {}))

            with tabs[2]:
                st.subheader("Database Schema")
                for table in result.get("database", {}).get("tables", []):
                    with st.expander(f"📋 Table: `{table['name']}`"):
                        st.json(table)

            with tabs[3]:
                st.subheader("API Endpoints")
                colors = {"GET": "🟢", "POST": "🔵", "PUT": "🟡", "DELETE": "🔴"}
                for ep in result.get("api", {}).get("endpoints", []):
                    method = ep.get("method", "GET")
                    icon = colors.get(method, "⚪")
                    with st.expander(f"{icon} `{method}` {ep.get('path')}"):
                        st.json(ep)

            with tabs[4]:
                st.subheader("UI Pages")
                for page in result.get("ui", {}).get("pages", []):
                    with st.expander(f"📄 {page.get('name')} — `{page.get('route')}`"):
                        st.json(page)

            with tabs[5]:
                st.subheader("Auth & Permissions")
                st.json(result.get("auth", {}))

            with tabs[6]:
                st.subheader("Complete JSON Output")
                st.download_button(
                    "⬇️ Download Full JSON",
                    data=json.dumps(result, indent=2),
                    file_name="app_blueprint.json",
                    mime="application/json"
                )
                st.code(json.dumps(result, indent=2), language="json")

        except Exception as e:
            status.error(f"❌ Error: {str(e)}")
            st.exception(e)