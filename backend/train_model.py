"""
Day 8 — train the severity predictor.

Trains a Logistic Regression classifier on NTSB accident data to predict
severity (Fatal / Serious / Minor) from: phase of flight, aircraft type,
weather condition, and number of engines.

Run from backend/ with your venv active:

    python train_model.py

Produces model.pkl in the same folder, containing the trained model AND
the label encoders needed to encode new incoming requests the same way
the training data was encoded (this is required for /api/predict to work
correctly on unseen categorical values — see notes below).
"""

import sqlite3
import pandas as pd
import joblib
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import accuracy_score, f1_score, classification_report

DB_PATH = "aviation.db"
MODEL_PATH = "model.pkl"

FEATURE_COLUMNS = {
    "Broad.phase.of.flight": "phase",
    "Aircraft.Category": "aircraft_type",
    "Weather.Condition": "weather",
    "Number.of.Engines": "engines",
}


def load_data():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query(
        """
        SELECT
            "Broad.phase.of.flight",
            "Aircraft.Category",
            "Weather.Condition",
            "Number.of.Engines",
            "Injury.Severity"
        FROM accidents
        """,
        conn,
    )
    conn.close()
    return df


def map_severity(raw):
    """
    Collapse the messy real-world Injury.Severity values into the 3 classes
    the roadmap asks for (Fatal / Serious / Minor).

    NOTE — data reality check: literal "Serious" and "Minor" values are rare
    (~1% of rows combined). "Non-Fatal" and "Incident" are folded into
    "Minor" since neither indicates a death and neither was escalated to
    "Serious" by the original reporting. Rows with no usable severity value
    are dropped entirely (returns None, filtered out before training).
    """
    if raw is None:
        return None

    text = str(raw).strip().lower()

    if text.startswith("fatal"):
        return "Fatal"
    if text == "serious":
        return "Serious"
    if text in ("non-fatal", "minor", "incident"):
        return "Minor"

    # "Unavailable", empty, or anything unrecognized — can't label this row
    return None


def prepare_features(df):
    df = df.rename(columns=FEATURE_COLUMNS)

    # Categorical nulls -> an explicit "Unknown" category rather than dropping
    # the row. Missing phase/aircraft_type/weather is itself informative and
    # common enough in this dataset (up to 66% null for phase) that dropping
    # those rows would throw away most of the data.
    for col in ["phase", "aircraft_type", "weather"]:
        df[col] = df[col].fillna("Unknown")

    # Engine count null -> 0, matching the convention documented in SCHEMA.md
    df["engines"] = df["engines"].fillna(0)

    return df


def encode_features(df, encoders=None):
    """
    Label-encode the 3 categorical features. If `encoders` is provided
    (inference time), reuse the SAME encoders fit during training instead of
    fitting new ones — otherwise "Cessna" might map to a different integer
    at prediction time than it did at training time, silently corrupting
    every prediction. If `encoders` is None (training time), fit fresh ones
    and return them so they can be saved alongside the model.
    """
    fit_new = encoders is None
    if fit_new:
        encoders = {}

    for col in ["phase", "aircraft_type", "weather"]:
        if fit_new:
            le = LabelEncoder()
            df[col + "_enc"] = le.fit_transform(df[col])
            encoders[col] = le
        else:
            le = encoders[col]
            # Handle categories seen at prediction time that never appeared
            # in training (e.g. a new aircraft type). Map anything unseen to
            # the encoder's "Unknown" class if present, else to 0, rather
            # than throwing a ValueError and crashing the request.
            known = set(le.classes_)

            def safe_encode(value):
                if value in known:
                    return le.transform([value])[0]
                if "Unknown" in known:
                    return le.transform(["Unknown"])[0]
                return 0

            df[col + "_enc"] = df[col].apply(safe_encode)

    return df, encoders


def main():
    print("Loading data from aviation.db ...")
    df = load_data()
    print(f"  {len(df)} rows loaded")

    df["target"] = df["Injury.Severity"].apply(map_severity)
    before = len(df)
    df = df.dropna(subset=["target"])
    print(f"  Dropped {before - len(df)} rows with no usable severity label")
    print(f"  Class distribution:\n{df['target'].value_counts()}")

    df = prepare_features(df)
    df, encoders = encode_features(df)

    X = df[["phase_enc", "aircraft_type_enc", "weather_enc", "engines"]]
    y = df["target"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    print("\nTraining Logistic Regression ...")
    model = LogisticRegression(max_iter=1000)
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)
    acc = accuracy_score(y_test, y_pred)
    f1_macro = f1_score(y_test, y_pred, average="macro")

    print(f"\nAccuracy: {acc:.4f}")
    print(f"F1 (macro): {f1_macro:.4f}")
    print("\nFull classification report:")
    print(classification_report(y_test, y_pred))

    bundle = {
        "model": model,
        "encoders": encoders,
        "feature_order": ["phase_enc", "aircraft_type_enc", "weather_enc", "engines"],
        "classes": list(model.classes_),
    }
    joblib.dump(bundle, MODEL_PATH)
    print(f"\nSaved model + encoders to {MODEL_PATH}")


if __name__ == "__main__":
    main()
