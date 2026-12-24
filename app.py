import os
import json
import sqlite3
import tempfile
import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

DEFAULT_DB_PATH = "college.db"
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

def load_uploaded_db(uploaded_file):
    ext = os.path.splitext(uploaded_file.name)[1].lower()
    if ext in [".db", ".sqlite", ".sqlite3"]:
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=ext)
        tmp.write(uploaded_file.getvalue())
        tmp.close()
        return tmp.name, uploaded_file.name
    elif ext == ".csv":
        df = pd.read_csv(uploaded_file)
        table_name = os.path.splitext(uploaded_file.name)[0].lower()
        table_name = "".join(c if c.isalnum() or c == "_" else "_" for c in table_name)
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".db")
        tmp.close()
        conn = sqlite3.connect(tmp.name)
        df.to_sql(table_name, conn, index=False, if_exists="replace")
        conn.close()
        return tmp.name, f"{uploaded_file.name} (table: {table_name})"
    return DEFAULT_DB_PATH, "college.db"

def get_schema(db_path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("SELECT name, sql FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")
    tables = cur.fetchall()
    conn.close()
    return "\n\n".join(sql for _, sql in tables if sql)

def is_safe_sql(query):
    cleaned = query.strip().upper()
    if not cleaned.startswith("SELECT"):
        return False
    forbidden = ["DROP", "DELETE", "UPDATE", "INSERT", "ALTER", "TRUNCATE", "PRAGMA"]
    return not any(word in cleaned.split() for word in forbidden)

def generate_sql(question, schema, error_context=""):
    prompt = f"""
You are a SQLite expert. Convert the user's question into a valid read-only SQLite SELECT query.

Database Schema:
{schema}

User Question: {question}
{f"Previous attempt failed with error: {error_context}. Fix the query." if error_context else ""}

Respond ONLY with a valid JSON object containing exactly two keys:
- "sql": the SQLite SELECT query
- "explanation": a clear 1-2 sentence plain-English explanation of what the query does
"""
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config=types.GenerateContentConfig(response_mime_type="application/json"),
    )
    return json.loads(response.text)

def run_query(db_path, sql):
    conn = sqlite3.connect(db_path)
    df = pd.read_sql_query(sql, conn)
    conn.close()
    return df

st.set_page_config(page_title="Talk to Your Database", layout="wide")
st.title("Talk to Your Database")

if "history" not in st.session_state:
    st.session_state["history"] = []

with st.sidebar:
    st.header("Data Source")
    uploaded_file = st.file_uploader(
        "Upload a .db, .sqlite, or .csv file",
        type=["db", "sqlite", "sqlite3", "csv"],
    )

if uploaded_file is not None:
    file_id = f"{uploaded_file.name}_{uploaded_file.size}"
    if st.session_state.get("uploaded_file_id") != file_id:
        old_tmp = st.session_state.get("active_db_path")
        if old_tmp and old_tmp != DEFAULT_DB_PATH and os.path.exists(old_tmp):
            os.remove(old_tmp)
        db_path, db_label = load_uploaded_db(uploaded_file)
        st.session_state["active_db_path"] = db_path
        st.session_state["active_db_label"] = db_label
        st.session_state["uploaded_file_id"] = file_id
        st.session_state["question"] = ""
        st.session_state["history"] = []
        st.session_state.pop("last_df", None)
    db_path = st.session_state["active_db_path"]
    db_label = st.session_state["active_db_label"]
else:
    if st.session_state.get("uploaded_file_id") is not None:
        st.session_state.pop("uploaded_file_id", None)
        st.session_state["history"] = []
        st.session_state.pop("last_df", None)
    db_path = DEFAULT_DB_PATH
    db_label = "college.db"

st.write(f"Ask questions in plain English to query **{db_label}**.")

schema = get_schema(db_path)

