import pandas as pd

df = pd.read_csv('ntsb_data.csv', encoding='latin-1', low_memory=False)

print("=== SHAPE (rows, columns) ===")
print(df.shape)

print("\n=== COLUMN NAMES ===")
for col in df.columns:
    print(col)

print("\n=== NULL COUNTS ===")
print(df.isnull().sum())

print("\n=== FIRST ROW ===")
print(df.iloc[0])