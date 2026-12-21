"""Synthetic airline on-time-performance data for the OpenMetadata POC.

Everything here is invented. Carriers are fictional. Airports use real public IATA codes only as
labels. One seeded run produces every file, so the numbers agree across platforms:

  Databricks   -> out/databricks/flights.csv, delay_events.csv          (fact tables)
  PostgreSQL   -> out/postgres/*.csv                                    (reference + maintenance)
  Google Drive -> out/drive/*.md (source for the documents) + delay_cause_guide.csv (a sheet)
  Local stand-in for Databricks (used by the agent POC) -> out/lakehouse_standin.sqlite
"""
import csv
import random
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

random.seed(20261210)
OUT = Path(__file__).parent / "out"
for sub in ("databricks", "postgres", "drive"):
    (OUT / sub).mkdir(parents=True, exist_ok=True)

AIRPORTS = [
    ("DEL", "Delhi", "Delhi", 28.56, 77.10, 1.00),
    ("BOM", "Mumbai", "Maharashtra", 19.09, 72.87, 1.00),
    ("BLR", "Bengaluru", "Karnataka", 13.20, 77.71, 0.85),
    ("MAA", "Chennai", "Tamil Nadu", 12.99, 80.17, 0.80),
    ("HYD", "Hyderabad", "Telangana", 17.24, 78.43, 0.75),
    ("CCU", "Kolkata", "West Bengal", 22.65, 88.45, 0.75),
    ("GOI", "Goa", "Goa", 15.38, 73.83, 0.40),
    ("PNQ", "Pune", "Maharashtra", 18.58, 73.92, 0.45),
    ("AMD", "Ahmedabad", "Gujarat", 23.07, 72.63, 0.55),
    ("COK", "Kochi", "Kerala", 10.15, 76.40, 0.50),
    ("JAI", "Jaipur", "Rajasthan", 26.82, 75.81, 0.40),
    ("LKO", "Lucknow", "Uttar Pradesh", 26.76, 80.88, 0.35),
]
# base weather/congestion pressure per airport (higher = more delays)
PRESSURE = {"DEL": 1.5, "BOM": 1.4, "CCU": 1.1, "BLR": 1.0, "MAA": 1.0, "HYD": 0.8,
            "GOI": 0.9, "PNQ": 0.7, "AMD": 0.7, "COK": 0.9, "JAI": 0.6, "LKO": 0.6}

CARRIERS = [("SB", "SkyBridge Air"), ("MR", "Meridian Airways")]

CAUSES = [  # code, category, name, description, carrier_controllable
    ("MX01", "Carrier", "Technical fault", "Unscheduled maintenance on the aircraft before departure.", True),
    ("CR01", "Carrier", "Crew availability", "Crew legality, shortage or late crew connection.", True),
    ("GH01", "Carrier", "Ground handling", "Baggage, cleaning, catering or fuelling overran.", True),
    ("LI01", "Late inbound", "Late inbound aircraft", "The same aircraft arrived late from its previous flight.", False),
    ("WX01", "Weather", "Weather", "Fog, storm or low visibility at origin, destination or en route.", False),
    ("AT01", "Air traffic", "ATC restriction", "Air traffic control flow or slot restriction.", False),
    ("AP01", "Airport", "Airport congestion", "Runway or gate congestion at the airport.", False),
    ("SC01", "Security", "Security", "Security screening or an airport security event.", False),
]
CAUSE_W = {"MX01": 11, "CR01": 8, "GH01": 10, "LI01": 30, "WX01": 14, "AT01": 12, "AP01": 11, "SC01": 4}

FAULTS = [  # ata chapter, description, manual ref
    ("29-10", "Hydraulic system A pressure low", "MM-29-10"),
    ("32-30", "Landing gear retraction fault", "MM-32-30"),
    ("21-30", "Cabin pressure controller fault", "MM-21-30"),
    ("34-10", "Air data sensor discrepancy", "MM-34-10"),
    ("73-20", "Engine fuel metering anomaly", "MM-73-20"),
]

