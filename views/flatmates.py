"""Flatmates: food preferences of each person, adding and removing flatmates."""
# Idea: our own. Following code is created by claude AI

  # Opened by app.py when "Flatmates" is clicked in the menu. Works with the table members (via db.py);
  # cooking.py later uses the saved diet, allergies and dislikes as hard rules for the recipes.
import streamlit as st

import db
import logic

  # stored value in the database -> text shown in the app
DIETS = {"any": "Eats everything", "pesce": "Pescatarian", "veg": "Vegetarian", "vegan": "Vegan"}
  # spelled like the allergens in recipes -> logic.blockers compares them
ALLERGIES = ["Gluten", "Lactose", "Egg", "Nuts", "Soy", "Fish", "Shellfish", "Sesame"]
CUISINES = ["italian", "asian", "indian", "middle eastern", "mexican", "german", "mediterranean", "french",
            "american", "african"]


st.title("👥 Flatmates")
members = db.members()
  # balances are checked to see whether someone can move out
expenses = db.table("SELECT payer, amount_chf, shared_by FROM expenses")
bal = logic.balances(list(members["id"]), [(e.payer, e.amount_chf, logic.ids(e.shared_by)) for e in expenses.itertuples()])


  # one box per flatmate
for m in members.to_dict("records"):
    with st.expander(f"**{m['name']}** · {DIETS[m['diet']]}"):
        with st.form(f"prefs-{m['id']}"):
              # every field is pre-filled with what is saved in the database right now
            name = st.text_input("Name", value=m["name"])
            diet = st.radio("Diet", list(DIETS), index=list(DIETS).index(m["diet"]), format_func=DIETS.get, horizontal=True)
            allergies = st.multiselect("Can't eat", ALLERGIES, default=[a for a in m["allergies"].split(",") if a])
            dislikes = st.text_input("Doesn't like (comma-separated)", value=m["dislikes"], placeholder="tofu, mushrooms")
            cuisines = st.multiselect("Favourite cuisines", CUISINES, default=logic.words(m["cuisines"]))
            if st.form_submit_button("Save", type="primary"):
                   # lists back to comma text ("Gluten,Nuts"), an empty name keeps the old one
                db.run("UPDATE members SET name = ?, diet = ?, allergies = ?, dislikes = ?, cuisines = ? WHERE id = ?",
                       (name.strip() or m["name"], diet, ",".join(allergies), dislikes, ",".join(cuisines), m["id"]))
                st.rerun()
                        
          # move out only with balance 0, so no debt get lost
        if abs(bal.get(m["id"], 0)) >= 0.01:
            st.caption(f"Can't move out yet: open balance of CHF {bal[m['id']]:+,.2f}. Settle up in Fair Split first.")
        elif st.button(f"{m['name']} moves out", key=f"out-{m['id']}"):
              # delete the person and their ratings, pass their chores to the next flatmate (logic.next_assignee)
            db.run("DELETE FROM members WHERE id = ?", (m["id"],))
            db.run("DELETE FROM ratings WHERE member = ?", (m["id"],))  # their ratings are no longer needed
            others = [i for i in members["id"] if i != m["id"]]
            if others:  # only if someone is left in the flat
                db.run("UPDATE chores SET assignee = ? WHERE assignee = ?", (logic.next_assignee(list(members["id"]), m["id"]), m["id"]))
            st.rerun()

  # add a new flatmate (app.py ticks them as home automatically), clear_on_submit empties the field afterwards
with st.form("add-member", clear_on_submit=True):
    new = st.text_input("New flatmate")
    if st.form_submit_button("Add") and new.strip():  # ignore an empty name
        db.run("INSERT INTO members (name) VALUES (?)", (new.strip(),))
        st.rerun()
