"""Creates the four policy/manual documents for the Google Drive folder (all content invented).
Run: python make_drive_docs.py   -> out/drive/*.docx"""
from pathlib import Path
from docx import Document
from docx.shared import Pt

OUT = Path(__file__).parent / "out" / "drive"
OUT.mkdir(parents=True, exist_ok=True)

DOCS = {
 "OTP-Policy - On-Time Performance Definition": [
  ("h1", "On-Time Performance (OTP) Policy"),
  ("p", "Document ID: POL-OPS-001 | Owner: Network Operations | Status: Approved (synthetic POC document)"),
  ("h2", "1. Purpose"),
  ("p", "This policy defines how the airline measures punctuality so that every report and dashboard uses one definition."),
  ("h2", "2. Definitions"),
  ("b", "On-time arrival: an operated flight whose actual arrival is less than 15 minutes after its scheduled arrival. Early arrivals are on time."),
  ("b", "Arrival delay: actual arrival minus scheduled arrival, in minutes. Negative values mean the flight arrived early."),
  ("b", "Cancelled flight: a flight that did not operate. Cancelled flights are excluded from OTP and reported separately as the cancellation rate."),
  ("h2", "3. Formula"),
  ("p", "OTP % = (operated flights with arrival delay under 15 minutes) / (all operated flights) x 100."),
  ("h2", "4. Reporting rules"),
  ("b", "OTP is reported by day, route, airport and carrier. The reporting airport for a flight is its destination."),
  ("b", "A flight is attributed to exactly one delay cause code, taken from the Delay Cause Code Guide (POL-OPS-002)."),
  ("b", "Network target: 85% OTP. A month below 80% is escalated to the Operations Director."),
 ],
 "Delay Cause Code Guide": [
  ("h1", "Delay Cause Code Guide"),
  ("p", "Document ID: POL-OPS-002 | Owner: Network Operations | Status: Approved (synthetic POC document)"),
  ("p", "Every flight that arrives 15 minutes or more late is given one cause code. Use the code that started the delay, not the last one to touch it."),
  ("t", [["Code", "Category", "Use when"],
         ["MX01", "Carrier", "Unscheduled maintenance held the aircraft (see the maintenance manual)."],
         ["CR01", "Carrier", "Crew legality, shortage or late crew connection."],
         ["GH01", "Carrier", "Baggage, cleaning, catering or fuelling overran."],
         ["LI01", "Late inbound", "The same aircraft arrived late from its previous flight."],
         ["WX01", "Weather", "Fog, storm or low visibility."],
         ["AT01", "Air traffic", "Air traffic control flow or slot restriction."],
         ["AP01", "Airport", "Runway or gate congestion."],
         ["SC01", "Security", "Security screening or a security event."]]),
  ("p", "Carrier-controllable causes are MX01, CR01 and GH01. All others are treated as external."),
 ],
 "Maintenance Manual MM-29-10 - Hydraulic System A": [
  ("h1", "Maintenance Manual Section MM-29-10"),
  ("p", "Hydraulic System A | ATA chapter 29-10 | Status: Approved (synthetic POC document)"),
  ("h2", "Fault: hydraulic system A pressure low"),
  ("b", "Confirm the fault on the cockpit hydraulic pressure indication and the maintenance computer."),
  ("b", "Inspect the engine-driven pump, reservoir level and the return filter."),
  ("b", "Do not dispatch if pressure stays below the minimum dispatch value after servicing."),
  ("h2", "Expected time out of service"),
  ("p", "Simple servicing: 1 to 2 hours. Pump replacement: 6 to 9 hours. A hold of this length normally produces a delay coded MX01."),
 ],
 "Ops SOP - Delay Escalation": [
  ("h1", "Operations SOP: Delay Escalation"),
  ("p", "Document ID: SOP-OPS-014 | Owner: Operations Control Centre | Status: Approved (synthetic POC document)"),
  ("h2", "When to escalate"),
  ("b", "Carrier-controllable delay (MX01, CR01, GH01): escalate to the duty manager after 45 minutes."),
  ("b", "External delay (weather, ATC, airport, security): escalate after 90 minutes."),
  ("b", "Any delay that will cause a missed crew duty limit: escalate immediately."),
  ("h2", "Who to notify"),
  ("p", "Duty manager first, then the station manager at the affected airport, then customer care if the delay passes 120 minutes."),
 ],
}

for name, blocks in DOCS.items():
    d = Document()
    d.styles["Normal"].font.name = "Arial"
    d.styles["Normal"].font.size = Pt(11)
    for kind, val in blocks:
        if kind == "h1": d.add_heading(val, level=1)
        elif kind == "h2": d.add_heading(val, level=2)
        elif kind == "p": d.add_paragraph(val)
        elif kind == "b": d.add_paragraph(val, style="List Bullet")
        elif kind == "t":
            t = d.add_table(rows=len(val), cols=len(val[0])); t.style = "Light Grid Accent 1"
            for i, row in enumerate(val):
                for j, c in enumerate(row): t.cell(i, j).text = c
    d.save(OUT / f"{name}.docx")
    print("wrote", name)