MODELS = [("A320", 180), ("B737-800", 189), ("ATR72", 70)]

# ---------------------------------------------------------------- aircraft
aircraft = []
for i in range(1, 31):
    model, seats = MODELS[0] if i <= 14 else MODELS[1] if i <= 24 else MODELS[2]
    carrier = "SB" if i % 2 else "MR"
    aircraft.append((f"VT-{carrier[0]}{i:02d}", carrier, model, seats, 2012 + (i % 11)))

# ---------------------------------------------------------------- flights
START = datetime(2026, 9, 1)
DAYS = 75
flights, delays = [], []
fid = 100000
did = 500000
route_pairs = [(a[0], b[0]) for a in AIRPORTS for b in AIRPORTS
               if a[0] != b[0] and random.random() < 0.30]
route_pairs = route_pairs[:34]

for day in range(DAYS):
    d0 = START + timedelta(days=day)
    month_factor = 1.35 if d0.month in (11,) else 1.0  # winter fog season
    for (o, dst) in route_pairs:
        for _ in range(random.choice((1, 1, 2))):
            ac = random.choice(aircraft)
            carrier = ac[1]
            dep_h = random.choice((6, 7, 8, 9, 11, 13, 15, 17, 18, 20, 21))
            sched_dep = d0 + timedelta(hours=dep_h, minutes=random.choice((0, 10, 20, 30, 40, 50)))
            block = random.randint(70, 170)
            sched_arr = sched_dep + timedelta(minutes=block)
            fid += 1
            number = f"{carrier}{random.randint(100, 899)}"
            cancelled = random.random() < 0.012
            dep_delay = arr_delay = 0
            cause = None
            if not cancelled:
                p_delay = min(0.62, 0.20 * (PRESSURE[o] + PRESSURE[dst]) / 2 * month_factor)
                if (dep_h >= 17):
                    p_delay *= 1.25
                if random.random() < p_delay:
                    codes, weights = zip(*CAUSE_W.items())
                    cause = random.choices(codes, weights)[0]
                    if cause == "WX01" and d0.month != 11 and random.random() < 0.5:
                        cause = "LI01"
                    base = {"MX01": 75, "CR01": 55, "GH01": 32, "LI01": 40, "WX01": 68,
                            "AT01": 38, "AP01": 30, "SC01": 45}[cause]
                    dep_delay = max(5, int(random.gauss(base, base * 0.45)))
                    arr_delay = max(0, dep_delay + random.randint(-12, 8))
                else:
                    dep_delay = random.randint(-6, 9)
                    arr_delay = dep_delay + random.randint(-8, 6)
            act_dep = None if cancelled else sched_dep + timedelta(minutes=dep_delay)
            act_arr = None if cancelled else sched_arr + timedelta(minutes=arr_delay)
            flights.append((
                fid, number, carrier, o, dst, ac[0],
                sched_dep.isoformat(sep=" "), act_dep.isoformat(sep=" ") if act_dep else "",
                sched_arr.isoformat(sep=" "), act_arr.isoformat(sep=" ") if act_arr else "",
                "CANCELLED" if cancelled else "OPERATED",
                "" if cancelled else dep_delay, "" if cancelled else arr_delay,
            ))
            if cause and arr_delay >= 15:
                did += 1
                delays.append((did, fid, cause, dep_delay, arr_delay))

# ---------------------------------------------------------------- maintenance events
maint = []
mid = 9000
for _ in range(140):
    ac = random.choice(aircraft)
    ata, desc, ref = random.choice(FAULTS)
    day = START + timedelta(days=random.randint(0, DAYS - 1), hours=random.randint(0, 20))
    hours_out = random.choice((1, 2, 3, 4, 6, 9, 14))
    mid += 1
    maint.append((mid, ac[0], day.date().isoformat(), ata, desc, ref, hours_out))


def write_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)


write_csv(OUT / "databricks/flights.csv",
          ["flight_id", "flight_number", "carrier_code", "origin", "destination", "tail_number",
           "scheduled_departure", "actual_departure", "scheduled_arrival", "actual_arrival",
           "status", "departure_delay_min", "arrival_delay_min"], flights)
