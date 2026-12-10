"""WG Organizer: start page. Run with:  streamlit run app.py

Sets up the flat on first start, shows "Who's home today?" in the sidebar and switches between the pages in views/.
"""
  # Idea: our own. Implementation: written with help from Claude.

import streamlit as st

import db

st.set_page_config(page_title="WG Organizer", page_icon="🏠", layout="wide")

members = db.members()

  # First start: nobody lives here yet -> asking for the names and stop until names are given
if members.empty:
    st.title("🏠 WG Organizer")
    st.subheader("Who lives in your flat?")
    with st.form("setup"):
        names = st.text_input("Names, separated by commas", placeholder="Oskar, Peer, Bene, Leo")
        if st.form_submit_button("Create flat", type="primary"):
            for name in [n.strip() for n in names.split(",") if n.strip()]:     #clears all spaces
                db.run("INSERT INTO members (name) VALUES (?)", (name,))        # saves each name in members table
            st.rerun()
    st.stop()

  # Sidebar on every page: who is home today. Cooking suggestions only considers members that are at home.
with st.sidebar:
    all_ids = list(members["id"])
      # session_state = memory between clicks: "known" = flatmates last run, "home" = who is ticked
    new = [m for m in all_ids if m not in st.session_state.get("known", [])]     
      # old choice minus people who moved out, plus new flatmates
    st.session_state["home"] = [m for m in st.session_state.get("home", []) if m in all_ids] + new
    st.session_state["known"] = all_ids  
      # key="home" links the field to session_state["home"]; cooking.py reads it from there
    st.multiselect("Who's home today?", all_ids, key="home", format_func=dict(zip(members["id"], members["name"])).get)

  # menu in the sidebar
page = st.navigation([
    st.Page("views/split.py", title="Fair Split", icon="💸"),
    st.Page("views/house.py", title="House", icon="🧹"),
    st.Page("views/cooking.py", title="Cooking", icon="🍝"),
    st.Page("views/flatmates.py", title="Flatmates", icon="👥"),
])
page.run()
