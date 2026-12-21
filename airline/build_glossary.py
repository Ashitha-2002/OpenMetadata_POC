"""Business glossary + metric for the airline POC, linked to the ontology and to real columns.

glossary terms  --conceptMappings-->  ontology classes (IRIs)
glossary terms  --tags------------->  tables / columns in the catalog
metric          --assets----------->  the table the SQL runs on
"""
import base64
import json
import urllib.error
import urllib.parse
import urllib.request

OM = "http://localhost:8585/api/v1"
NS = "https://example.org/airline/ops#"
G = "airline_business_glossary"
import os
# Fully qualified name of the schema that holds flights/delay_events: <openmetadata service>.<catalog>.<schema>
# Set AIRLINE_LAKE to switch from the PostgreSQL stand-in to Databricks, e.g.  airline_databricks.airline.ops_gold
LAKE = os.environ.get("AIRLINE_LAKE", "airline_lakehouse_standin.lakehouse.ops_gold")
OPS = "airline_ops_postgres.airline.ops"

# Links to the policy documents in Google Drive. Put the real "Copy link" URLs in drive_links.json next to this
# script (it is not created for you), for example  {"OTP Policy - On-Time Performance Definition": "https://docs.google.com/..."}
# A document with no link configured gets NO reference, so a rerun never overwrites a link you set in the UI.
import json as _json
_links_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "drive_links.json")
LINKS = _json.load(open(_links_file, encoding="utf-8")) if os.path.exists(_links_file) else {}


def ref(name):
    return [(name, LINKS[name])] if LINKS.get(name) else []


def call(method, path, body=None, token=None, ctype="application/json"):
    req = urllib.request.Request(OM + path, method=method,
                                 data=json.dumps(body).encode() if body is not None else None)
    req.add_header("Content-Type", ctype)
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


def report(label, s, b):
    ok = s in (200, 201)
    if not ok and s in (400, 409) and "already exists" in json.dumps(b):
        print(" skip " + label + "  (already exists)"); return True
    print((" ok   " if ok else " FAIL ") + label + ("" if ok else f"  -> {s} {json.dumps(b)[:240]}"))
    return ok


s, b = call("POST", "/glossaries", {
    "name": G, "displayName": "Airline Business Glossary",
    "description": "Agreed business definitions for airline on-time performance. Each term points to the policy that governs it and, where it names a thing, to a class in the Airline Operations ontology."}, T)
if s != 409:
    report("glossary", s, b)

TERMS = [  # name, display, description, ontology class (or None), references, related
    ("OnTimeArrival", "On-Time Arrival",
     "An operated flight whose actual arrival is less than 15 minutes after its scheduled arrival. Early arrivals are on time. Cancelled flights are excluded. Governed by policy POL-OPS-001.",
     None, ref("OTP Policy - On-Time Performance Definition"), ["ArrivalDelay", "CancelledFlight"]),
    ("ArrivalDelay", "Arrival Delay",
     "Actual arrival minus scheduled arrival, in minutes. Negative means the flight arrived early. A flight is on time when this is under 15.",
     None, ref("OTP Policy - On-Time Performance Definition"), ["OnTimeArrival"]),
    ("CancelledFlight", "Cancelled Flight",
     "A flight that did not operate. It has no actual times and is excluded from on-time performance; it is reported separately as the cancellation rate.",
     "CancelledFlight", ref("OTP Policy - On-Time Performance Definition"), ["OnTimeArrival"]),
    ("DelayCause", "Delay Cause",
     "The single reason recorded for a flight that arrived 15 minutes or more late (for example weather or a technical fault). Codes are defined in POL-OPS-002.",
     "DelayCause", ref("Delay Cause Code Guide"), ["CarrierControllableDelay"]),
    ("CarrierControllableDelay", "Carrier-Controllable Delay",
     "A delay the airline could have prevented: causes MX01 (technical fault), CR01 (crew) and GH01 (ground handling). Escalate after 45 minutes per SOP-OPS-014.",
     "CarrierControllableDelay", ref("Ops SOP - Delay Escalation") + ref("Maintenance Manual MM-29-10 - Hydraulic System A"), ["DelayCause"]),
    ("Flight", "Flight",
     "One scheduled flight leg on one date, from an origin airport to a destination airport.",
     "Flight", [], []),
    ("Airport", "Airport",
     "A place aircraft take off from and land at, identified by its three-letter IATA code. On-time performance is attributed to the destination airport.",
     "Airport", [], []),
]
for name, disp, desc, cls, refs, related in TERMS:
    body = {"glossary": G, "name": name, "displayName": disp, "description": desc}
    if cls:
        body["iri"] = None
        body.pop("iri")
        body["conceptMappings"] = [{"conceptIri": NS + cls, "mappingType": "EXACT_MATCH",
                                    "source": "Airline Operations ontology"}]
    if refs:
        body["references"] = [{"name": n, "endpoint": u} for n, u in refs]
    s, b = call("POST", "/glossaryTerms", body, T)
    if s != 409:
        report("term " + name, s, b)
