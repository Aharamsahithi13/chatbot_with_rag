import streamlit as st
import pandas as pd
import time
import matplotlib.pyplot as plt
import numpy as np
from sklearn.linear_model import LinearRegression
from functions import (
    cached_execute_sql,
    generate_sql,
    classify_query,
    format_answer,
    call_llama,
    store_user_query
)
from database import test_connection
from configure import MYSQL_DATABASE

st.set_page_config(page_title="Auto-Mate", layout="wide")
st.title("Auto-Mate")
st.markdown("_From queries to care — Auto-Mate has you covered_")

def display_result(result):
    if not result:
        st.info("No records found.")
        return
    if isinstance(result, str):
        st.write(result)
        return
    st.subheader("Results")
    df = pd.DataFrame(result)
    for col in df.columns:
        if "date" in col or "created_on" in col:
            df[col] = pd.to_datetime(df[col], errors="coerce").dt.strftime("%Y-%m-%d %H:%M:%S")
    st.dataframe(df)

def forecast_revenue(data):
    df = pd.DataFrame(data)
    if df.empty or 'year' not in df.columns or 'revenue' not in df.columns:
        return pd.DataFrame({"year": [], "revenue": []}), pd.DataFrame({"year": [], "forecast": []})

    df = df.sort_values("year")
    X = df["year"].values.reshape(-1, 1)
    y = df["revenue"].values

    model = LinearRegression()
    model.fit(X, y)

    future_years = np.array([df["year"].max() + i for i in range(1, 4)]).reshape(-1, 1)
    future_pred = model.predict(future_years)

    forecast_df = pd.DataFrame({"year": future_years.flatten(), "forecast": future_pred})
    return df, forecast_df

def show_previous_queries():
    """Display stored queries."""
    try:
        from database import execute_sql
        result = execute_sql("SELECT query_text, created_on FROM user_queries ORDER BY created_on DESC LIMIT 10;")
        if result:
            st.sidebar.subheader("📜 Recent Queries")
            df = pd.DataFrame(result)
            st.sidebar.dataframe(df)
        else:
            st.sidebar.info("No previous queries yet.")
    except Exception as e:
        st.sidebar.error(f"Could not load queries: {e}")

def main():
    if "last_query" not in st.session_state:
        st.session_state.last_query = None
        st.session_state.last_result = None
        st.session_state.last_sql = None

    tables = test_connection()
    if isinstance(tables, list):
        table_names = [table[f"Tables_in_{MYSQL_DATABASE}"] for table in tables]
        st.write(f"✅ Connected to database. Tables: {', '.join(table_names)}")
    elif isinstance(tables, str):
        st.error(f"❌ Failed to connect to database: {tables}")

    show_previous_queries()  # ✅ Show past queries in sidebar

    query = st.text_input("Enter your query:")
    if st.button("Submit"):
        if not query:
            st.warning("Please enter a query.")
        else:
            # ✅ Store the query in DB
            store_user_query(query)

            start_time = time.time()
            with st.spinner("Processing your query... ⏳"):
                classification = classify_query(query)
            try:
                if classification == "ramp_data":
                    sql = generate_sql(query)
                    result = cached_execute_sql(sql)
                    answer = format_answer(query, result)
                    st.subheader("Answer")
                    st.write(answer)
                    st.subheader("Generated SQL")
                    st.code(sql, language="sql")
                elif classification == "prediction":
                    sql = generate_sql(query)
                    result = cached_execute_sql(sql)
                    df, forecast_df = forecast_revenue(result)
                    st.subheader("Revenue Trend & Forecast")
                    fig, ax = plt.subplots()
                    ax.plot(df["year"], df["revenue"], marker="o", label="Actual Revenue")
                    ax.plot(forecast_df["year"], forecast_df["forecast"], marker="x", linestyle="--", label="Forecast")
                    ax.set_xlabel("Year")
                    ax.set_ylabel("Revenue (₹)")
                    ax.legend()
                    st.pyplot(fig)
                    st.subheader("Generated SQL")
                    st.code(sql, language="sql")
                elif classification == "general":
                    prompt = f"Answer the following question clearly and concisely:\n{query}"
                    answer = call_llama(prompt)
                    st.subheader("Answer")
                    st.write(answer)
            except Exception as e:
                st.error(f"Error: {e}")
            st.write(f"Processed in {time.time() - start_time:.2f} seconds")

if __name__ == "__main__":
    main()
