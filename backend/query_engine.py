# backend/query_engine.py

import pandas as pd
import numpy as np

# -----------------------------
# Load datasets
# -----------------------------
DS1_PATH = "data/health_dataset_1.csv"
DS2_PATH = "data/health_dataset_2.csv"

ds1_raw = pd.read_csv(DS1_PATH)
ds2_raw = pd.read_csv(DS2_PATH)

from backend.temp_join import temp_join

# -----------------------------
# Data Cleaning
# -----------------------------
def clean_dataset(df):
    # 1. normalize column names
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]

    # 2. numeric columns (coerce all)
    numeric_cols = [
        "blood_pressure_abnormality",
        "level_of_hemoglobin",
        "genetic_pedigree_coefficient",
        "age", "bmi",
        "pregnancy",
        "smoking",
        "salt_content_in_the_diet",
        "alcohol_consumption_per_day",
        "level_of_stress",
        "chronic_kidney_disease",
        "adrenal_and_thyroid_disorders"
    ]

    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    # fill missing numerics with 0
    for col in numeric_cols:
        if col in df.columns:
            df[col] = df[col].fillna(0)

    # 3. sex → convert to 0/1
    if "sex" in df.columns:
        df["sex"] = df["sex"].astype(str).str.strip().str.upper()
        df["sex"] = df["sex"].replace({"M": 1, "F": 0, "1": 1, "0": 0})
        df["sex"] = pd.to_numeric(df["sex"], errors="coerce").fillna(0).astype(int)

    # 4. pregnancy rules
    if "pregnancy" in df.columns:
        df["pregnancy"] = df["pregnancy"].apply(lambda x: 1 if x == 1 else 0)
        # males cannot be pregnant
        if "sex" in df.columns:
            df.loc[df["sex"] == 1, "pregnancy"] = 0

    # 5. patient number → int
    if "patient_number" in df.columns:
        df["patient_number"] = pd.to_numeric(df["patient_number"], errors="coerce").fillna(-1).astype(int)

    return df


# clean both datasets
ds1 = clean_dataset(ds1_raw)
ds2 = clean_dataset(ds2_raw)

# ds2 specific fixes (steps)
if "physical_activity" in ds2.columns:
    ds2["physical_activity"] = pd.to_numeric(ds2["physical_activity"], errors="coerce").fillna(0).astype(int)

# flush NaN row-level
ds1 = ds1.fillna(0)
ds2 = ds2.fillna(0)

# -----------------------------
# SAFE EXEC SANDBOX
# -----------------------------
BLACKLIST = [
    # these will be checked *after cleaning*
    "open(", "exec(", "eval(", "subprocess",
    "os.", "sys.", "socket", "requests", "shutil",
    "pickle", "multiprocessing", "threading"
]

ALLOWED_BUILTINS = {
    "len": len,
    "min": min,
    "max": max,
    "sum": sum,
    "sorted": sorted,
    "round": round,
    "abs": abs,
}


def clean_code(code: str) -> str:
    """
    Pre-clean unsafe patterns so they cannot execute.
    """
    code = code.replace("from ", "# from-blocked ")
    code = code.replace("import ", "# import-blocked ")
    code = code.replace("__", "# dunder-blocked ")
    return code


def is_safe_code(code: str) -> (bool, str):
    cleaned = clean_code(code)
    lower = cleaned.lower()

    # check for unsafe tokens
    for bad in BLACKLIST:
        if bad in lower:
            return False, f"Disallowed token found: {bad}"

    # final answer must be assigned here
    if "result" not in cleaned:
        return False, "Generated code must assign the final answer to `result`."

    return True, cleaned


def execute_user_code(code: str):
    """
    Executes LLM-generated python code with restricted globals.
    """
    safe, cleaned_or_reason = is_safe_code(code)
    if not safe:
        return {"error": f"Unsafe code rejected: {cleaned_or_reason}"}

    cleaned_code = cleaned_or_reason

    safe_globals = {
        "__builtins__": ALLOWED_BUILTINS,
        "pd": pd,
        "np": np,
        "ds1": ds1,
        "ds2": ds2,
        "temp_join": temp_join,
    }
    safe_locals = {}

    try:
        exec(cleaned_code, safe_globals, safe_locals)
    except Exception as e:
        return {"error": f"Execution error: {e}"}

    if "result" in safe_locals:
        return {"result": safe_locals["result"]}

    if "result" in safe_globals:
        return {"result": safe_globals["result"]}

    return {"error": "Execution finished but `result` not found."}
