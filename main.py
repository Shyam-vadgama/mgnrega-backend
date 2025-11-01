from fastapi import FastAPI, Depends
import sqlite3
import requests

app = FastAPI()

DATABASE = "mgnrega.db"

def get_db():
    db = sqlite3.connect(DATABASE)
    try:
        yield db
    finally:
        db.close()

def create_tables(db: sqlite3.Connection):
    cursor = db.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS mgnrega_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            state_name TEXT,
            district_name TEXT,
            data TEXT
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS states (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            state_name TEXT UNIQUE
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS districts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            state_name TEXT,
            district_name TEXT
        )
    """)
    db.commit()

@app.on_event("startup")
def startup_event():
    with sqlite3.connect(DATABASE) as db:
        create_tables(db)

@app.get("/")
def read_root():
    return {"Hello": "World"}

@app.get("/fetch-data")
def fetch_data(db: sqlite3.Connection = Depends(get_db)):
    api_url = "https://api.data.gov.in/resource/3b01bcb8-06fb-42ee-b9c0-152906691961?api-key=579b464db66ec23bdd000001cdd3946e44ce424f7b21b7263b724178&format=json&offset=0&limit=1000"
    response = requests.get(api_url)
    data = response.json()

    cursor = db.cursor()
    cursor.execute("DELETE FROM mgnrega_data")
    cursor.execute("DELETE FROM states")
    cursor.execute("DELETE FROM districts")

    for record in data['records']:
        state_name = record['state_name']
        district_name = record['district_name']
        
        cursor.execute("INSERT OR IGNORE INTO states (state_name) VALUES (?)", (state_name,))
        cursor.execute("INSERT INTO districts (state_name, district_name) VALUES (?, ?)", (state_name, district_name))
        cursor.execute("INSERT INTO mgnrega_data (state_name, district_name, data) VALUES (?, ?, ?)", (state_name, district_name, str(record)))
    
    db.commit()
    return {"message": "Data fetched and stored successfully"}

@app.get("/get-states")
def get_states(db: sqlite3.Connection = Depends(get_db)):
    cursor = db.cursor()
    cursor.execute("SELECT state_name FROM states")
    rows = cursor.fetchall()
    return {"states": [row[0] for row in rows]}

@app.get("/get-districts")
def get_districts(state: str, db: sqlite3.Connection = Depends(get_db)):
    cursor = db.cursor()
    cursor.execute("SELECT district_name FROM districts WHERE state_name = ?", (state,))
    rows = cursor.fetchall()
    return {"districts": [row[0] for row in rows]}

@app.get("/get-data")
def get_data(state: str, district: str, db: sqlite3.Connection = Depends(get_db)):
    cursor = db.cursor()
    cursor.execute("SELECT data FROM mgnrega_data WHERE state_name = ? AND district_name = ?", (state, district))
    rows = cursor.fetchall()
    return {"data": [row[0] for row in rows]}