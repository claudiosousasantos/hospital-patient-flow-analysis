import json
import pandas as pd

adt_feed = '''
[
 {"event_id": "EV019", "encounter_id": "E108", "patient_id": "P108", "event_type": "A02", "timestamp": "2024-01-15 17:10:00", "unit": "ICU"},
 {"event_id": "EV018", "encounter_id": "E108", "patient_id": "P108", "event_type": "A13", "timestamp": "2024-01-15 16:40:00", "unit": "ED"},
 {"event_id": "EV013", "encounter_id": "E106", "patient_id": "P106", "event_type": "A01", "timestamp": "2024-01-12 09:00:00", "unit": "Ward-B"},
 {"event_id": "EV024", "encounter_id": "E112", "patient_id": "P112", "event_type": "A03", "timestamp": "2024-01-15 12:00:00", "unit": "Ward-B"},
 {"event_id": "EV016", "encounter_id": "E108", "patient_id": "P108", "event_type": "A01", "timestamp": "2024-01-15 14:00:00", "unit": "ED"},
 {"event_id": "EV017", "encounter_id": "E108", "patient_id": "P108", "event_type": "A03", "timestamp": "2024-01-15 16:20:00", "unit": "ED"},
 {"event_id": "EV014", "encounter_id": "E107", "patient_id": "P107", "event_type": "A01", "timestamp": "2024-01-15 13:30:00", "unit": "ED"},
 {"event_id": "EV003", "encounter_id": "E101", "patient_id": "P101", "event_type": "A03", "timestamp": "2024-01-15 16:00:00", "unit": "Ward-A"},
 {"event_id": "EV002", "encounter_id": "E101", "patient_id": "P101", "event_type": "A02", "timestamp": "2024-01-15 08:30:00", "unit": "Ward-A"},
 {"event_id": "EV023", "encounter_id": "E111", "patient_id": "P111", "event_type": "A03", "timestamp": "2024-01-15 14:00:00", "unit": "ED"},
 {"event_id": "EV015", "encounter_id": "E107", "patient_id": "P107", "event_type": "A02", "timestamp": "2024-01-15 15:45:00", "unit": "Ward-B"},
 {"event_id": "EV005", "encounter_id": "E102", "patient_id": "P102", "event_type": "A02", "timestamp": "2024-01-15 09:15:00", "unit": "ICU"},
 {"event_id": "EV022", "encounter_id": "E111", "patient_id": "P111", "event_type": "A01", "timestamp": "2024-01-15 15:00:00", "unit": "ED"},
 {"event_id": "EV007", "encounter_id": "E103", "patient_id": "P103", "event_type": "A01", "timestamp": "2024-01-14 22:00:00", "unit": "Ward-B"},
 {"event_id": "EV008", "encounter_id": "E103", "patient_id": "P103", "event_type": "A03", "timestamp": "2024-01-15 11:00:00", "unit": "Ward-B"},
 {"event_id": "EV006", "encounter_id": "E102", "patient_id": "P102", "event_type": "A02", "timestamp": "2024-01-15 13:00:00", "unit": "Ward-A"},
 {"event_id": "EV021", "encounter_id": "E110", "patient_id": "P110", "event_type": "A01", "timestamp": "2024-01-15 09:00:00", "unit": "Ward-A"},
 {"event_id": "EV010", "encounter_id": "E104", "patient_id": "P104", "event_type": "A02", "timestamp": "2024-01-15 12:00:00", "unit": "ICU"},
 {"event_id": "EV012", "encounter_id": "E105", "patient_id": "P105", "event_type": "A03", "timestamp": "2024-01-15 14:30:00", "unit": "ED"},
 {"event_id": "EV002", "encounter_id": "E101", "patient_id": "P101", "event_type": "A02", "timestamp": "2024-01-15 08:30:00", "unit": "Ward-A"},
 {"event_id": "EV020", "encounter_id": "E109", "patient_id": "P109", "event_type": "A01", "timestamp": "2024-01-14 15:00:00", "unit": "Ward-A"},
 {"event_id": "EV001", "encounter_id": "E101", "patient_id": "P101", "event_type": "A01", "timestamp": "2024-01-15 06:10:00", "unit": "ED"},
 {"event_id": "EV009", "encounter_id": "E104", "patient_id": "P104", "event_type": "A01", "timestamp": "2024-01-15 10:20:00", "unit": "ED"},
 {"event_id": "EV004", "encounter_id": "E102", "patient_id": "P102", "event_type": "A01", "timestamp": "2024-01-15 07:00:00", "unit": "ED"},
 {"event_id": "EV025", "encounter_id": "E113", "patient_id": "P113", "event_type": "A01", "timestamp": "2024-01-15 17:20:00", "unit": "ED"},
 {"event_id": "EV011", "encounter_id": "E105", "patient_id": "P105", "event_type": "A01", "timestamp": "2024-01-15 11:00:00", "unit": "ED"}
]
'''

capacity_feed = '''
[
 {"unit": "ED", "beds": 4},
 {"unit": "ICU", "beds": 2},
 {"unit": "Ward-A", "beds": 3},
 {"unit": "Ward-B", "beds": 3}
]
'''

snapshot = pd.Timestamp("2024-01-15 18:00:00")

# ---------- 1. Load, translate, deduplicate, sort ----------
events = pd.DataFrame(json.loads(adt_feed))
events["timestamp"] = pd.to_datetime(events["timestamp"])

code_names = {"A01": "admit", "A02": "transfer", "A03": "discharge", "A13": "cancel_discharge"}
events["event_type"] = events["event_type"].map(code_names)

