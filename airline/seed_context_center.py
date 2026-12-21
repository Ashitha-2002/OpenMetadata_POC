"""Seeds the Context Center with the airline knowledge the agent demo needs (memories + articles).

  python seed_context_center.py            # create or update (idempotent: PUT by name, safe to rerun)
  python seed_context_center.py --delete   # remove what this script created

Content is written to MATCH the glossary and metric already in OpenMetadata
(under 15 minutes, operated flights only, target 85%, POL-OPS-001/002, MM-29-10).
It does not upload documents: see README for why (object storage must be configured first).
"""
import json
import sys
import urllib.error
import urllib.parse
import urllib.request

import mcp_probe as mcp

API = mcp.OM + "/api/v1"
FLIGHTS = "airline_databricks.airline.ops_gold.flights"
DAILY = "airline_databricks.airline.ops_gold.daily_otp"
DELAY = "airline_databricks.airline.ops_gold.delay_events"
MAINT = "airline_ops_postgres.airline.ops.maintenance_events"

MEMORIES = [
    dict(name="airline-otp-definition", title="On-time arrival definition", memoryType="UseCase",
         question="What counts as an on-time arrival, and which flights are included?",
         answer=("A flight is on time when it was operated and arrived less than 15 minutes after its scheduled arrival. "
                 "Early arrivals are on time. Cancelled and diverted flights are not counted. "
                 "Only rows with status = 'OPERATED' are used. The governing policy is POL-OPS-001."),
         primary=FLIGHTS, related=[DAILY]),
    dict(name="airline-otp-reporting-style", title="How to report on-time performance", memoryType="Preference",
         question="How should on-time performance be presented?",
         answer=("Show on-time performance as a percentage with one decimal place, always next to the number of flights it is based on, "
                 "and compare it with the 85% target."),
         primary=DAILY, related=[FLIGHTS]),
    dict(name="airline-hydraulic-faults", title="Where hydraulic faults are recorded", memoryType="Faq",
         question="Where are hydraulic system faults recorded, and which manual section applies?",
         answer=("Hydraulic system A pressure faults are maintenance events in ATA chapter 29-10. "
                 "The manual section is held in the manual_ref column (MM-29-10). Hours out of service are in hours_out_of_service."),
         primary=MAINT, related=[]),
]

ARTICLES = [
    dict(name="how-on-time-performance-is-measured", displayName="How on-time performance is measured",
         related=[FLIGHTS, DAILY],
         body="""## Purpose
This article explains how punctuality is measured for airline operations, so that every report and every AI answer uses the same rule.

## Definition
- **On-time arrival:** an operated flight that arrives less than 15 minutes after its scheduled arrival. Early arrivals are on time.
- **On-time performance (OTP):** the share of operated flights that were on time, as a percentage.
- **Excluded:** cancelled and diverted flights. In the data, only rows with `status = 'OPERATED'` are counted.
- **Target:** 85%.
- **Policy:** POL-OPS-001.

## Where the data is
- `flights` holds one row per flight with scheduled and actual times and the arrival delay in minutes.
- `daily_otp` holds the daily result by airport.
- `delay_events` holds the recorded delay cause for late flights.

## How to calculate it
Count operated flights with `arrival_delay_min < 15`, divide by all operated flights, and multiply by 100. Always show the flight count with the percentage.
"""),
    dict(name="how-delay-causes-are-classified", displayName="How delay causes are classified",
         related=[DELAY],
         body="""## Purpose
Every flight that arrives 15 minutes or more late has one recorded delay cause. This article explains how the causes are grouped.

## Grouping
- **Carrier-controllable delays** are caused by the airline, for example a technical fault or crew availability. They are escalated under the delay escalation procedure.
- **Non-controllable delays** are outside the airline's control, for example weather or air traffic control.

## Where the data is
Delay causes are in `delay_events`. The codes are defined in policy POL-OPS-002.

## Technical faults
Hydraulic system A pressure faults fall under ATA chapter 29-10 and manual section MM-29-10. Their maintenance history is in the `maintenance_events` table.
"""),
]


def call(method, path, body=None, ok_404=False):
    req = urllib.request.Request(API + path, method=method, headers={"Authorization": "Bearer " + TOK, "Content-Type": "application/json"},
                                 data=None if body is None else json.dumps(body).encode())
    try:
        raw = urllib.request.urlopen(req, timeout=60).read().decode()
        return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        if e.code == 404 and ok_404:
            return None
        sys.exit(f"{method} {path} -> {e.code}: {e.read().decode()[:400]}")


def ref(fqn):
    t = call("GET", "/tables/name/" + urllib.parse.quote(fqn, safe=""), ok_404=True)
    return {"id": t["id"], "type": "table"} if t else None


def main():
    global TOK
    TOK = mcp.token()
    if "--delete" in sys.argv:
        for m in MEMORIES:
            if call("GET", "/contextCenter/memories/name/" + m["name"], ok_404=True):
                call("DELETE", "/contextCenter/memories/name/" + m["name"] + "?hardDelete=true"); print("deleted memory", m["name"])
        for a in ARTICLES:
            if call("GET", "/contextCenter/pages/name/" + a["name"], ok_404=True):
                call("DELETE", "/contextCenter/pages/name/" + a["name"] + "?hardDelete=true"); print("deleted article", a["name"])
        return
    for m in MEMORIES:
        body = dict(name=m["name"], displayName=m["title"], title=m["title"], question=m["question"], answer=m["answer"],
                    memoryType=m["memoryType"], memoryScope="EntityScoped", entityStatus="Approved", sourceType="Manual",
                    shareConfig={"visibility": "Public"})
        p = ref(m["primary"])
        if p: body["primaryEntity"] = p
        rel = [r for r in map(ref, m["related"]) if r]
        if rel: body["relatedEntities"] = rel
        r = call("PUT", "/contextCenter/memories", body)
        print("ok memory ", m["name"], "| status", r.get("entityStatus"), "| visibility", (r.get("shareConfig") or {}).get("visibility"))
    for a in ARTICLES:
        body = dict(name=a["name"], displayName=a["displayName"], description=a["body"], pageType="Article", page={},
                    entityStatus="Approved", relatedEntities=[r for r in map(ref, a["related"]) if r])
        r = call("PUT", "/contextCenter/pages", body)
        print("ok article", a["name"], "| status", r.get("entityStatus"), "| linked assets", len(r.get("relatedEntities") or []))


if __name__ == "__main__":
    main()
