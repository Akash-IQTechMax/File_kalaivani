import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import google.generativeai as genai
import json
import re
from typing import Any

# ======================================================
# 🌈 PAGE CONFIGURATION
# ======================================================
st.set_page_config(
    page_title="Kalaivani Transports Analytics",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ======================================================
# 🎨 CUSTOM STYLES
# ======================================================
st.markdown("""
<style>
    /* ======================================================
       🌸 APP BACKGROUND & GLOBAL STYLES
       ====================================================== */
    .stApp {
        background: linear-gradient(135deg, #FDFCFB 0%, #E2D1C3 100%);
    }

    body, .stMarkdown, p, div, span, label, td, th {
        color: #1e293b !important;
        font-family: 'Segoe UI', sans-serif;
    }

    /* ======================================================
       🔹 SECTION HEADERS
       ====================================================== */
    .section-header {
        background: linear-gradient(90deg, #ff7e5f, #feb47b);
        color: white;
        padding: 1rem;
        border-radius: 10px;
        font-weight: 600;
        font-size: 1.1rem;
        margin: 1.5rem 0 1rem;
        box-shadow: 0 4px 8px rgba(0,0,0,0.1);
    }

    /* ======================================================
       🟩 BUTTONS
       ====================================================== */
    .stButton>button {
        background: linear-gradient(135deg, #43cea2, #185a9d);
        color: white !important;
        border-radius: 8px;
        padding: 0.6rem 1.5rem;
        border: none;
        font-weight: 600;
        box-shadow: 0 2px 6px rgba(0,0,0,0.2);
        transition: transform 0.1s ease-in-out;
    }

    .stButton>button:hover {
        transform: scale(1.02);
    }

    /* ======================================================
       📊 METRIC STYLING
       ====================================================== */
    div[data-testid="stMetricValue"] {
        color: #e63946;
        font-weight: bold;
    }

    div[data-testid="stMetricLabel"] {
        color: #1d3557;
    }

    /* ======================================================
       💬 CHAT MESSAGES
       ====================================================== */
    [data-testid="stChatMessage"] {
        border-radius: 12px !important;
        padding: 0.8rem;
        background: #ffffffa0;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }

    /* ======================================================
       📋 DATAFRAME STYLING
       ====================================================== */
    .stDataFrame {
        border-radius: 10px;
        overflow: hidden;
        box-shadow: 0 2px 8px rgba(0,0,0,0.1);
    }

    /* ======================================================
       📂 FILE UPLOADER STYLING
       ====================================================== */
    [data-testid="stFileUploaderDropzone"] {
        background-color: #ffb6c1 !important;      /* Light pink */
        border: 2px dashed white !important;
        border-radius: 12px !important;
        color: white !important;
        padding: 1.5rem !important;
        text-align: center !important;
        transition: background-color 0.3s ease;
        box-shadow: 0 2px 6px rgba(0,0,0,0.2);
    }

    [data-testid="stFileUploaderDropzone"]:hover {
        background-color: #ffa6b6 !important;      /* Slightly darker hover */
    }

    /* Browse button inside uploader */
    [data-testid="stBaseButton-secondary"] {
        background-color: white !important;
        color: #ff6699 !important;
        border: none !important;
        border-radius: 8px !important;
        font-weight: 600 !important;
        box-shadow: 0 2px 4px rgba(0,0,0,0.15);
    }

    [data-testid="stBaseButton-secondary"]:hover {
        background-color: #ffe6ef !important;
    }

    /* ======================================================
       🌈 SELECTED TEXT STYLING
       ====================================================== */
    .st-emotion-cache-qiev7j.etx0m6x1,
    .st-cj.st-cn {
        background: none !important;
        color: #ffffff !important;
        font-weight: 600 !important;
        font-size: 0.9rem !important;
        letter-spacing: 0.5px !important;
        text-transform: uppercase !important;
        padding: 0.3rem 0.7rem !important;
        border-radius: 6px !important;
        text-shadow: 0 0 6px rgba(255, 255, 255, 0.3);
    }

</style>
""", unsafe_allow_html=True)

# ======================================================
# 🚛 HEADER
# ======================================================
col1, col2 = st.columns([1, 5])
with col1:
    try:
        st.image("logo.png", width=120)
    except:
        st.image("https://via.placeholder.com/120x120/ff7e5f/ffffff?text=KT", width=120)
with col2:
    st.markdown(
        "<h1 style='color:#1d3557; margin:0;'>Kalaivani Transports</h1>"
        "<p style='color:#457b9d; margin:0; font-size:18px;'>Universal Smart Analytics </p>",
        unsafe_allow_html=True
    )

# ======================================================
# 🔐 GEMINI SETUP
# ======================================================
API_KEY = st.secrets.get("GEMINI_API_KEY")
if not API_KEY:
    st.error("Please add your GEMINI_API_KEY in Streamlit Secrets.")
    st.stop()

genai.configure(api_key=API_KEY)
model = genai.GenerativeModel("gemini-2.5-flash")

# ======================================================
# 📤 FILE UPLOAD
# ======================================================
st.markdown("<div class='section-header'>📂 Upload Your Data</div>", unsafe_allow_html=True)
uploaded = st.file_uploader("Upload Excel file", type=["xlsx"], label_visibility="collapsed")

if uploaded:
    xls = pd.ExcelFile(uploaded)
    sheet_names = xls.sheet_names
    st.session_state.df_sheets = {name: pd.read_excel(xls, sheet_name=name) for name in sheet_names}
    st.success(f"✅ Uploaded Excel file with **{len(sheet_names)}** sheet(s).")
else:
    if "df_sheets" not in st.session_state:
        st.info("📎 Upload an Excel file to begin analysis.")
        st.stop()

# ======================================================
# 📑 SHEET SELECTION
# ======================================================
sheet_choice = st.selectbox("📘 Select a sheet to preview", st.session_state.df_sheets.keys())
df_preview = st.session_state.df_sheets[sheet_choice]
st.dataframe(df_preview.head(10), use_container_width=True)

# ======================================================
# 🧭 ANALYSIS SCOPE
# ======================================================
scope = st.radio("📊 Analyze:", ["Selected Sheet Only", "All Sheets Combined"])
if scope == "All Sheets Combined":
    df = pd.concat(st.session_state.df_sheets.values(), ignore_index=True)
else:
    df = df_preview

df.columns = df.columns.str.strip()

# ======================================================
# 🧮 DETECT METRIC COLUMNS
# ======================================================
def detect_metrics(df):
    vol_col = next((c for c in df.columns if re.search(r"volume|quantity|litre|liters|liter", c, re.I)), None)
    amt_col = next((c for c in df.columns if re.search(r"amount|total|rs|transaction", c, re.I)), None)
    date_col = next((c for c in df.columns if re.search(r"date|time", c, re.I)), None)
    client_col = next((c for c in df.columns if re.search(r"client|customer", c, re.I)), None)
    vehicle_col = next((c for c in df.columns if re.search(r"vehicle|truck|bus|van", c, re.I)), None)
    return vol_col, amt_col, date_col, client_col, vehicle_col

vol_col, amt_col, date_col, client_col, vehicle_col = detect_metrics(df)

# ======================================================
# 📈 DATA OVERVIEW
# ======================================================
st.markdown("<div class='section-header'>📊 Dataset Overview</div>", unsafe_allow_html=True)
colA, colB, colC = st.columns(3)
colA.metric("Total Records", f"{len(df):,}")

if vol_col:
    df[vol_col] = pd.to_numeric(df[vol_col], errors="coerce")
    colB.metric("Total Fuel Volume (L)", f"{df[vol_col].sum():,.2f}")
else:
    colB.metric("Total Fuel Volume (L)", "Not Found")

if amt_col:
    df[amt_col] = pd.to_numeric(df[amt_col], errors="coerce")
    colC.metric("Total Amount (₹)", f"{df[amt_col].sum():,.2f}")
else:
    colC.metric("Total Amount (₹)", "Not Found")

st.dataframe(df.head(10), use_container_width=True)

# ======================================================
# ⚙️ UTILITY FUNCTIONS
# ======================================================
def try_parse_json_from_text(text: str) -> Any:
    if not text or not text.strip():
        raise ValueError("Empty text")
    t = text.strip()
    if "```" in t:
        t = t.split("```")
        t = max(t, key=len)
    if "{" in t:
        t = t[t.find("{"):]
    if "}" in t:
        t = t[:t.rfind("}") + 1]
    return json.loads(t)

def safe_eval(expr: str, df: pd.DataFrame):
    allowed_names = {"df": df, "pd": pd, "np": np}
    return eval(expr, {"__builtins__": {}}, allowed_names)

def display_result(val):
    if isinstance(val, pd.DataFrame):
        st.dataframe(val, use_container_width=True)
    elif isinstance(val, (pd.Series, np.ndarray, list, tuple)):
        st.write(val)
    else:
        st.write(str(val))

# ======================================================
# 💬 CHAT INTERFACE
# ======================================================
st.markdown("<div class='section-header'>💬 Ask Anything About Your Data</div>", unsafe_allow_html=True)

# ======================================================
# 📝 HOW TO ASK QUESTIONS GUIDE
# ======================================================
with st.expander("🎯 **HOW TO ASK QUESTIONS - READ THIS FIRST**", expanded=True):
    st.markdown("""
    ### ✅ **WHAT WORKS WELL:**

    **1. 📊 AGGREGATION & SUMMARY QUESTIONS:**
    - "Show top 10 clients by total amount"
    - "What is the total fuel volume by vehicle?"
    - "List all unique customers"
    - "Average transaction amount per client"

    **2. 🔍 FILTERING & SEGMENTATION:**
    - "Show transactions above ₹5000"
    - "Filter records for client 'ABC Corp'"
    - "Show data for the last 30 days"
    - "Vehicles with fuel consumption > 100 litres"

    **3. 📈 TREND ANALYSIS:**
    - "Monthly fuel consumption trend"
    - "Daily transaction amounts over time"
    - "Compare vehicle performance by fuel usage"

    **4. 🏆 RANKING & COMPARISON:**
    - "Top 5 highest transactions"
    - "Rank vehicles by total fuel used"
    - "Compare client spending patterns"

    **5. 📋 BASIC DATA OPERATIONS:**
    - "List all vehicle numbers"
    - "Show unique customer names"
    - "Count transactions per day"

    ### ❌ **WHAT WON'T WORK WELL:**

    **1. 🚫 COMPLEX CALCULATIONS:**
    - "Calculate profit margin for each transaction" ❌
    - "Predict next month's fuel consumption" ❌
    - "Create cash flow statement" ❌

    **2. 🚫 EXTERNAL DATA REQUESTS:**
    - "Compare with industry averages" ❌
    - "Get current fuel prices" ❌
    - "Check vehicle maintenance history" ❌

    **3. 🚫 SUBJECTIVE ANALYSIS:**
    - "Which client is most valuable?" ❌
    - "Should we buy more trucks?" ❌
    - "Is our fuel efficiency good?" ❌

    **4. 🚫 DATA MODIFICATION:**
    - "Add a new column for discounts" ❌
    - "Update customer addresses" ❌
    - "Delete old records" ❌

    **5. 🚫 TIME TRAVEL QUESTIONS:**
    - "What will be sales next month?" ❌
    - "Forecast future trends" ❌

    ### 💡 **PRO TIPS:**
    - Use **specific column names** from your data
    - Ask for **aggregations** (sum, average, count)
    - Request **filtering** based on existing columns
    - Use **comparison** and **ranking** questions
    - Stick to **data that exists** in your uploaded file
    """)

st.caption("💡 Try questions like: *'Top 10 clients by amount'*, *'Fuel usage trend over time'*, *'Compare vehicles by litres'*")

if "chat" not in st.session_state:
    st.session_state.chat = []

for msg in st.session_state.chat:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if st.button("🧹 Clear Chat"):
    st.session_state.chat = []
    st.experimental_rerun()

ask = st.chat_input("Type your data question...")

if ask:
    st.session_state.chat.append({"role": "user", "content": ask})
    with st.chat_message("user"):
        st.markdown(ask)

    with st.chat_message("assistant"):
        with st.spinner("🤖 Analyzing your dataset..."):

            # ======================================================
            # DYNAMIC COLUMN CONTEXT
            # ======================================================
            column_hints = []
            if vol_col: column_hints.append(f"- fuel volume: {vol_col}")
            if amt_col: column_hints.append(f"- total amount: {amt_col}")
            if date_col: column_hints.append(f"- date: {date_col}")
            if client_col: column_hints.append(f"- client: {client_col}")
            if vehicle_col: column_hints.append(f"- vehicle: {vehicle_col}")
            column_hint_text = "\n".join(column_hints)

            prompt = f"""
You are a helpful data analyst assistant. The dataset uploaded has these columns:
{', '.join(df.columns)}.

The user asked: "{ask}"

Your job:
1) Decide what to do (filter, group, compute list, compute aggregate).
2) Return ONLY a JSON object (no other text) if possible with keys:
   - analysis : short natural language explanation
   - query : either a pandas query string for df.query(...) (e.g. "City == 'Chennai'")
             OR a Python expression operating on df (e.g. "df['DVR NAME'].unique()")
             OR a pandas expression that returns a DataFrame (e.g. "df.groupby(['Vehicle Number'])['Product Volume / Quantity (Litres)'].sum().reset_index()")
             If you cannot produce code, return "none".
   - chart : one of "bar", "line", "pie", or "none"
   - x : column name for x-axis (or "none")
   - y : column name for y-axis (or "none")

If you cannot produce a valid JSON, respond with a plain English sentence only.

NOTE: column names provided above must be used exactly (case & spacing), unless you normalize them in a short explanation field.
"""

            try:
                response = model.generate_content(prompt)
                raw_output = response.text.strip()
                try:
                    parsed = try_parse_json_from_text(raw_output)
                except:
                    parsed = {"analysis": raw_output, "query": "none", "chart": "none", "x": "none", "y": "none"}

                analysis = parsed.get("analysis", "")
                query = parsed.get("query", "none")
                chart = parsed.get("chart", "none")
                x_col = parsed.get("x", "none")
                y_col = parsed.get("y", "none")

                st.markdown(f"** Analysis:** {analysis}")

                # ======================================================
                # EXECUTE QUERY
                # ======================================================
                filtered_df = df.copy()
                executed = False

                if query and query.lower() != "none":
                    expr_flags = ["df[", "df.", "groupby(", "reset_index", ".unique(", ".agg(", ".mean(", ".sum(", ".count("]
                    is_expr = any(flag in query for flag in expr_flags)
                    is_simple = any(op in query for op in ["==", ">", "<", " in "]) and not is_expr

                    try:
                        if is_simple:
                            filtered_df = df.query(query)
                            st.markdown("### 📋 Filtered Data")
                            st.dataframe(filtered_df, use_container_width=True)
                            executed = True
                        elif is_expr:
                            result_val = safe_eval(query, df)
                            st.markdown("### 📋 Result")
                            display_result(result_val)
                            executed = True
                    except Exception as e:
                        st.warning(f"⚠️ Query execution failed: {e}")

                if not executed:
                    st.markdown("### 📋 Data (Preview)")
                    st.dataframe(filtered_df.head(15), use_container_width=True)

                # ======================================================
                # VISUALIZATION
                # ======================================================
                try:
                    if chart != "none" and x_col in filtered_df.columns and y_col in filtered_df.columns:
                        st.markdown("### 📈 Visualization")
                        color_theme = px.colors.sequential.Sunset
                        if chart == "bar":
                            fig = px.bar(filtered_df, x=x_col, y=y_col, color=x_col, color_discrete_sequence=color_theme,
                                         title=f"{y_col} by {x_col}")
                        elif chart == "line":
                            fig = px.line(filtered_df, x=x_col, y=y_col, markers=True,
                                          color_discrete_sequence=color_theme, title=f"{y_col} over {x_col}")
                        elif chart == "pie":
                            fig = px.pie(filtered_df, names=x_col, values=y_col, title=f"{y_col} by {x_col}",
                                         color_discrete_sequence=color_theme)
                        st.plotly_chart(fig, use_container_width=True)
                    else:
                        st.info("📊 No valid chart suggested by Gemini.")
                except Exception as e:
                    st.warning(f"⚠️ Chart rendering error: {e}")

                # ======================================================
                # SUMMARY
                # ======================================================
                st.markdown("### 🔍 Summary Stats")
                st.write(f"Total Records: **{len(filtered_df)}**")

                if vol_col and vol_col in filtered_df.columns:
                    filtered_df[vol_col] = pd.to_numeric(filtered_df[vol_col], errors="coerce")
                    st.write(f"Total Fuel Volume: **{filtered_df[vol_col].sum():,.2f} L**")

                if amt_col and amt_col in filtered_df.columns:
                    filtered_df[amt_col] = pd.to_numeric(filtered_df[amt_col], errors="coerce")
                    st.write(f"Total Amount: **₹{filtered_df[amt_col].sum():,.2f}**")

                st.session_state.chat.append({"role": "assistant", "content": analysis})

            except Exception as e:
                st.error(f"⚠️ Gemini API error: {e}")