"""Binds the airline ontology to the catalog: classes -> tables, datatype properties -> columns.
Run after build_ontology.py and after both PostgreSQL services have been ingested.
"""
import base64
import json
import urllib.error
import urllib.parse
import urllib.request

OM = "http://localhost:8585/api/v1"
ONT = "airline_ops"
import os
# Fully qualified name of the schema that holds flights/delay_events: <openmetadata service>.<catalog>.<schema>
# Set AIRLINE_LAKE to switch from the PostgreSQL stand-in to Databricks, e.g.  airline_databricks.airline.ops_gold
LAKE = os.environ.get("AIRLINE_LAKE", "airline_lakehouse_standin.lakehouse.ops_gold")
OPS = "airline_ops_postgres.airline.ops"


def call(method, path, body=None, token=None):
    req = urllib.request.Request(OM + path, method=method,
                                 data=json.dumps(body).encode() if body is not None else None)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            raw = r.read()
            return r.status, (json.loads(raw) if raw else {})
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        try:
            return e.code, json.loads(raw)
        except ValueError:
            return e.code, {"message": raw[:300]}


pw = base64.b64encode(b"admin").decode()
T = call("POST", "/users/login", {"email": "admin@open-metadata.org", "password": pw})[1]["accessToken"]
q = urllib.parse.quote

# concept -> (table FQN, key column, role, rowFilter, {property: column})
PLAN = [
    ("Flight", f"{LAKE}.flights", "flight_id", None,
     {"arrivalDelayMinutes": "arrival_delay_min", "departureDelayMinutes": "departure_delay_min"}),
    ("OperatedFlight", f"{LAKE}.flights", "flight_id",
     {"column": ["status"], "operator": "equals", "value": "OPERATED"}, {}),
    ("CancelledFlight", f"{LAKE}.flights", "flight_id",
     {"column": ["status"], "operator": "equals", "value": "CANCELLED"}, {}),
    ("DelayEvent", f"{LAKE}.delay_events", "delay_id", None, {}),
    ("Airport", f"{OPS}.airports", "iata_code", None, {}),
    ("Aircraft", f"{OPS}.aircraft", "tail_number", None, {}),
    ("Carrier", f"{OPS}.carriers", "carrier_code", None, {}),
    ("DelayCause", f"{OPS}.delay_cause_codes", "cause_code", None,
     {"carrierControllable": "carrier_controllable"}),
    ("MaintenanceEvent", f"{OPS}.maintenance_events", "event_id", None,
     {"hoursOutOfService": "hours_out_of_service"}),
]

for concept, table_fqn, key, row_filter, props in PLAN:
    s, c = call("GET", f"/ontologyConcepts/name/{q(ONT + '.' + concept)}", None, T)
    s2, t = call("GET", f"/tables/name/{q(table_fqn)}", None, T)
    if s != 200 or s2 != 200:
        print(f" FAIL {concept}: concept={s} table={s2} ({table_fqn})")
        continue
    s, cur = call("GET", f"/ontologyConcepts/{c['id']}/bindings", None, T)
    rev = cur.get("revision", 0)
    cols = []
    for pname, col in props.items():
        _, p = call("GET", f"/ontologyProperties/name/{q(ONT + '.' + pname)}", None, T)
        cols.append({"propertyId": p["id"], "columnPath": [col]})
    # NOTE: the 2.1.1 server image accepts only assetType / assetId / columns. Newer builds (the cloned
    # repo) also accept role, subjectKey and rowFilter; add them back when you upgrade.
    asset = {"assetType": "table", "assetId": t["id"], "columns": cols}
    s, b = call("PUT", f"/ontologyConcepts/{c['id']}/bindings",
                {"expectedRevision": rev, "asset": asset}, T)
    print((" ok   " if s in (200, 201) else " FAIL ") + f"{concept:<26} -> {table_fqn.split('.', 1)[1]}"
          + ("" if s in (200, 201) else f"   {s} {json.dumps(b)[:240]}"))