received = len(events)
events = events.drop_duplicates(subset=["event_id"])
duplicates = received - len(events)
events = events.sort_values(["encounter_id", "timestamp"]).reset_index(drop=True)

# ---------- 2. Apply cancelled discharges ----------
drop_ids = []
cancel_events = events[events["event_type"] == "cancel_discharge"]

for _, cancel in cancel_events.iterrows():
    same_encounter = events["encounter_id"] == cancel["encounter_id"]
    before_cancel = events["timestamp"] < cancel["timestamp"]
    is_discharge = events["event_type"] == "discharge"
    earlier_discharges = events[same_encounter & before_cancel & is_discharge]

    if len(earlier_discharges) > 0:
        drop_ids.append(earlier_discharges.iloc[-1]["event_id"])
    drop_ids.append(cancel["event_id"])

events = events[~events["event_id"].isin(drop_ids)]

print(f"Received {received} | duplicates {duplicates} | cancelled {len(drop_ids)} | kept {len(events)}")

# ---------- 3. One row per stay ----------
admit = events[events["event_type"] == "admit"].set_index("encounter_id")["timestamp"].rename("admit_time")
discharge = events[events["event_type"] == "discharge"].set_index("encounter_id")["timestamp"].rename("discharge_time")
transfers = events[events["event_type"] == "transfer"].groupby("encounter_id").size().rename("transfers")
patient = events.groupby("encounter_id")["patient_id"].first()

stays = pd.concat([patient, admit, discharge, transfers], axis=1)
stays["transfers"] = stays["transfers"].fillna(0).astype(int)


def stay_status(row):
    if pd.isnull(row["admit_time"]):
        return "NO ADMIT EVENT"
    elif pd.notnull(row["discharge_time"]) and row["discharge_time"] < row["admit_time"]:
        return "BAD TIMESTAMPS"
    elif pd.notnull(row["discharge_time"]):
        return "DISCHARGED"
    else:
        return "IN HOUSE"


stays["status"] = stays.apply(stay_status, axis=1)

print("\nSTAY STATUS")
print(stays["status"].value_counts())
print("\nEXCEPTIONS TO FIX AT THE SOURCE")
print(stays[stays["status"].isin(["NO ADMIT EVENT", "BAD TIMESTAMPS"])][["patient_id", "admit_time", "discharge_time", "status"]])

# ---------- 4. Length of stay ----------
valid = stays[stays["status"].isin(["DISCHARGED", "IN HOUSE"])].copy()
end_time = valid["discharge_time"].fillna(snapshot)
valid["los_hours"] = ((end_time - valid["admit_time"]).dt.total_seconds() / 3600).round(1)

discharged = valid[valid["status"] == "DISCHARGED"]
print(f"\nAverage length of stay (discharged): {discharged['los_hours'].mean():.1f} hours")
print("Stays over 72 hours:")
print(valid[valid["los_hours"] > 72][["patient_id", "los_hours"]])

# ---------- 5. Unit segments ----------
seg = events[events["encounter_id"].isin(valid.index)].copy()
seg["end_time"] = seg.groupby("encounter_id")["timestamp"].shift(-1)
seg = seg[seg["event_type"] != "discharge"].copy()
seg = seg.rename(columns={"timestamp": "start_time"})
seg["hours_in_unit"] = ((seg["end_time"].fillna(snapshot) - seg["start_time"]).dt.total_seconds() / 3600).round(1)

print("\nAVERAGE HOURS PER UNIT STAY")
print(seg.groupby("unit")["hours_in_unit"].agg(["count", "mean"]).round(1))

# ---------- 6. Census and capacity ----------
capacity = pd.DataFrame(json.loads(capacity_feed))


def census_at(t):
    started = seg["start_time"] <= t
    not_ended = (seg["end_time"] > t) | seg["end_time"].isna()
    here = seg[started & not_ended]
    counts = here.groupby("unit").size()

    result = {}
    for unit in capacity["unit"]:
        result[unit] = int(counts.get(unit, 0))
    return result


def occ_status(pct):
    if pct > 100:
        return "OVER CAPACITY"
    elif pct >= 90:
        return "FULL"
    elif pct >= 70:
        return "BUSY"
    else:
        return "OK"


now = census_at(snapshot)
occ = capacity.copy()
occ["patients"] = occ["unit"].map(now)
occ["occupancy_pct"] = (occ["patients"] / occ["beds"] * 100).round(0)
occ["status"] = occ["occupancy_pct"].apply(occ_status)

print(f"\nOCCUPANCY AT {snapshot:%H:%M}")
print(occ)

# ---------- 7. Hourly census and peaks ----------
hours = pd.date_range("2024-01-15 06:00", "2024-01-15 18:00", freq="60min")

census_rows = []
for t in hours:
    row = census_at(t)
    row["hour"] = t.strftime("%H:%M")
    census_rows.append(row)

census = pd.DataFrame(census_rows).set_index("hour")
print("\nHOURLY CENSUS")
print(census)

peak = pd.DataFrame({"peak_patients": census.max(), "peak_hour": census.idxmax()})
peak = peak.reset_index().rename(columns={"index": "unit"})
peak = pd.merge(peak, capacity, on="unit")
peak["peak_pct"] = (peak["peak_patients"] / peak["beds"] * 100).round(0)
peak["status"] = peak["peak_pct"].apply(occ_status)

print("\nPEAK OCCUPANCY")
print(peak)

stays.to_csv("stays.csv")
census.to_csv("hourly_census.csv")