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
    .stApp {
        background: linear-gradient(135deg, #FDFCFB 0%, #E2D1C3 100%);
    }

    body, .stMarkdown, p, div, span, label, td, th {
        color: #1e293b !important;
        font-family: 'Segoe UI', sans-serif;
    }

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

    div[data-testid="stMetricValue"] {
        color: #e63946;
        font-weight: bold;
    }

    div[data-testid="stMetricLabel"] {
        color: #1d3557;
    }

    [data-testid="stFileUploaderDropzone"] {
        background-color: #ffb6c1 !important;
        border: 2px dashed white !important;
        border-radius: 12px !important;
        color: white !important;
        padding: 1.5rem !important;
        text-align: center !important;
        transition: background-color 0.3s ease;
        box-shadow: 0 2px 6px rgba(0,0,0,0.2);
    }

    [data-testid="stFileUploaderDropzone"]:hover {
        background-color: #ffa6b6 !important;
    }

    .chat-message-container {
        background: #ffffff;
        border-radius: 12px;
        padding: 1rem;
        margin: 0.5rem 0;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        border-left: 4px solid #43cea2;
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
    try:
        xls = pd.ExcelFile(uploaded)
        sheet_names = xls.sheet_names
        st.session_state.df_sheets = {name: pd.read_excel(xls, sheet_name=name) for name in sheet_names}
        st.success(f"✅ Uploaded Excel file with **{len(sheet_names)}** sheet(s).")
    except Exception as e:
        st.error(f"❌ Error reading file: {e}")
        st.stop()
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
    df = df_preview.copy()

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

# ======================================================
# ⚙️ UTILITY FUNCTIONS
# ======================================================
def try_parse_json_from_text(text: str) -> Any:
    """Improved JSON parsing with better error handling"""
    if not text or not text.strip():
        return {"analysis": "No response generated", "query": "none", "chart": "none", "x": "none", "y": "none"}
    
    text = text.strip()
    
    # Extract JSON from code blocks
    if "```json" in text:
        text = text.split("```json")[1].split("```")[0].strip()
    elif "```" in text:
        text = text.split("```")[1].split("```")[0].strip()
    
    # Find JSON object
    start_idx = text.find('{')
    end_idx = text.rfind('}')
    
    if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
        json_str = text[start_idx:end_idx+1]
        try:
            return json.loads(json_str)
        except json.JSONDecodeError:
            # Try to fix common JSON issues
            json_str = re.sub(r',\s*}', '}', json_str)  # Remove trailing commas
            json_str = re.sub(r',\s*]', ']', json_str)
            try:
                return json.loads(json_str)
            except:
                pass
    
    # Fallback: return as analysis text
    return {"analysis": text, "query": "none", "chart": "none", "x": "none", "y": "none"}

def safe_eval(expr: str, df: pd.DataFrame):
    """Safe evaluation of pandas expressions"""
    allowed_names = {"df": df, "pd": pd, "np": np}
    try:
        return eval(expr, {"__builtins__": {}}, allowed_names)
    except Exception as e:
        raise ValueError(f"Expression evaluation failed: {e}")

def create_basic_analysis(df, vol_col, amt_col, client_col, vehicle_col):
    """Create basic analysis when Gemini fails"""
    analysis_parts = []
    
    if vol_col and amt_col:
        total_volume = df[vol_col].sum()
        total_amount = df[amt_col].sum()
        analysis_parts.append(f"Total Fuel Volume: {total_volume:,.2f} L")
        analysis_parts.append(f"Total Purchase Amount: ₹{total_amount:,.2f}")
    
    if client_col:
        unique_clients = df[client_col].nunique()
        analysis_parts.append(f"Unique Clients: {unique_clients}")
    
    if vehicle_col:
        unique_vehicles = df[vehicle_col].nunique()
        analysis_parts.append(f"Unique Vehicles: {unique_vehicles}")
    
    return " | ".join(analysis_parts)

# ======================================================
# 💬 CHAT INTERFACE - IMPROVED VERSION
# ======================================================
st.markdown("<div class='section-header'>💬 Ask Anything About Your Data</div>", unsafe_allow_html=True)

# Initialize chat history with improved structure
if "chat" not in st.session_state:
    st.session_state.chat = []

if "analysis_results" not in st.session_state:
    st.session_state.analysis_results = {}

# ======================================================
# 📝 HOW TO ASK QUESTIONS GUIDE
# ======================================================
with st.expander("🎯 **HOW TO ASK QUESTIONS - READ THIS FIRST**", expanded=False):
    st.markdown("""
    ### ✅ **WHAT WORKS WELL:**
    - **Summary Questions:** "Total fuel volume and purchase amount"
    - **Ranking:** "Top 10 clients by purchase amount"  
    - **Filtering:** "Transactions above ₹10,000"
    - **Grouping:** "Fuel volume by vehicle"
    - **Exploration:** "List all unique vehicles"

    ### ❌ **WHAT WON'T WORK:**
    - **Complex Calculations:** "Calculate profit margins"
    - **External Data:** "Compare with market rates"
    - **Predictions:** "Next month's sales"
    - **Subjective Advice:** "Which client is most valuable?"
    """)

st.caption("💡 Try: *'Top 10 clients by amount'*, *'Fuel usage by vehicle'*, *'Monthly trends'*")

# ======================================================
# 🗨️ IMPROVED CHAT DISPLAY
# ======================================================
st.markdown("### 💭 Conversation History")

for i, msg in enumerate(st.session_state.chat):
    with st.container():
        st.markdown(f"<div class='chat-message-container'>", unsafe_allow_html=True)
        
        if msg["role"] == "user":
            st.markdown(f"**👤 You:** {msg['content']}")
        else:
            st.markdown(f"**🤖 Assistant:** {msg['content']}")
            
            # Show saved analysis results if available
            if i in st.session_state.analysis_results:
                result_data = st.session_state.analysis_results[i]
                
                # Show metrics if available
                if "metrics" in result_data:
                    cols = st.columns(3)
                    if "total_volume" in result_data["metrics"] and result_data["metrics"]["total_volume"]:
                        cols[0].metric("Fuel Volume", f"{result_data['metrics']['total_volume']:,.0f} L")
                    if "total_amount" in result_data["metrics"] and result_data["metrics"]["total_amount"]:
                        cols[1].metric("Purchase Amount", f"₹{result_data['metrics']['total_amount']:,.0f}")
                    if "total_records" in result_data["metrics"]:
                        cols[2].metric("Records", f"{result_data['metrics']['total_records']:,}")
        
        st.markdown("</div>", unsafe_allow_html=True)

# Clear chat button
if st.button("🧹 Clear Chat History"):
    st.session_state.chat = []
    st.session_state.analysis_results = {}
    st.experimental_rerun()

# ======================================================
# 💬 CHAT INPUT AND PROCESSING
# ======================================================
ask = st.chat_input("Type your data question...")

if ask:
    # Add user message to chat
    st.session_state.chat.append({"role": "user", "content": ask})
    
    with st.chat_message("assistant"):
        with st.spinner("🤖 Analyzing your data..."):
            try:
                # Prepare column context
                column_hints = []
                if vol_col: column_hints.append(f"- fuel volume: {vol_col}")
                if amt_col: column_hints.append(f"- total amount: {amt_col}")
                if date_col: column_hints.append(f"- date: {date_col}")
                if client_col: column_hints.append(f"- client: {client_col}")
                if vehicle_col: column_hints.append(f"- vehicle: {vehicle_col}")
                column_hint_text = "\n".join(column_hints)

                prompt = f"""
You are a helpful data analyst assistant. The dataset has these columns: {', '.join(df.columns)}.

Detected important columns:
{column_hint_text}

User question: "{ask}"

Return ONLY a JSON object with these keys:
- analysis: short explanation (1-2 sentences)
- query: pandas expression that returns DataFrame/Series
- chart: "bar", "line", "pie", or "none"
- x: column for x-axis or "none"
- y: column for y-axis or "none"

IMPORTANT: The query must return a DataFrame or Series, not raw values.
Examples:
- "df.groupby('Client')['Amount'].sum().reset_index()"
- "df[['Volume','Amount']].sum().to_frame().T"
- "df.query('Amount > 1000')"

JSON Response:
"""

                # Get Gemini response
                response = model.generate_content(prompt)
                raw_output = response.text.strip()
                
                # Parse response
                parsed = try_parse_json_from_text(raw_output)
                
                analysis = parsed.get("analysis", "Analysis completed")
                query = parsed.get("query", "none")
                chart = parsed.get("chart", "none")
                x_col = parsed.get("x", "none")
                y_col = parsed.get("y", "none")

                # Display analysis
                st.markdown(f"**📊 Analysis:** {analysis}")

                # Execute query and display results
                filtered_df = df.copy()
                executed_successfully = False
                result_data = None

                if query and query.lower() != "none":
                    try:
                        result = safe_eval(query, df)
                        
                        st.markdown("### 📋 Results")
                        
                        if isinstance(result, (pd.DataFrame, pd.Series)):
                            if isinstance(result, pd.Series):
                                # Convert series to dataframe for better display
                                result = result.reset_index()
                                result.columns = ['Category', 'Value']
                            
                            st.dataframe(result, use_container_width=True)
                            filtered_df = result if isinstance(result, pd.DataFrame) else filtered_df
                            executed_successfully = True
                            
                        else:
                            st.warning("Query didn't return a DataFrame/Series. Showing basic analysis.")
                            
                    except Exception as e:
                        st.warning(f"Query execution failed: {e}")

                if not executed_successfully:
                    # Show basic data preview
                    st.markdown("### 📋 Data Preview")
                    st.dataframe(df.head(10), use_container_width=True)
                    filtered_df = df

                # Create visualizations
                try:
                    if chart != "none" and x_col in filtered_df.columns and y_col in filtered_df.columns:
                        st.markdown("### 📈 Visualization")
                        if chart == "bar":
                            fig = px.bar(filtered_df, x=x_col, y=y_col, title=f"{y_col} by {x_col}")
                        elif chart == "line":
                            fig = px.line(filtered_df, x=x_col, y=y_col, title=f"{y_col} over {x_col}")
                        elif chart == "pie":
                            fig = px.pie(filtered_df, names=x_col, values=y_col, title=f"{y_col} distribution")
                        st.plotly_chart(fig, use_container_width=True)
                    else:
                        # Auto-generate useful charts
                        if vol_col and vehicle_col and vehicle_col in filtered_df.columns:
                            top_vehicles = filtered_df.groupby(vehicle_col)[vol_col].sum().nlargest(10)
                            if len(top_vehicles) > 0:
                                fig = px.bar(top_vehicles, title="Top Vehicles by Fuel Volume",
                                           labels={'value': 'Fuel Volume (L)', 'index': 'Vehicle'})
                                st.plotly_chart(fig, use_container_width=True)
                except Exception as e:
                    st.info("No suitable data for visualization")

                # Summary statistics
                st.markdown("### 🔍 Summary")
                col1, col2, col3 = st.columns(3)
                
                total_records = len(filtered_df)
                total_volume = filtered_df[vol_col].sum() if vol_col and vol_col in filtered_df.columns else None
                total_amount = filtered_df[amt_col].sum() if amt_col and amt_col in filtered_df.columns else None
                
                col1.metric("Records", f"{total_records:,}")
                if total_volume is not None:
                    col2.metric("Fuel Volume", f"{total_volume:,.0f} L")
                if total_amount is not None:
                    col3.metric("Purchase Amount", f"₹{total_amount:,.0f}")

                # Save enhanced chat history
                chat_index = len(st.session_state.chat) - 1
                st.session_state.analysis_results[chat_index] = {
                    "metrics": {
                        "total_records": total_records,
                        "total_volume": total_volume,
                        "total_amount": total_amount
                    },
                    "query_used": query,
                    "chart_type": chart
                }

                # Add assistant response to chat
                response_text = f"{analysis} | Records: {total_records:,}"
                if total_volume:
                    response_text += f" | Volume: {total_volume:,.0f}L"
                if total_amount:
                    response_text += f" | Amount: ₹{total_amount:,.0f}"
                
                st.session_state.chat.append({"role": "assistant", "content": response_text})

            except Exception as e:
                error_msg = f"Sorry, I encountered an error: {str(e)}. Here's a basic summary of your data."
                st.error(error_msg)
                
                # Fallback basic analysis
                basic_analysis = create_basic_analysis(df, vol_col, amt_col, client_col, vehicle_col)
                st.session_state.chat.append({"role": "assistant", "content": f"⚠️ {error_msg} {basic_analysis}"})

    st.experimental_rerun()

# ======================================================
# 📊 ADDITIONAL AUTO-VISUALIZATIONS
# ======================================================
if len(st.session_state.chat) == 0:
    st.markdown("<div class='section-header'>🚀 Quick Insights</div>", unsafe_allow_html=True)
    
    col1, col2 = st.columns(2)
    
    with col1:
        if vehicle_col and vol_col:
            try:
                top_vehicles = df.groupby(vehicle_col)[vol_col].sum().nlargest(10)
                if len(top_vehicles) > 0:
                    fig = px.bar(top_vehicles, title="🚛 Top Vehicles by Fuel Consumption",
                               labels={'value': 'Total Fuel (L)', 'index': 'Vehicle'},
                               color=top_vehicles.values)
                    st.plotly_chart(fig, use_container_width=True)
            except:
                pass
    
    with col2:
        if client_col and amt_col:
            try:
                top_clients = df.groupby(client_col)[amt_col].sum().nlargest(10)
                if len(top_clients) > 0:
                    fig = px.pie(top_clients, names=top_clients.index, values=top_clients.values,
                               title="🏢 Client Spending Distribution")
                    st.plotly_chart(fig, use_container_width=True)
            except:
                pass

st.markdown("---")
st.markdown("*Kalaivani Transports Analytics • Powered by AI*")