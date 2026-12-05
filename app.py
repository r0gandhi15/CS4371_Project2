import calendar
from typing import Optional

import pandas as pd
import streamlit as st

import assistant

st.set_page_config(page_title=f"SafeStay — {assistant.ASSIGNED_CITY}", layout="wide")


def _extract_lat_lon(df: pd.DataFrame, color: str, label: str) -> pd.DataFrame:
    lat_col = assistant._find_col(df, ["lat", "latitude"])
    lon_col = assistant._find_col(df, ["lon", "lng", "longitude"])
    if not lat_col or not lon_col:
        return pd.DataFrame(columns=["lat", "lon", "color", "type"])

    pts = pd.DataFrame(
        {
            "lat": pd.to_numeric(df[lat_col], errors="coerce"),
            "lon": pd.to_numeric(df[lon_col], errors="coerce"),
            "color": color,
            "type": label,
        }
    ).dropna(subset=["lat", "lon"])
    return pts


@st.cache_data(show_spinner=False)
def load_map_page_data(month: int, max_budget: float):
    hotels_df, _, hotel_src = assistant.run_task4_hotels(month=month, max_price=max_budget)
    top10_attr, top5_hoods, osm_src = assistant.run_task8_places(month=month)
    return hotels_df, top10_attr, top5_hoods, hotel_src, osm_src


def format_transcript_md(messages: list[dict]) -> str:
    lines = [f"# SafeStay Conversation Transcript ({assistant.ASSIGNED_CITY})", ""]
    for msg in messages:
        role = "User" if msg["role"] == "user" else "Assistant"
        lines.append(f"**{role}:** {msg['content']}")
        if msg.get("sources"):
            lines.append(f"_Sources: {' | '.join(msg['sources'])}_")
        lines.append("")
    return "\n".join(lines)


# Persistent session state across Streamlit reruns
if "messages" not in st.session_state:
    st.session_state.messages = []
if "slots" not in st.session_state:
    st.session_state.slots = assistant.empty_slots()

st.title(f"SafeStay Trip Planner — {assistant.ASSIGNED_CITY}")
tab_chat, tab_map = st.tabs(["Chat Assistant", "Map & Top Recommendations"])

# =============================================================================
# TAB 1: CHAT PAGE
# =============================================================================
with tab_chat:
    col_new, col_export = st.columns([1, 1])
    with col_new:
        if st.button("New Conversation"):
            st.session_state.messages = []
            st.session_state.slots = assistant.empty_slots()
            st.rerun()
    with col_export:
        if st.session_state.messages:
            st.download_button(
                "Download Transcript (.md)",
                data=format_transcript_md(st.session_state.messages),
                file_name="t5_transcript_session.md",
                mime="text/markdown",
            )

    # Display active trip context
    active_slots = {k: v for k, v in st.session_state.slots.items() if v is not None}
    if active_slots:
        st.caption(f"Collected trip details: {active_slots}")

    # Render history
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            for title, df in msg.get("tables", []):
                with st.expander(title, expanded=False):
                    st.dataframe(df, use_container_width=True)
            if msg.get("sources"):
                st.caption("Sources: " + " | ".join(msg["sources"]))

    # Chat input
    user_text: Optional[str] = st.chat_input(
        f"Ask about {assistant.ASSIGNED_CITY} hotels, reported incidents, best months, or places to visit..."
    )
    if user_text:
        st.session_state.messages.append(
            {"role": "user", "content": user_text, "tables": [], "sources": []}
        )
        with st.chat_message("user"):
            st.markdown(user_text)

        with st.chat_message("assistant"):
            with st.spinner("Querying city data and checking numbers..."):
                try:
                    res = assistant.handle_user_message(user_text, st.session_state.slots)
                    st.session_state.slots = res["slots"]
                    reply = res["reply"]
                    tables = res["tables"]
                    sources = res["sources"]
                except Exception as exc:
                    reply = f"An error occurred while processing your request: {exc}"
                    tables = []
                    sources = []

            st.markdown(reply)
            for title, df in tables:
                with st.expander(title, expanded=True):
                    st.dataframe(df, use_container_width=True)
            if sources:
                st.caption("Sources: " + " | ".join(sources))

        st.session_state.messages.append(
            {"role": "assistant", "content": reply, "tables": tables, "sources": sources}
        )

# =============================================================================
# TAB 2: MAP PAGE
# =============================================================================
with tab_map:
    c1, c2 = st.columns(2)
    selected_month = c1.selectbox(
        "Month",
        options=list(range(1, 13)),
        index=6,  # Default: July
        format_func=lambda m: calendar.month_name[m],
    )
    selected_budget = c2.number_input(
        "Max Nightly Budget ($)",
        min_value=50,
        max_value=2000,
        value=200,
        step=10,
    )

    with st.spinner("Loading hotels and attractions..."):
        try:
            hotels_df, top10_attr, top5_hoods, hotel_src, osm_src = load_map_page_data(
                selected_month, float(selected_budget)
            )
            load_err = None
        except Exception as exc:
            load_err = str(exc)

    if load_err:
        st.error(f"Could not load map data: {load_err}")
    else:
        hotel_pts = _extract_lat_lon(hotels_df, color="#1f77b4", label="Hotel")
        attr_pts = _extract_lat_lon(top10_attr, color="#d62728", label="Attraction")
        map_df = pd.concat([hotel_pts, attr_pts], ignore_index=True)

        st.markdown("**Legend:** 🔵 Blue = Task 4 Hotels (within budget) &nbsp;|&nbsp; 🔴 Red = Task 8 Top 10 Attractions")
        if not map_df.empty:
            st.map(map_df, latitude="lat", longitude="lon", color="color")
        else:
            st.info("No mappable coordinates found for this month and budget.")

        st.caption(
            f"Map data © OpenStreetMap contributors (ODbL). "
            f"{hotel_src} | {osm_src} | Incident averages: Task 1 open city data (2022–2024)."
        )

        st.subheader(f"Top 10 Places to Visit — {calendar.month_name[selected_month]}")
        st.dataframe(top10_attr, use_container_width=True)

        st.subheader(f"Top 5 Neighbourhoods — {calendar.month_name[selected_month]}")
        st.dataframe(top5_hoods, use_container_width=True)