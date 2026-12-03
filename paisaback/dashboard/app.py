from __future__ import annotations

import json
import sqlite3

import streamlit as st

from paisaback.state.store import Store

st.set_page_config(page_title="PaisaBack", layout="wide")
st.title("PaisaBack")
tabs = st.tabs(["Overview", "Failure explorer", "Audit", "Guardrail blocks", "Approvals"])

try:
    results = json.loads(open("docs/results.json", encoding="utf-8").read())
except FileNotFoundError:
    results = {"strategies": {}}

with tabs[0]:
    st.subheader("Recovery comparison")
    values = {
        name: data["recovered_inr"]["mean"]
        for name, data in results.get("strategies", {}).items()
    }
    st.text(json.dumps(values, indent=2))
    st.metric("Agent Rs recovered", values.get("agent", 0))

Store("paisaback.db")
conn = sqlite3.connect("paisaback.db")
with tabs[1]:
    st.subheader("Failures")
    failures = conn.execute("SELECT id,state,amount_paise FROM failures ORDER BY id LIMIT 500").fetchall()
    st.text(json.dumps(failures, default=str))

with tabs[2]:
    st.subheader("Audit timeline")
    failure_ids = [row[0] for row in conn.execute("SELECT DISTINCT failure_id FROM audit_events ORDER BY failure_id LIMIT 200")]
    selected = st.selectbox("Failure", failure_ids)
    if selected:
        from paisaback.state.store import Store

        rows = Store("paisaback.db").explain(selected)
        st.text(json.dumps(rows, default=str))

with tabs[3]:
    st.subheader("Guardrail blocks")
    rows = conn.execute(
        "SELECT detail FROM audit_events WHERE stage='GUARDRAIL'"
    ).fetchall()
    st.text(json.dumps({"audit_entries": len(rows)}))

with tabs[4]:
    st.subheader("Approval queue")
    approvals = conn.execute(
        "SELECT id,failure_id,action_type,status,reason FROM approvals ORDER BY id"
    ).fetchall()
    st.text(json.dumps(approvals, default=str))
    approval_id = st.text_input("Approval ID")
    col1, col2 = st.columns(2)
    if col1.button("Approve") and approval_id:
        conn.execute("UPDATE approvals SET status='APPROVED' WHERE id=?", (approval_id,))
        conn.commit()
        st.success("Approved")
    if col2.button("Reject") and approval_id:
        conn.execute("UPDATE approvals SET status='REJECTED' WHERE id=?", (approval_id,))
        conn.commit()
        st.success("Rejected")
conn.close()
