"""Database: one SQLite file (wg.sqlite) with one table per kind of data.

Lists (who shares an expense, allergies, ...) are stored as comma-separated text, e.g. "1,3".
"""
# Idea: our own. Implementation: written with help from Claude (Anthropic, AI).

  # Only  file talking to wg.sqlite, all pages call run(), table(), members() or names() from here

import os                   
import sqlite3                 # Database

import pandas as pd            # tabletool -> raturns as panda tables 


  # path to wg.sqlite: always in the same folder as db.py
DB_PATH = os.environ.get("WG_DB", os.path.join(os.path.dirname(os.path.abspath(__file__)), "wg.sqlite"))


  # IF NOT EXISTS: build a table only if it is missing, so existing data stays when the app restarts.
  # AUTOINCREMENT: the database numbers new rows itself (1, 2, 3, ...). Text after -- is an SQL comment.
SCHEMA = """
CREATE TABLE IF NOT EXISTS members (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    name      TEXT NOT NULL,
    diet      TEXT NOT NULL DEFAULT 'any',   -- any / pesce / veg / vegan
    allergies TEXT NOT NULL DEFAULT '',      -- e.g. 'Gluten,Nuts'
    dislikes  TEXT NOT NULL DEFAULT '',      -- e.g. 'tofu,mushrooms'
    cuisines  TEXT NOT NULL DEFAULT ''       -- favourite cuisines, e.g. 'italian,indian'
);
CREATE TABLE IF NOT EXISTS expenses (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    title      TEXT,
    category   TEXT,
    date       TEXT,                          -- 'YYYY-MM-DD'
    amount     REAL,                          -- as typed in ...
    currency   TEXT,                          -- ... in this currency
    amount_chf REAL,                          -- converted once when saved, never again
    payer      INTEGER,                       -- member id
    shared_by  TEXT                           -- member ids, e.g. '1,2,4'
);
CREATE TABLE IF NOT EXISTS ratings (
    member INTEGER,
    recipe TEXT,
    score  INTEGER,                           -- 1 to 10
    date   TEXT,
    PRIMARY KEY (member, recipe)              -- one rating per person and dish; a new one replaces the old
);
CREATE TABLE IF NOT EXISTS chores (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    title      TEXT,
    every_days INTEGER,
    due        TEXT,
    assignee   INTEGER
);
CREATE TABLE IF NOT EXISTS shopping (
    id   INTEGER PRIMARY KEY AUTOINCREMENT,
    item TEXT,
    done INTEGER DEFAULT 0                    -- 0 = still to buy, 1 = in the trolley
);
CREATE TABLE IF NOT EXISTS plan (pos INTEGER PRIMARY KEY, recipe TEXT);  -- week plan: pos 0 = Monday, recipe = id
"""

  # once at start: open wg.sqlite (created if missing), build the tables, close
_con = sqlite3.connect(DB_PATH) #connection -> opens wg.sqlite, newly built if not existing
_con.executescript(SCHEMA)  
_con.close()


def run(sql: str, params=()) -> None:
    """Run a statement that changes data (INSERT, UPDATE, DELETE)."""
      # The pages pass the SQL command in
    # Never build SQL by gluing user input into the string: the ? placeholders prevent SQL injection.
    con = sqlite3.connect(DB_PATH)     # open wg.sqlite
    con.execute(sql, params)           
    con.commit()                       # save for good, without it the change is lost
    con.close()                        


def table(sql: str, params=()) -> pd.DataFrame:
    """Run a SELECT and get the result as a pandas DataFrame."""
      # The pages use the result for lists, charts, sums and filters.
    con = sqlite3.connect(DB_PATH)
    result = pd.read_sql_query(sql, con, params=params)     # output as table
    con.close()
    return result


def members() -> pd.DataFrame:
    """All flatmates, in the order they were added (= order of the cleaning rota)."""
    return table("SELECT * FROM members ORDER BY id")       # ask table for flatmates 
    


def names() -> dict:
    """{member id: name}, used everywhere to show names instead of ids."""
    m = members()
    return dict(zip(m["id"], m["name"]))   # pairs the columns -> 1: Oskar, 2: Bene ...
