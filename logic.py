"""The rules of the app as plain functions: no Streamlit, no database, so they are easy to test."""
# Idea: our own. Implementation: written with help from Claude (Anthropic, AI).
import re

  # db.py stores lists as comma text, these two helpers turn it back into Python lists
def ids(text) -> list[int]:
    """'1,3' -> [1, 3]"""
    return [int(x) for x in str(text).split(",") if x.strip()]


def words(text) -> list[str]:
    """'Tofu, mushrooms' -> ['tofu', 'mushrooms']"""
      # same as ids(), but for words, all lower case
    return [w.strip().lower() for w in str(text).split(",") if w.strip()]


# -- Fair Split --
def balances(member_ids, expenses) -> dict:
    """expenses = list of (payer, amount_chf, shared_by ids).
    Result per person: positive = gets money back, negative = owes money."""
    bal = {m: 0.0 for m in member_ids}                        # everyone starts at 0
    for payer, amount, shared_by in expenses:
        if not shared_by:                                     # nobody shares it: skip (would divide by zero)
            continue
        bal[payer] = bal.get(payer, 0) + amount               # the payer laid out the whole amount
        for m in shared_by:
            bal[m] = bal.get(m, 0) - amount / len(shared_by)  # everyone sharing owes an equal part
    return bal    # all balances together always add up to 0


def settle(bal: dict) -> list[tuple]:
    """Few transfers that bring every balance to zero: the biggest debtor pays the biggest creditor, repeat.
    Returns (from, to, amount) tuples.

    This is a greedy method: simple and usually needs few transfers, but it does not guarantee
    the smallest possible number of transfers (finding that is a much harder problem).
    Example: A +20, B -10, C -10 -> B pays A 10, C pays A 10.
    """
    # 0.005 = half a Rappen: dividing (e.g. 10 / 3) leaves tiny leftovers from decimal rounding,
    # which we treat as zero so nobody gets a "CHF 0.00" transfer
    creditors = sorted([[m, v] for m, v in bal.items() if v > 0.005], key=lambda x: -x[1])  # get money back, biggest first
    debtors = sorted([[m, -v] for m, v in bal.items() if v < -0.005], key=lambda x: -x[1])  # owe money (as positive numbers), biggest first
    transfers, i, j = [], 0, 0  # i = current debtor, j = current creditor
    while i < len(debtors) and j < len(creditors):  # until one side is used up
        pay = min(debtors[i][1], creditors[j][1])  # as much as both sides allow
        transfers.append((debtors[i][0], creditors[j][0], round(pay, 2)))
        debtors[i][1] -= pay
        creditors[j][1] -= pay
        if debtors[i][1] < 0.005:   # this debtor is done, move on to the next
            i += 1
        if creditors[j][1] < 0.005:  # this creditor is fully paid back, move on to the next
            j += 1
    return [t for t in transfers if t[2] >= 0.01]  # drop transfers below 1 Rappen


# -- Cleaning rota --
def next_assignee(member_ids: list, current):
    """The next person in flat order; after the last one it starts again at the first."""
    if current not in member_ids:                # current person moved out: start with the first flatmate
        return member_ids[0]
      # position + 1; % makes it wrap around: with 3 people, position 3 -> 3 % 3 = 0 = first person
    return member_ids[(member_ids.index(current) + 1) % len(member_ids)]


# ---------- Cooking ----------
# How strict a person is / which people a recipe can serve. A recipe fits if its level >= the person's level.
DIET_LEVEL = {"any": 0, "meat": 0, "pesce": 1, "veg": 2, "vegan": 3}


def blockers(recipe: dict, people: list[dict]) -> list[str]:
    """Why a recipe doesn't work for the people at the table. Empty list = it suits everyone."""
    out = []
    text = (recipe["name"] + " " + recipe["ingredients"]).lower()
    for p in people:
        if DIET_LEVEL[p["diet"]] > DIET_LEVEL[recipe["diet"]]:
            out.append(f"{p['name']} is {p['diet']}")
        for a in set(words(p["allergies"])) & set(words(recipe["allergens"])):
            out.append(f"{p['name']} can't eat {a}")
        for w in words(p["dislikes"]):
            # whole words only (plural allowed): 'egg' blocks 'eggs' but not 'eggplant', 'pea' not 'peanut'
            if re.search(rf"\b{re.escape(w)}(s|es)?\b", text):
                out.append(f"{p['name']} doesn't like {w}")
    return out
