"""Streamlit-only UI for the Mini Ticket Tracker."""

import os
import sys
from pathlib import Path

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.db import TicketDB

DB_PATH = os.getenv("DB_PATH", "tickets.db")
db = TicketDB(DB_PATH)

st.set_page_config(page_title="Mini Ticket Tracker", layout="centered")
st.title("Mini Ticket Tracker")
st.caption("Streamlit-only mode: no separate backend needed.")

with st.form("create_ticket"):
    st.subheader("New Ticket")
    title = st.text_input("Title", placeholder="Add status update controls")
    description = st.text_area("Description", placeholder="Optional context")
    priority = st.selectbox("Priority", options=["low", "medium", "high"], index=1)
    submitted = st.form_submit_button("Create Ticket")

    if submitted:
        clean_title = title.strip()
        if not clean_title:
            st.error("Please provide a non-empty title.")
        else:
            db.create_ticket(clean_title, description.strip(), priority)
            st.success("Ticket created.")
            st.rerun()

st.subheader("All Tickets")
tickets = db.list_tickets()

if not tickets:
    st.info("No tickets yet.")
else:
    for ticket in tickets:
        st.markdown(
            f"**#{ticket['id']} {ticket['title']}** | priority: `{ticket['priority']}` | status: `{ticket['status']}`"
        )
        if ticket["description"]:
            st.caption(ticket["description"])

        status_options = ["open", "in_progress", "done"]
        selected_status = st.selectbox(
            "Status",
            options=status_options,
            index=status_options.index(ticket["status"]),
            key=f"status_{ticket['id']}",
        )
        if selected_status != ticket["status"] and st.button("Update status", key=f"update_{ticket['id']}"):
            db.update_ticket(ticket["id"], status=selected_status)
            st.success("Status updated.")
            st.rerun()