write_csv(OUT / "databricks/delay_events.csv",
          ["delay_id", "flight_id", "cause_code", "departure_delay_min", "arrival_delay_min"], delays)
write_csv(OUT / "postgres/airports.csv",
          ["iata_code", "city", "region", "latitude", "longitude", "traffic_index"],
          [(a[0], a[1], a[2], a[3], a[4], a[5]) for a in AIRPORTS])
write_csv(OUT / "postgres/carriers.csv", ["carrier_code", "carrier_name"], CARRIERS)
write_csv(OUT / "postgres/aircraft.csv",
          ["tail_number", "carrier_code", "model", "seats", "year_built"], aircraft)
write_csv(OUT / "postgres/delay_cause_codes.csv",
          ["cause_code", "category", "name", "description", "carrier_controllable"],
          [(c[0], c[1], c[2], c[3], str(c[4]).lower()) for c in CAUSES])
write_csv(OUT / "postgres/maintenance_events.csv",
          ["event_id", "tail_number", "event_date", "ata_chapter", "fault_description",
           "manual_ref", "hours_out_of_service"], maint)
write_csv(OUT / "drive/delay_cause_guide.csv",
          ["cause_code", "category", "name", "who_can_fix_it", "escalate_after_min"],
          [(c[0], c[1], c[2], "Airline" if c[4] else "External", 45 if c[4] else 90) for c in CAUSES])

# ---------------------------------------------------------------- stand-in query engine
db = OUT / "lakehouse_standin.sqlite"
if db.exists():
    db.unlink()
con = sqlite3.connect(db)
con.executescript("""
CREATE TABLE flights(flight_id INT, flight_number TEXT, carrier_code TEXT, origin TEXT,
  destination TEXT, tail_number TEXT, scheduled_departure TEXT, actual_departure TEXT,
  scheduled_arrival TEXT, actual_arrival TEXT, status TEXT, departure_delay_min INT, arrival_delay_min INT);
CREATE TABLE delay_events(delay_id INT, flight_id INT, cause_code TEXT, departure_delay_min INT, arrival_delay_min INT);
CREATE TABLE airports(iata_code TEXT, city TEXT, region TEXT, latitude REAL, longitude REAL, traffic_index REAL);
CREATE TABLE delay_cause_codes(cause_code TEXT, category TEXT, name TEXT, description TEXT, carrier_controllable TEXT);
CREATE TABLE aircraft(tail_number TEXT, carrier_code TEXT, model TEXT, seats INT, year_built INT);
CREATE TABLE maintenance_events(event_id INT, tail_number TEXT, event_date TEXT, ata_chapter TEXT,
  fault_description TEXT, manual_ref TEXT, hours_out_of_service INT);
""")
con.executemany("INSERT INTO flights VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                [tuple(None if v == "" else v for v in r) for r in flights])
con.executemany("INSERT INTO delay_events VALUES (?,?,?,?,?)", delays)
con.executemany("INSERT INTO airports VALUES (?,?,?,?,?,?)", [(a[0], a[1], a[2], a[3], a[4], a[5]) for a in AIRPORTS])
con.executemany("INSERT INTO delay_cause_codes VALUES (?,?,?,?,?)", [(c[0], c[1], c[2], c[3], str(c[4]).lower()) for c in CAUSES])
con.executemany("INSERT INTO aircraft VALUES (?,?,?,?,?)", aircraft)
con.executemany("INSERT INTO maintenance_events VALUES (?,?,?,?,?,?,?)", maint)
con.commit()

operated = [f for f in flights if f[10] == "OPERATED"]
ontime = [f for f in operated if int(f[12]) < 15]
print(f"flights={len(flights)} operated={len(operated)} cancelled={len(flights)-len(operated)}")
print(f"delay_events={len(delays)} maintenance_events={len(maint)} aircraft={len(aircraft)}")
print(f"On-time performance (arrival delay < 15 min, operated flights): {100*len(ontime)/len(operated):.1f}%")
con.close()
