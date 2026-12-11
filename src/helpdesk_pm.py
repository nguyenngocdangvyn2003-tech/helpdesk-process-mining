"""Helper functions for the Helpdesk process-mining analysis.

Kept small on purpose: loading/cleaning the event log and turning it into
case-level and transition-level tables that the notebook analyses.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

CASE, ACT, RES, TS = "case_id", "activity", "resource", "timestamp"

# Activities that make up the core ticket-handling work.
CORE_ACTIVITIES = ["Assign seriousness", "Take in charge ticket", "Resolve ticket"]


def load_event_log(path: str | Path, dedupe_seconds: int = 60) -> pd.DataFrame:
    """Load the raw CSV and return a clean, time-ordered event log.

    Cleaning steps
    --------------
    1. Keep only the columns needed for process analysis and give them short names.
    2. Parse timestamps and sort events by case and time.
    3. Remove *system duplicates*: the same activity logged twice in a row for the
       same case within ``dedupe_seconds``. These are logging artefacts
       (e.g. "Resolve ticket" recorded twice one second apart), not real rework.
    """
    raw = pd.read_csv(path)
    df = raw.iloc[:, :4].copy()
    df.columns = [CASE, ACT, RES, TS]
    df[TS] = pd.to_datetime(df[TS], format="%Y/%m/%d %H:%M:%S.%f")
    # Natural case order ("Case 2" before "Case 10") keeps tables readable.
    df["_case_no"] = df[CASE].str.extract(r"(\d+)").astype(int)
    df = df.sort_values(["_case_no", TS], kind="stable").drop(columns="_case_no")

    prev_act = df.groupby(CASE)[ACT].shift()
    prev_ts = df.groupby(CASE)[TS].shift()
    is_dup = (df[ACT] == prev_act) & ((df[TS] - prev_ts).dt.total_seconds() <= dedupe_seconds)
    df.attrs["n_system_duplicates"] = int(is_dup.sum())
    return df.loc[~is_dup].reset_index(drop=True)


def to_pm4py(df: pd.DataFrame) -> pd.DataFrame:
    """Add the standard XES column names pm4py expects."""
    import pm4py

    return pm4py.format_dataframe(df, case_id=CASE, activity_key=ACT, timestamp_key=TS)


def case_table(df: pd.DataFrame) -> pd.DataFrame:
    """One row per ticket with the metrics used in the analysis.

    ``ttr_days`` (time to resolve) = first event -> last "Resolve ticket".
    ``close_gap_days`` = last "Resolve ticket" -> "Closed".
    """
    def summarise(g: pd.DataFrame) -> pd.Series:
        acts = g[ACT].tolist()
        resolves = g.loc[g[ACT] == "Resolve ticket", TS]
        closes = g.loc[g[ACT] == "Closed", TS]
        last_resolve = resolves.max() if len(resolves) else pd.NaT
        start = g[TS].iloc[0]
        return pd.Series({
            "start": start,
            "end": g[TS].iloc[-1],
            "n_events": len(g),
            "n_resources": g[RES].nunique(),
            "variant": " → ".join(acts),
            "has_wait": "Wait" in acts,
            "has_rework": any(acts.count(a) > 1 for a in CORE_ACTIVITIES),
            "has_upgrade": "Require upgrade" in acts,
            "has_sw_anomaly": "Create SW anomaly" in acts,
            "ttr_days": (last_resolve - start).total_seconds() / 86400 if pd.notna(last_resolve) else float("nan"),
            "close_gap_days": (closes.max() - last_resolve).total_seconds() / 86400
            if len(closes) and pd.notna(last_resolve) else float("nan"),
        })

    cases = df.groupby(CASE, sort=False).apply(summarise, include_groups=False)
    cases["throughput_days"] = (cases["end"] - cases["start"]).dt.total_seconds() / 86400
    return cases


def transition_table(df: pd.DataFrame) -> pd.DataFrame:
    """Every directly-follows step (A → B) with the time spent between them."""
    t = df[[CASE, ACT, TS]].copy()
    t["next_activity"] = t.groupby(CASE)[ACT].shift(-1)
    t["next_ts"] = t.groupby(CASE)[TS].shift(-1)
    t = t.dropna(subset=["next_activity"])
    t["hours"] = (t["next_ts"] - t[TS]).dt.total_seconds() / 3600
    return t[[CASE, ACT, "next_activity", "hours"]]
