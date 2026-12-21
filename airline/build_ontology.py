"""Builds the airline ontology in OpenMetadata (native ontology) through the REST API.

Steps: create ontology -> concepts (OWL classes) -> subclass axioms -> properties
       -> capture a release -> activate it (this is what puts it in the RDF store).
Run:  python build_ontology.py            (idempotent-ish: skips things that already exist)
"""
import base64
import json
import sys
import urllib.error
import urllib.request

OM = "http://localhost:8585/api/v1"
NS = "https://example.org/airline/ops#"
ONT = "airline_ops"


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


def login():
    pw = base64.b64encode(b"admin").decode()
    _, d = call("POST", "/users/login", {"email": "admin@open-metadata.org", "password": pw})
    return d["accessToken"]


T = login()
iri = lambda name: NS + name

CLASSES = [  # name, description, parent
    ("Flight", "One scheduled flight leg on one date, from one airport to another.", None),
    ("OperatedFlight", "A flight that actually flew. Only these count towards on-time performance.", "Flight"),
    ("CancelledFlight", "A flight that did not operate. It has no actual times and no delay.", "Flight"),
    ("Airport", "A place aircraft take off from and land at, identified by its IATA code.", None),
    ("Aircraft", "One physical aircraft, identified by its registration (tail number).", None),
    ("Carrier", "An airline that operates flights.", None),
    ("DelayEvent", "A record that a flight arrived 15 minutes or more late, with one cause.", None),
    ("CarrierControllableDelay", "A delay the airline itself could have prevented (maintenance, crew, ground handling).", "DelayEvent"),
    ("DelayCause", "A reason for a delay, such as weather or a technical fault.", None),
    ("MaintenanceEvent", "Unscheduled work on an aircraft that takes it out of service.", None),
]

OBJECT_PROPS = [  # name, domain, range, description
    ("departsFrom", "Flight", "Airport", "The airport the flight takes off from."),
    ("arrivesAt", "Flight", "Airport", "The airport the flight lands at. On-time performance is reported against this airport."),
    ("operatedBy", "Flight", "Carrier", "The airline that operates the flight."),
    ("flownBy", "Flight", "Aircraft", "The aircraft that flew the flight."),
    ("hasDelay", "Flight", "DelayEvent", "Links a flight to its delay record, when it was 15 or more minutes late."),
    ("hasCause", "DelayEvent", "DelayCause", "The single recorded cause of the delay."),
    ("undergoes", "Aircraft", "MaintenanceEvent", "Maintenance work performed on the aircraft."),
    ("ownedBy", "Aircraft", "Carrier", "The airline that owns the aircraft."),
]
XSD = "http://www.w3.org/2001/XMLSchema#"
DATA_PROPS = [  # name, domain, range iri, description
    ("arrivalDelayMinutes", "Flight", XSD + "integer", "Actual minus scheduled arrival in minutes. Negative means early. A flight is on time when this is under 15."),
    ("departureDelayMinutes", "Flight", XSD + "integer", "Actual minus scheduled departure in minutes."),
    ("carrierControllable", "DelayCause", XSD + "boolean", "True when the airline could have prevented this kind of delay."),
    ("hoursOutOfService", "MaintenanceEvent", XSD + "integer", "How long the aircraft was unavailable because of this event."),
]


def step(label, status, body):
    ok = status in (200, 201)
    print(("  ok  " if ok else " FAIL ") + label + ("" if ok else f"  -> {status} {json.dumps(body)[:260]}"))
    return ok


# 1. ontology ---------------------------------------------------------------------------------
s, b = call("POST", "/ontologies", {
    "name": ONT, "displayName": "Airline Operations",
    "description": "Business vocabulary for airline on-time performance: flights, airports, aircraft, delays and their causes.",
    "iri": "https://example.org/airline/ops", "namespace": NS}, T)
if s == 409 or (s >= 400 and "already exists" in json.dumps(b).lower()):
    print("  ..  ontology already exists")
else:
    if not step("create ontology", s, b):
        sys.exit(1)

# 2. concepts ---------------------------------------------------------------------------------
for name, desc, _ in CLASSES:
    s, b = call("POST", "/ontologyConcepts", {
        "name": name, "displayName": name, "description": desc, "ontology": ONT,
        "conceptType": "OWL_CLASS", "iri": iri(name)}, T)
    if s == 409:
        print("  ..  concept exists:", name)
    else:
        step("concept " + name, s, b)

# 3. subclass axioms --------------------------------------------------------------------------
for name, _, parent in CLASSES:
    if not parent:
        continue
    s, b = call("POST", "/ontologyAxioms", {
        "name": f"{name}_subClassOf_{parent}", "displayName": f"{name} is a kind of {parent}",
        "description": f"Every {name} is also a {parent}.", "ontology": ONT,
        "axiomType": "SUBCLASS_OF", "subjectIri": iri(name),
        "expressions": [{"kind": "NAMED_CLASS", "classIri": iri(parent)}],
        "provenance": "Manual"}, T)
    if s != 409:
        step(f"axiom {name} subClassOf {parent}", s, b)

# 4. properties -------------------------------------------------------------------------------
for name, dom, rng, desc in OBJECT_PROPS:
    s, b = call("POST", "/ontologyProperties", {
        "name": name, "displayName": name, "description": desc, "ontology": ONT, "kind": "OBJECT",
        "iri": iri(name), "domain": [iri(dom)], "range": [iri(rng)]}, T)
    if s != 409:
        step("object property " + name, s, b)
for name, dom, rng, desc in DATA_PROPS:
    s, b = call("POST", "/ontologyProperties", {
        "name": name, "displayName": name, "description": desc, "ontology": ONT, "kind": "DATA",
        "iri": iri(name), "domain": [iri(dom)], "range": [rng]}, T)
    if s != 409:
        step("data property " + name, s, b)

# 5. state, release, activation ---------------------------------------------------------------
s, ont = call("GET", f"/ontologies/name/{ONT}", None, T)
oid = ont.get("id")
s, st = call("GET", f"/ontologies/{oid}/state", None, T)
print("  state:", json.dumps(st)[:300])
s, val = call("GET", f"/ontologies/{oid}/working/validation", None, T)
print("  validation:", json.dumps(val)[:400])

# 6. capture a release and activate it (only when the working draft changed since the last release) ----
s, st = call("GET", f"/ontologies/{oid}/state", None, T)
s, diff = call("GET", f"/ontologies/{oid}/working/diff", None, T)
changed = bool(diff) and json.dumps(diff).count('"') > 40 and st.get("workingRevision", 0) > 0
if st.get("activeReleaseId") and not changed:
    print("  ..  already released and activated; nothing new to release")
else:
    s, rel = call("POST", f"/ontologies/{oid}/releases", {
        "expectedWorkingRevision": st["workingRevision"],
        "expectedLatestReleaseRevision": st["lastReleaseRevision"],
        "versionBump": "minor",
        "releaseNotes": "Airline operations: flights, airports, aircraft, delays and their causes."}, T)
    if step("capture release", s, rel):
        s, b = call("PUT", f"/ontologies/{oid}/activation",
                    {"releaseId": rel["id"], "expectedActivationRevision": st["activationRevision"]}, T)
        step("activate release", s, b)
