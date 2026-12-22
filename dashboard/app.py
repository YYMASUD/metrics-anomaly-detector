"""Streamlit app: incident list, detail (actual vs expected band), feedback.

Run with: streamlit run dashboard/app.py
"""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from sqlalchemy import create_engine, text

from config import get_settings


def _get_engine():
    url = get_settings().database_url
    return create_engine(url)


def _query(sql: str) -> pd.DataFrame:
    eng = _get_engine()
    with eng.connect() as conn:
        df = pd.read_sql(text(sql), conn)
    return df


def main() -> None:
    st.set_page_config(page_title="Metrics Anomaly Detector", layout="wide")
    st.title("Metrics Anomaly Detector - Incidents")

    tab = st.sidebar.radio("Navigate", ["Incident List", "Incident Detail", "Feedback Stats"])

    if tab == "Incident List":
        df = _query(
            "SELECT id, service, metric, severity, status, started_at, ended_at "
            "FROM incidents ORDER BY started_at DESC"
        )
        st.subheader("Incidents")
        if df.empty:
            st.info("No incidents yet.")
        else:
            st.dataframe(df)

    elif tab == "Incident Detail":
        ids = _query("SELECT id FROM incidents").id.tolist()
        if not ids:
            st.info("No incidents.")
            return
        incident_id = st.selectbox("Select incident", ids)
        inc = _query(f"SELECT * FROM incidents WHERE id = {incident_id}")
        if inc.empty:
            return
        row = inc.iloc[0]
        st.subheader(f"Incident {incident_id}: {row['service']} - {row['metric']}")
        st.write(f"Severity: {row['severity']}, Status: {row['status']}")
        st.write(f"Started: {row['started_at']}, Ended: {row['ended_at']}")

        anomalies = _query(
            f"SELECT * FROM anomalies WHERE incident_id = {incident_id} ORDER BY timestamp"
        )
        if anomalies.empty:
            st.info("No anomalies.")
        else:
            fig = go.Figure()
            for _, a in anomalies.iterrows():
                lo = a.lower if pd.notna(a.lower) else a.expected
                hi = a.upper if pd.notna(a.upper) else a.expected
                fig.add_scatter(
                    x=[a.timestamp],
                    y=[a.value],
                    mode="markers",
                    name=f"{a.metric} @ {a.timestamp}",
                    marker=dict(symbol="x"),
                )
            st.plotly_chart(fig)

    elif tab == "Feedback Stats":
        fb = _query(
            "SELECT i.service, i.metric, i.severity, COUNT(f.id) as n_feedback "
            "FROM incidents i LEFT JOIN feedback f ON f.incident_id = i.id "
            "GROUP BY i.service, i.metric, i.severity"
        )
        st.dataframe(fb)


if __name__ == "__main__":
    main()