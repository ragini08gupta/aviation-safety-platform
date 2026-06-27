import pandas as pd
import sqlite3

df = pd.read_csv("ntsb_cleaned.csv", low_memory=False, encoding="latin-1")

conn = sqlite3.connect("aviation.db")

df.to_sql("accidents", conn, if_exists="replace", index=False)

cursor = conn.cursor()
cursor.execute("SELECT COUNT(*) FROM accidents")
print("Rows in DB:", cursor.fetchone()[0])

conn.close()