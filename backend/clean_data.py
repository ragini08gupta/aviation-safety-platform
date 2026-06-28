import pandas as pd

df = pd.read_csv("ntsb_data.csv", low_memory=False, encoding="latin-1")

# 1. Inspect what you're working with
print(df.shape)
print(df.dtypes)
print(df.isnull().sum())

# 2. Drop rows missing critical fields
df = df.dropna(subset=["Latitude", "Longitude", "Event.Date"])

# 3. Normalize country names
df["Country"] = df["Country"].str.strip().str.title()

# 4. Parse dates
df["Event.Date"] = pd.to_datetime(df["Event.Date"], errors="coerce")
df = df.dropna(subset=["Event.Date"])
df["year"] = df["Event.Date"].dt.year

# 5. Fill remaining nulls with None
df = df.where(pd.notnull(df), other=None)

# 6. Save cleaned version
df.to_csv("ntsb_cleaned.csv", index=False)
print("Cleaned. Rows remaining:", len(df))