# app.py
import streamlit as st
import pandas as pd
import altair as alt
import time
from backend.llm_agent import generate_code, explain_result
from backend.query_engine import execute_user_code, ds1, ds2

# ---------------------------
# Page config
# ---------------------------
st.set_page_config(page_title="GenAI Health Analytics", page_icon="🧬", layout="wide")

# ---------------------------
# Custom CSS (Apple-like minimal)
# ---------------------------
st.markdown(
    """
    <style>
    /* Fonts & base */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap');
    html, body, [class*="css"]  {
        font-family: 'Inter', sans-serif;
        color: #0f172a;
    }

    /* Page padding */
    .app-container { padding: 28px 48px; }

    /* Header */
    .header-title { font-size: 28px; font-weight: 700; margin-bottom: 2px; }
    .header-sub { color: #475569; margin-top: 0; margin-bottom: 16px; }

    /* Centered search bar */
    .query-box {
        max-width: 920px;
        margin-left: auto;
        margin-right: auto;
        display: flex;
        gap: 12px;
    }
    .stTextInput > div > div > input {
        border-radius: 12px;
        border: 1px solid #e6eef8;
        padding: 14px 16px;
        font-size: 16px;
        box-shadow: 0 4px 14px rgba(16,24,40,0.04);
    }
    .stButton > button {
        background: linear-gradient(180deg,#2563eb,#1e40af);
        color: #fff;
        padding: 10px 18px;
        border-radius: 10px;
        font-weight: 600;
        border: none;
        box-shadow: 0 6px 18px rgba(37,99,235,0.12);
    }

    /* result card */
    .result-card {
        background: #ffffff;
        border-radius: 14px;
        padding: 22px;
        box-shadow: 0 6px 28px rgba(15,23,42,0.06);
        border: 1px solid #f1f5f9;
    }
    .result-value { font-size: 26px; font-weight:700; color: #0f172a; margin: 6px 0 0 0; }

    /* small meta */
    .muted { color: #64748b; font-size:14px; }

    /* skeleton */
    .skeleton {
        height: 24px;
        width: 140px;
        border-radius: 8px;
        background: linear-gradient(90deg,#f1f5f9,#eef2ff,#f1f5f9);
        background-size: 200% 100%;
        animation: shimmer 1.2s linear infinite;
    }
    @keyframes shimmer {
        0% { background-position: -200% 0; }
        100% { background-position: 200% 0; }
    }

    /* code block style */
    .code-card {
        background: #0f172a;
        color: #e6eef8;
        border-radius: 10px;
        padding: 12px;
        font-family: monospace;
        font-size: 13px;
        overflow-x: auto;
    }

    /* small section title */
    .section-title { font-weight: 600; font-size: 18px; margin-bottom:8px; }

    /* sidebar tweaks */
    .sidebar .stButton > button { width:100%; text-align:left; padding-left:12px; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------
# Header
# ---------------------------
st.markdown("<div class='app-container'>", unsafe_allow_html=True)
st.markdown("<div class='header-title'>🧬 GenAI Health Analytics</div>", unsafe_allow_html=True)
st.markdown("<div class='header-sub'>Ask natural language questions — the system will translate to Python, run on local data, and explain results.</div>", unsafe_allow_html=True)

# ---------------------------
# Sidebar: quick examples (clean)
# ---------------------------
with st.sidebar:
    st.markdown("### ⚡ Quick Examples")
    st.write("Tap a sample to autofill the query box.")
    if st.button("📌 Avg BMI of Smokers > Age 40"):
        st.session_state["q"] = "What is the average BMI of patients older than 40 who are smokers?"
    if st.button("📌 Count High Stress Patients"):
        st.session_state["q"] = "How many patients have level_of_stress == 3 (High)?"
    if st.button("📌 Avg Steps of Smokers (Last 7 Days)"):
        st.session_state["q"] = "What is the average physical_activity (steps) for patients who smoke? Use last 7 days."
    st.markdown("---")
    st.markdown("Made with ❤️ • Clean, interview-ready demo")
    st.markdown("")

# ---------------------------
# Query input (centered)
# ---------------------------
col_center = st.container()
with col_center:
    st.markdown("<div class='query-box'>", unsafe_allow_html=True)
    query = st.text_input("", value=st.session_state.get("q", ""), placeholder="E.g., What is the average physical activity for smokers in the last 7 days?")
    run = st.button("Run Analysis")
    st.markdown("</div>", unsafe_allow_html=True)

# ---------------------------
# Helpers
# ---------------------------
def show_result_card(title: str, value, subtitle: str = ""):
    st.markdown("<div class='result-card'>", unsafe_allow_html=True)
    st.markdown(f"<div style='display:flex; justify-content:space-between; align-items:center;'>"
                f"<div><div style='font-size:14px; color:#475569;'>{title}</div>"
                f"<div class='result-value'>{value}</div></div>"
                f"<div style='text-align:right; font-size:13px; color:#64748b;'>{subtitle}</div>"
                f"</div>", unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

def pretty_json(d):
    return st.code(pd.io.json.dumps(d, indent=2), language="json")

# ---------------------------
# Run pipeline when requested
# ---------------------------
if run and query.strip():
    # Step UI: show skeletons before actual outputs
    left_col, right_col = st.columns([2, 1])
    with left_col:
        st.markdown("<div class='section-title'>🧠 Step 1 — LLM Generated Code</div>", unsafe_allow_html=True)
        code_area = st.empty()
        # skeleton while generating
        code_area.markdown("<div class='skeleton'></div>", unsafe_allow_html=True)

    with right_col:
        st.markdown("<div class='section-title'>⏳ Status</div>", unsafe_allow_html=True)
        status_placeholder = st.empty()
        status_placeholder.info("Requesting code from LLM...")

    # ------------- generate code --------------
    try:
        with st.spinner("Generating code with the model..."):
            code = generate_code(query)
            # small visual delay for polish
            time.sleep(0.5)
    except Exception as e:
        status_placeholder.error(f"LLM error: {e}")
        st.stop()

    # display generated code in a dark block
    code_area.markdown("<div class='code-card'><pre style='margin:0; white-space:pre-wrap;'>" + str(code) + "</pre></div>", unsafe_allow_html=True)
    status_placeholder.success("Code generated. Executing now...")

    # ------------- execute code --------------
    exec_placeholder = st.empty()
    exec_placeholder.info("Running code in sandbox...")
    try:
        with st.spinner("Executing code safely..."):
            exec_out = execute_user_code(code)
            time.sleep(0.4)
    except Exception as e:
        exec_placeholder.error(f"Execution failed: {e}")
        st.stop()

    # ------------- handle execution result --------------
    if "error" in exec_out:
        exec_placeholder.error(exec_out["error"])
    else:
        exec_placeholder.success("Execution completed ✔")
        result = exec_out.get("result", None)
        debug_df = exec_out.get("debug_df", None)

        # Show clean result card
        subtitle = "Computed on local data"
        show_result_card("Result", result, subtitle)

        # Explanation (ask LLM to explain result in safe way)
        with st.container():
            st.markdown("<div style='margin-top:18px;'/>", unsafe_allow_html=True)
            expcol1, expcol2 = st.columns([2, 1])
            with expcol1:
                st.markdown("<div class='section-title'>📝 Explanation</div>", unsafe_allow_html=True)
                # Use model to explain result (falls back gracefully)
                try:
                    with st.spinner("Generating explanation..."):
                        explanation = explain_result(repr(result), query)
                        time.sleep(0.3)
                except Exception:
                    explanation = "Explanation temporarily unavailable. (Model error)"
                st.write(explanation)

            with expcol2:
                st.markdown("<div class='section-title'>🔧 Quality & Meta</div>", unsafe_allow_html=True)
                # Basic QA metrics
                if isinstance(debug_df, pd.DataFrame):
                    rows_considered = len(debug_df)
                    missing_values = int(debug_df.isnull().sum().sum())
                    coverage = f"{round((1 - debug_df.isnull().mean().mean()) * 100, 2)}%"
                else:
                    rows_considered = "N/A"
                    missing_values = "N/A"
                    coverage = "N/A"
                st.markdown(f"**Rows considered:** {rows_considered}")
                st.markdown(f"**Missing values:** {missing_values}")
                st.markdown(f"**Coverage:** {coverage}")

        # Debug dataframe (optional)
        if debug_df is not None:
            with st.expander("🔍 View DataFrame used for calculation", expanded=False):
                if isinstance(debug_df, pd.DataFrame):
                    st.dataframe(debug_df.reset_index(drop=True).head(500), use_container_width=True)
                else:
                    st.write(debug_df)

        # Visualization if available
        if isinstance(debug_df, pd.DataFrame) and "physical_activity" in debug_df.columns:
            st.markdown("<div class='section-title'>📈 Visualization</div>", unsafe_allow_html=True)
            # simple aggregation by day_number if available
            if "day_number" in debug_df.columns:
                chart_df = debug_df.groupby("day_number", as_index=False)["physical_activity"].mean()
                chart = alt.Chart(chart_df).mark_line(point=True).encode(
                    x=alt.X("day_number:O", title="Day"),
                    y=alt.Y("physical_activity:Q", title="Avg steps"),
                ).properties(height=260)
                st.altair_chart(chart, use_container_width=True)
            else:
                st.write("No day series available for chart.")

    st.markdown("<div style='height:22px'></div>", unsafe_allow_html=True)

# ---------------------------
# Bottom: optional dataset previews (hidden by default)
# ---------------------------
with st.expander("📂 Preview Dataset: ds1 (Patients)", expanded=False):
    st.dataframe(ds1.head(), use_container_width=True)

with st.expander("📂 Preview Dataset: ds2 (Activity Logs)", expanded=False):
    st.dataframe(ds2.head(), use_container_width=True)

st.markdown("</div>", unsafe_allow_html=True)
