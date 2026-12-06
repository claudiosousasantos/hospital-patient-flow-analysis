# Hospital Patient Flow Analysis

A Python script that turns a raw stream of ADT events (Admit, Discharge, Transfer: the messages hospital systems send whenever a patient is admitted, moved, or sent home) into patient stays, length of stay, time spent in each unit, and bed occupancy through the day.

## How it works
1. **Prepare the feed:** translate the event codes (A01 admit, A02 transfer, A03 discharge, A13 cancel discharge) into plain names, remove duplicate events by ID, and sort by encounter and time, since the feed arrives out of order
2. **Apply cancelled discharges:** when a "cancel discharge" arrives, remove it together with the discharge it undoes, so the patient is treated as still in the hospital
3. **Build one row per stay:** admit time, discharge time, number of transfers, and a status: DISCHARGED, IN HOUSE (no discharge yet), NO ADMIT EVENT, or BAD TIMESTAMPS (discharge recorded before admit)
4. **Length of stay** in hours, measured to a snapshot time (18:00) for patients still in the hospital
5. **Unit segments:** the time each patient spent in each unit, from one event to the next
6. **Census and capacity:** how many patients are in each unit at a given moment, compared with the number of beds, and labeled OK, BUSY, FULL, or OVER CAPACITY
7. **Hourly census** from 06:00 to 18:00, and the peak for each unit
8. Exports the stays table and the hourly census to CSV

## Example results (sample data)

- 26 events received: 1 duplicate, 2 events removed for one cancelled discharge (the discharge and its cancellation), 23 kept
- 13 stays: 8 in house, 3 discharged, and 2 with data problems (E111 has a discharge before its admit, and E112 has a discharge with no admit)
- Patient P108's discharge at 16:20 was cancelled, so the stay continues with a transfer to the ICU at 17:10
- Average length of stay for the 3 discharged patients: 8.8 hours. One patient (P106) has been in the hospital 81 hours
- Average hours per unit stay: ED 2.3, ICU 3.5, Ward-A 12.1, Ward-B 32.1

| Unit | Beds | At 18:00 | Peak (first hour reached) | Peak status |
|------|------|----------|---------------------------|-------------|
| ED | 4 | 1 | 3 at 14:00 (75%) | BUSY |
| ICU | 2 | 2 (FULL) | 2 at 12:00 (100%) | FULL |
| Ward-A | 3 | 3 (FULL) | 4 at 13:00 (133%) | OVER CAPACITY |
| Ward-B | 3 | 2 | 2 at 06:00 (67%) | OK |

## How to run
```bash
python patient_flow.py
```
This creates `stays.csv` and `hourly_census.csv` in the same folder when run.

## What I learned
- Building stays and unit timelines from a stream of events instead of a table of records
- Translating codes with a dictionary, removing duplicates by ID, and sorting by group and time
- Using `iterrows()` with boolean masks to apply a rule (a cancellation removes the previous discharge)
- Combining several Series into one table with `pd.concat(axis=1)`, aligned on the encounter ID
- Classifying records with `.apply(axis=1)`, including data quality categories that are reported for fixing at the source instead of silently dropped
- Using `groupby().shift(-1)` to get each patient's next event time, which gives the duration in each unit
- Counting who is in a unit at a point in time: started at or before `t`, and not yet ended (or still ongoing), with a boundary rule so a transferring patient is counted only in the new unit
- Using `idxmax()` to find the peak hour

## Limitations
- **Educational only.** All data is simulated, and real patient identifiers are protected health information. Real ADT feeds have more event types.
- The 2 stays with data problems are left out of length of stay and the census, so the census is a minimum.
- Patients still in the hospital are measured up to the snapshot time, so unit averages mix finished and unfinished stays.
- Average length of stay covers only the 3 discharged patients, and leaves out everyone still in the hospital.
- The census is sampled once an hour, so a short peak between readings would be missed.
- ADT timestamps record when something was entered in the system, which can lag the real movement, so an over-capacity reading might be a recording delay and not a real overflow.

## Dependencies
Requires pandas:
```bash
pip install pandas
```
