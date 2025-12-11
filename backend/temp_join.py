# backend/temp_join.py

import pandas as pd

def temp_join(ds1, ds2, ds2_day_window=7):
    """
    Joins ds1 and ds2 by patient_number and filters last N days of activity.
    Assumes cleaned lowercase column names.
    """

    # ensure correct column names exist
    if "patient_number" not in ds1.columns:
        raise KeyError("ds1 missing 'patient_number'")
    if "patient_number" not in ds2.columns:
        raise KeyError("ds2 missing 'patient_number'")
    if "day_number" not in ds2.columns:
        raise KeyError("ds2 missing 'day_number'")

    # Filter last N days
    filtered_ds2 = ds2[ds2["day_number"] >= (ds2["day_number"].max() - ds2_day_window + 1)]

    # Merge on patient_number
    merged = pd.merge(
        ds1,
        filtered_ds2,
        on="patient_number",
        how="inner"
    )

    return merged
