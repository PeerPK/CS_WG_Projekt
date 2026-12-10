"""House: cleaning rota that passes chores on automatically, and a shared shopping list."""
# Idea: our own. Implementation: written with help from Claude.

  # Uses db.py for everything stored (tables chores and shopping)
from datetime import date, timedelta  # timedelta = a duration, e.g. timedelta(days=7)

import streamlit as st

import db
import logic

st.title("🧹 House")
names = db.names()          # id: name -> name istead of id shown
member_ids = list(names)    # list(dict), [1, 2, 3, ...] in flat order
today = date.today()

left, right = st.columns(2, gap="large")  #  rota on the left, shopping list on the right

  # -- cleaning rota --
with left:          # everything inside this block appears in the left column
    st.subheader("Cleaning rota")
    st.caption("Ticking off a chore moves it to the next date and passes it to the next flatmate.")
    for c in db.table("SELECT * FROM chores ORDER BY due").itertuples():  # most urgent first
          # dates are stored as text 'YYYY-MM-DD'
        days = (date.fromisoformat(c.due) - today).days  # negative = overdue, 0 = today
        when = "today" if days == 0 else f"in {days} days" if days > 0 else f"⚠️ {-days} days overdue"
        a, b, d = st.columns([4, 1, 0.5])     # one row per chore: text, Done, delete
        a.write(f"**{c.title}** · {names.get(c.assignee, '?')} · {when}")
        if b.button("Done", key=f"done-{c.id}"):
            start = max(date.fromisoformat(c.due), today)  # overdue: count the interval from today
              # save new date (start + interval) and next flatmate
            db.run("UPDATE chores SET due = ?, assignee = ? WHERE id = ?",
                   ((start + timedelta(days=int(c.every_days))).isoformat(),
                    logic.next_assignee(member_ids, c.assignee), c.id))
            st.rerun()   # reload so the page shows the new date and person
        if d.button("✕", key=f"del-chore-{c.id}", help="Delete"):
            db.run("DELETE FROM chores WHERE id = ?", (c.id,))
            st.rerun()

      # form for a new chore: what, how often, first date, who starts
    with st.expander("➕ New chore"):
        with st.form("new-chore", clear_on_submit=True):
            title = st.text_input("What?", placeholder="Clean the bathroom")
            every = st.number_input("Every … days", min_value=1, value=7)
            due = st.date_input("First time", value=today, format="DD.MM.YYYY")
            first = st.selectbox("Starts with", member_ids, format_func=names.get)
            if st.form_submit_button("Save", type="primary") and title.strip():  # ignore empty titles
                db.run("INSERT INTO chores (title, every_days, due, assignee) VALUES (?, ?, ?, ?)",
                       (title.strip(), int(every), due.isoformat(), first))
                st.rerun()
                

  # -- shopping list --
with right:
    st.subheader("Shopping list")
    with st.form("new-item", clear_on_submit=True):
        a, b = st.columns([4, 1])
        item = a.text_input("Item", placeholder="e.g. 2 l oat milk", label_visibility="collapsed")
        if b.form_submit_button("Add") and item.strip():
            db.run("INSERT INTO shopping (item) VALUES (?)", (item.strip(),))
            st.rerun()

      
    items = db.table("SELECT * FROM shopping ORDER BY done, item")  # open items first, bought ones at the bottom
    if items.empty:
        st.caption("The list is empty.")
    for s in items.itertuples():
        ticked = st.checkbox(s.item, value=bool(s.done), key=f"shop-{s.id}")
          # box shows something else than database = it was just clicked -> save it (0 = open, 1 = bought)
        if ticked != bool(s.done):  # the box was just clicked: save the new state
            db.run("UPDATE shopping SET done = ? WHERE id = ?", (int(ticked), s.id))
            st.rerun()
    if items["done"].sum():    # button only appears if at least one item is ticked
        if st.button("Remove ticked items"):
            db.run("DELETE FROM shopping WHERE done = 1")
            st.rerun()