with st.sidebar:
    st.header("Database Schema")
    st.code(schema if schema else "No tables found.", language="sql")

    if uploaded_file is None:
        st.header("Sample Questions")
        examples = [
            "Show me the top 5 students with the highest CGPA",
            "What is the average attendance for each student?",
            "List all Computer Engineering students and their attendance in DBMS",
            "Count how many students are in each department",
        ]
        for ex in examples:
            if st.button(ex, use_container_width=True):
                st.session_state["question"] = ex

    if st.session_state["history"]:
        st.header("Query History")
        for i, item in enumerate(reversed(st.session_state["history"])):
            label = item["question"]
            if len(label) > 45:
                label = label[:45] + "..."
            if st.button(label, key=f"hist_{i}", use_container_width=True):
                st.session_state["question"] = item["question"]
                st.session_state["last_sql"] = item["sql"]
                st.session_state["last_explanation"] = item["explanation"]
                st.session_state["last_df"] = item["df"]
        if st.button("Clear History", use_container_width=True):
            st.session_state["history"] = []
            st.rerun()

question = st.text_input(
    "Ask a question:",
    value=st.session_state.get("question", ""),
    placeholder="e.g., Show the top 5 rows sorted by the highest value",
)

if st.button("Run Query", type="primary") and question:
    with st.spinner("Generating SQL and fetching data..."):
        try:
            result = generate_sql(question, schema)
            sql = result["sql"]
            explanation = result["explanation"]

            if not is_safe_sql(sql):
                st.error("Blocked unsafe query. Only read-only SELECT queries are allowed.")
            else:
                try:
                    df = run_query(db_path, sql)
                except Exception as first_err:
                    result = generate_sql(question, schema, str(first_err))
                    sql = result["sql"]
                    explanation = result["explanation"]
                    if not is_safe_sql(sql):
                        raise ValueError("Unsafe query generated during retry.")
                    df = run_query(db_path, sql)

                st.session_state["last_sql"] = sql
                st.session_state["last_explanation"] = explanation
                st.session_state["last_df"] = df
                st.session_state["history"].append({
                    "question": question,
                    "sql": sql,
                    "explanation": explanation,
                    "df": df,
                })
        except Exception as e:
            st.error(f"Error: {e}")

if "last_df" in st.session_state:
    sql = st.session_state["last_sql"]
    explanation = st.session_state["last_explanation"]
    df = st.session_state["last_df"]

    st.subheader("Generated SQL")
    st.code(sql, language="sql")

    st.subheader("Explanation")
    st.info(explanation)

    st.subheader("Results")
    st.dataframe(df, use_container_width=True)

    csv_data = df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="Download Results as CSV",
        data=csv_data,
        file_name="query_results.csv",
        mime="text/csv",
    )

    numeric_cols = [
        c for c in df.select_dtypes(include="number").columns
        if not c.lower().endswith("_id") and c.lower() != "id"
    ]
    text_cols = df.select_dtypes(exclude="number").columns.tolist()

    if len(df) > 1 and numeric_cols and text_cols:
        st.subheader("Chart")
        show_chart = st.checkbox("Show chart", value=True)
        if show_chart:
            col1, col2 = st.columns(2)
            with col1:
                x_col = st.selectbox("X-axis (label)", text_cols, index=0)
            with col2:
                y_col = st.selectbox("Y-axis (metric)", numeric_cols, index=0)
            chart_df = df.set_index(x_col)[[y_col]]
            st.bar_chart(chart_df)

st.markdown(
    """
    <style>
    .team-badge {
        position: fixed;
        bottom: 12px;
        right: 16px;
        background-color: rgba(255, 255, 255, 0.06);
        border: 1px solid rgba(255, 255, 255, 0.12);
        border-radius: 8px;
        padding: 8px 12px;
        font-size: 12px;
        color: #9ca3af;
        text-align: right;
        line-height: 1.5;
        z-index: 9999;
    }
    </style>
    <div class="team-badge">
        <strong>Built by</strong><br>
        Sauf Khan<br>
        Tanishq Shrivastava<br>
        Vansh Bakre
    </div>
    """,
    unsafe_allow_html=True,
)