for name, disp, desc, cls, refs, related in TERMS:   # relations in a second pass, once every term exists
    if not related:
        continue
    body = {"glossary": G, "name": name, "displayName": disp, "description": desc,
            "relatedTerms": [f"{G}.{r}" for r in related]}
    if cls:
        body["conceptMappings"] = [{"conceptIri": NS + cls, "mappingType": "EXACT_MATCH",
                                    "source": "Airline Operations ontology"}]
    if refs:
        body["references"] = [{"name": n, "endpoint": u} for n, u in refs]
    s, b = call("PUT", "/glossaryTerms", body, T)
    report("related " + name, s, b)


def tag(term):
    return {"tagFQN": f"{G}.{term}", "source": "Glossary", "labelType": "Manual", "state": "Confirmed"}


def tag_table_and_columns(fqn, table_term, col_terms):
    s, t = call("GET", f"/tables/name/{q(fqn)}?fields=columns,tags", None, T)
    ops = []
    if table_term:
        ops.append({"op": "add", "path": "/tags/-", "value": tag(table_term)})
    names = [c["name"] for c in t["columns"]]
    for col, term in col_terms.items():
        ops.append({"op": "add", "path": f"/columns/{names.index(col)}/tags/-", "value": tag(term)})
    s, b = call("PATCH", f"/tables/{t['id']}", ops, T, "application/json-patch+json")
    report("tag " + fqn.split(".")[-1], s, b)


tag_table_and_columns(f"{LAKE}.flights", "Flight", {"arrival_delay_min": "ArrivalDelay", "status": "CancelledFlight"})
tag_table_and_columns(f"{LAKE}.delay_events", None, {"cause_code": "DelayCause"})
tag_table_and_columns(f"{OPS}.airports", "Airport", {})
tag_table_and_columns(f"{OPS}.delay_cause_codes", "DelayCause", {"carrier_controllable": "CarrierControllableDelay"})

# metric --------------------------------------------------------------------------------------
_, flights = call("GET", f"/tables/name/{q(LAKE + '.flights')}", None, T)
s, b = call("POST", "/metrics", {
    "name": "OnTimePerformance", "displayName": "On-Time Performance %",
    "description": "Share of operated flights that arrived less than 15 minutes late. Cancelled flights are excluded. Target 85%. Defined in POL-OPS-001. Reported by day, route, airport and carrier.",
    "metricType": "PERCENTAGE", "unitOfMeasurement": "PERCENTAGE", "granularity": "DAY",
    "metricExpression": {"language": "SQL", "code":
        "SELECT 100.0 * SUM(CASE WHEN arrival_delay_min < 15 THEN 1 ELSE 0 END) / COUNT(*) AS otp_pct "
        "FROM " + LAKE.split(".", 1)[1] + ".flights WHERE status = 'OPERATED'"},
    "assets": [{"id": flights["id"], "type": "table"}]}, T)

report("metric OnTimePerformance", s, b)
