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

Detected important columns:
{column_hint_text}

The user asked: "{ask}"

Your job:
1) First understand what the user wants - aggregation, filtering, comparison, or trend analysis.
2) Return ONLY a JSON object (no other text) with these keys:
   - analysis : short natural language explanation (1-2 sentences)
   - query : a pandas expression that returns a DataFrame or Series
             Examples: 
             "df.groupby('Client')['Amount'].sum().reset_index()"
             "df[['Product Volume','Purchase Amount']].sum()"
             "df.query('Amount > 1000')"
             NEVER return raw numpy values or tuples.
   - chart : one of "bar", "line", "pie", "none"
   - x : column name for x-axis (or "none")
   - y : column name for y-axis (or "none")

CRITICAL: Always return proper pandas operations, not raw values. The query should return data that can be displayed in a table or chart.

If you cannot produce a valid JSON, respond with a plain English sentence only.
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
                # EXECUTE QUERY - IMPROVED VERSION
                # ======================================================
                filtered_df = df.copy()
                executed = False
                result_val = None

                if query and query.lower() != "none":
                    # Improved detection of expression types
                    expr_flags = ["df[", "df.", "groupby(", "reset_index", ".unique(", ".agg(", ".mean(", ".sum(", ".count(", "np."]
                    is_expr = any(flag in query for flag in expr_flags)
                    is_simple = any(op in query for op in ["==", ">", "<", " in "]) and not is_expr
                    is_tuple_like = query.strip().startswith("(") and "," in query and "np.float" in query

                    try:
                        if is_simple:
                            filtered_df = df.query(query)
                            st.markdown("### 📋 Filtered Data")
                            st.dataframe(filtered_df, use_container_width=True)
                            executed = True
                        elif is_tuple_like:
                            # Handle the problematic tuple response
                            st.warning("⚠️ Gemini returned raw values instead of proper analysis. Let me fix this...")
                            
                            # Create a proper summary table
                            if vol_col and amt_col:
                                summary_data = {
                                    'Metric': ['Total Fuel Volume (L)', 'Total Purchase Amount (₹)'],
                                    'Value': [df[vol_col].sum(), df[amt_col].sum()]
                                }
                                summary_df = pd.DataFrame(summary_data)
                                st.markdown("### 📊 Summary Metrics")
                                st.dataframe(summary_df, use_container_width=True)
                                
                                # Also show as metrics
                                col1, col2 = st.columns(2)
                                with col1:
                                    st.metric("Total Fuel Volume", f"{df[vol_col].sum():,.2f} L")
                                with col2:
                                    st.metric("Total Purchase Amount", f"₹{df[amt_col].sum():,.2f}")
                                
                                executed = True
                        elif is_expr:
                            result_val = safe_eval(query, df)
                            st.markdown("### 📋 Result")
                            
                            # Better handling of different result types
                            if isinstance(result_val, tuple) and all(isinstance(x, (np.number, float, int)) for x in result_val):
                                # Handle tuple of numbers (the problematic case)
                                st.warning("⚠️ Raw values detected. Creating proper summary...")
                                if vol_col and amt_col:
                                    summary_data = {
                                        'Metric': ['Total Fuel Volume (L)', 'Total Purchase Amount (₹)'],
                                        'Value': [df[vol_col].sum(), df[amt_col].sum()]
                                    }
                                    summary_df = pd.DataFrame(summary_data)
                                    st.dataframe(summary_df, use_container_width=True)
                            else:
                                display_result(result_val)
                            
                            executed = True
                    except Exception as e:
                        st.warning(f"⚠️ Query execution failed: {e}")
                        # Fallback to basic analysis
                        if vol_col and amt_col:
                            st.info("🔄 Showing basic summary instead...")
                            summary_data = {
                                'Metric': ['Total Fuel Volume (L)', 'Total Purchase Amount (₹)'],
                                'Value': [df[vol_col].sum(), df[amt_col].sum()]
                            }
                            summary_df = pd.DataFrame(summary_data)
                            st.dataframe(summary_df, use_container_width=True)
                            executed = True

                if not executed:
                    st.markdown("### 📋 Data (Preview)")
                    st.dataframe(filtered_df.head(15), use_container_width=True)

                # ======================================================
                # VISUALIZATION - IMPROVED VERSION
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
                        # Auto-suggest charts based on available columns
                        st.info("📊 No chart suggested. Creating automatic visualization...")
                        
                        # Create automatic charts based on common patterns
                        if vol_col and amt_col:
                            col1, col2 = st.columns(2)
                            
                            with col1:
                                # Top 10 vehicles by fuel volume
                                if vehicle_col and vehicle_col in df.columns:
                                    top_vehicles = df.groupby(vehicle_col)[vol_col].sum().nlargest(10)
                                    if len(top_vehicles) > 0:
                                        fig1 = px.bar(x=top_vehicles.index, y=top_vehicles.values,
                                                    title=f"Top 10 Vehicles by Fuel Volume",
                                                    labels={'x': 'Vehicle', 'y': 'Total Fuel (L)'},
                                                    color=top_vehicles.values,
                                                    color_continuous_scale='sunset')
                                        st.plotly_chart(fig1, use_container_width=True)
                                else:
                                    st.info("No vehicle column found for chart")
                            
                            with col2:
                                # Top 10 clients by amount
                                if client_col and client_col in df.columns:
                                    top_clients = df.groupby(client_col)[amt_col].sum().nlargest(10)
                                    if len(top_clients) > 0:
                                        fig2 = px.bar(x=top_clients.index, y=top_clients.values,
                                                    title=f"Top 10 Clients by Purchase Amount",
                                                    labels={'x': 'Client', 'y': 'Total Amount (₹)'},
                                                    color=top_clients.values,
                                                    color_continuous_scale='sunset')
                                        st.plotly_chart(fig2, use_container_width=True)
                                else:
                                    st.info("No client column found for chart")
                        
                        elif date_col and (vol_col or amt_col):
                            # Time series chart if date column exists
                            try:
                                df_date = df.copy()
                                df_date[date_col] = pd.to_datetime(df_date[date_col])
                                if vol_col:
                                    monthly_volume = df_date.groupby(df_date[date_col].dt.to_period('M'))[vol_col].sum()
                                    if len(monthly_volume) > 0:
                                        fig = px.line(x=monthly_volume.index.astype(str), y=monthly_volume.values,
                                                    title="Monthly Fuel Volume Trend",
                                                    labels={'x': 'Month', 'y': 'Fuel Volume (L)'},
                                                    markers=True)
                                        st.plotly_chart(fig, use_container_width=True)
                            except:
                                st.info("Could not create time series chart")
                        
                        else:
                            # Generic summary chart
                            if vol_col and amt_col:
                                summary_data = {
                                    'Metric': ['Fuel Volume', 'Purchase Amount'],
                                    'Value': [df[vol_col].sum(), df[amt_col].sum()/1000]  # Amount in thousands for scale
                                }
                                summary_df = pd.DataFrame(summary_data)
                                fig = px.bar(summary_df, x='Metric', y='Value', 
                                           title="Overall Summary",
                                           color='Metric',
                                           color_discrete_sequence=px.colors.sequential.Sunset)
                                st.plotly_chart(fig, use_container_width=True)
                                
                except Exception as e:
                    st.warning(f"⚠️ Chart rendering error: {e}")

                # ======================================================
                # SUMMARY STATISTICS
                # ======================================================
                st.markdown("### 🔍 Summary Stats")
                st.write(f"Total Records: **{len(filtered_df)}**")

                if vol_col and vol_col in filtered_df.columns:
                    filtered_df[vol_col] = pd.to_numeric(filtered_df[vol_col], errors="coerce")
                    st.write(f"Total Fuel Volume: **{filtered_df[vol_col].sum():,.2f} L**")

                if amt_col and amt_col in filtered_df.columns:
                    filtered_df[amt_col] = pd.to_numeric(filtered_df[amt_col], errors="coerce")
                    st.write(f"Total Amount: **₹{filtered_df[amt_col].sum():,.2f}**")

                # Additional insights
                if client_col and client_col in filtered_df.columns:
                    unique_clients = filtered_df[client_col].nunique()
                    st.write(f"Unique Clients: **{unique_clients}**")

                if vehicle_col and vehicle_col in filtered_df.columns:
                    unique_vehicles = filtered_df[vehicle_col].nunique()
                    st.write(f"Unique Vehicles: **{unique_vehicles}**")

                st.session_state.chat.append({"role": "assistant", "content": analysis})

            except Exception as e:
                st.error(f"⚠️ Gemini API error: {e}")
                # Fallback response
                st.info("🔧 Here's a basic analysis of your data:")
                
                if vol_col and amt_col:
                    col1, col2 = st.columns(2)
                    with col1:
                        st.metric("Total Fuel Volume", f"{df[vol_col].sum():,.2f} L")
                    with col2:
                        st.metric("Total Purchase Amount", f"₹{df[amt_col].sum():,.2f}")
                
                st.dataframe(df.head(10), use_container_width=True)