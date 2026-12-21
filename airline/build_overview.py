"""Builds OpenMetadata_POC_Overview.docx (short 2-page overview). Run: python build_overview.py"""
import re
from pathlib import Path
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor, Emu, Inches

OUT = Path(__file__).parent / "OpenMetadata_POC_Overview.docx"
doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Emu(7560310), Emu(10692130)  # A4
for side in ("left_margin", "right_margin"):
    setattr(sec, side, Inches(1))
sec.top_margin = sec.bottom_margin = Inches(0.9)
W = 9026
NAVY, BLUE, GREY = RGBColor(0x1F, 0x2A, 0x44), RGBColor(0x1D, 0x4E, 0xD8), RGBColor(0x55, 0x5B, 0x66)

st = doc.styles
st["Normal"].font.name = "Calibri"; st["Normal"].font.size = Pt(10.5)
st["Normal"].element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
st["Normal"].paragraph_format.space_after = Pt(5)
for name, size, color, before, after in (("Heading 1", 17, NAVY, 14, 5), ("Heading 2", 12.5, BLUE, 10, 4)):
    h = st[name]; h.font.name, h.font.size, h.font.bold, h.font.color.rgb = "Calibri", Pt(size), True, color
    h.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
    h.paragraph_format.space_before, h.paragraph_format.space_after = Pt(before), Pt(after)
    h.paragraph_format.keep_with_next = True
st["List Bullet"].paragraph_format.space_after = Pt(2)

TC = ["tcW", "gridSpan", "vMerge", "tcBorders", "shd", "noWrap", "tcMar", "vAlign"]
TP = ["tblStyle", "tblW", "jc", "tblBorders", "shd", "tblLayout", "tblCellMar", "tblLook"]


def put(parent, child, order):
    n = child.tag.split("}")[1]
    for e in list(parent):
        if e.tag == child.tag: parent.remove(e)
    i = order.index(n)
    for e in parent:
        en = e.tag.split("}")[1]
        if en in order and order.index(en) > i:
            e.addprevious(child); return
    parent.append(child)


def shade(cell, fill):
    s = OxmlElement("w:shd"); s.set(qn("w:val"), "clear"); s.set(qn("w:color"), "auto"); s.set(qn("w:fill"), fill)
    put(cell._tc.get_or_add_tcPr(), s, TC)


def borders(cell, color="BFC5D2", sz=4):
    b = OxmlElement("w:tcBorders")
    for edge in ("top", "left", "bottom", "right"):
        e = OxmlElement(f"w:{edge}"); e.set(qn("w:val"), "single"); e.set(qn("w:sz"), str(sz)); e.set(qn("w:color"), color); b.append(e)
    put(cell._tc.get_or_add_tcPr(), b, TC)


def fixed(tbl, widths):
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER; tbl.autofit = False
    lay = OxmlElement("w:tblLayout"); lay.set(qn("w:type"), "fixed"); put(tbl._tbl.tblPr, lay, TP)
    for row in tbl.rows:
        for i, c in enumerate(row.cells): c.width = Emu(widths[i] * 635)


def rich(par, text, size=None):
    for tok in re.split(r"(\*\*[^*]+\*\*|`[^`]+`)", text):
        if tok.startswith("**"): r = par.add_run(tok[2:-2]); r.bold = True
        elif tok.startswith("`"):
            r = par.add_run(tok[1:-1]); r.font.name = "Consolas"; r.font.size = Pt(9); r.font.color.rgb = RGBColor(0x9A, 0x1B, 0x4B)
            continue
        elif tok: r = par.add_run(tok)
        else: continue
        if size: r.font.size = Pt(size)


def P(t): rich(doc.add_paragraph(), t)
def B(items):
    for t in items: rich(doc.add_paragraph(style="List Bullet"), t)


def N(items):
    for i, t in enumerate(items, 1):
        p = doc.add_paragraph(); p.paragraph_format.left_indent = Inches(0.3); p.paragraph_format.first_line_indent = Inches(-0.3)
        p.paragraph_format.space_after = Pt(2)
        r = p.add_run(f"{i}.  "); r.bold = True; r.font.color.rgb = BLUE
        rich(p, t)


def TABLE(headers, rows, widths, size=9, keep=True):
    t = doc.add_table(rows=1 + len(rows), cols=len(headers)); fixed(t, widths)
    for i, h in enumerate(headers):
        c = t.rows[0].cells[i]; shade(c, "1F2A44"); borders(c, "1F2A44")
        p = c.paragraphs[0]; p.paragraph_format.space_after = Pt(1)
        r = p.add_run(h); r.bold = True; r.font.size = Pt(size); r.font.color.rgb = RGBColor(255, 255, 255)
    for ri, row in enumerate(rows, 1):
        for i, v in enumerate(row):
            c = t.rows[ri].cells[i]; borders(c)
            if ri % 2 == 0: shade(c, "F4F6FA")
            p = c.paragraphs[0]; p.paragraph_format.space_after = Pt(1); rich(p, v, size)
    for row in t.rows:
        cs = OxmlElement("w:cantSplit"); cs.set(qn("w:val"), "true"); row._tr.get_or_add_trPr().insert(0, cs)
        for c in row.cells:
            for q in c.paragraphs: q.paragraph_format.keep_with_next = keep or row is t.rows[0]
    doc.add_paragraph().paragraph_format.space_after = Pt(0)


def CALL(label, text, fill, col):
    t = doc.add_table(rows=1, cols=1); fixed(t, [W]); c = t.rows[0].cells[0]; shade(c, fill); borders(c, col, 6)
    p = c.paragraphs[0]; p.paragraph_format.space_after = Pt(1)
    r = p.add_run(label); r.bold = True; r.font.size = Pt(8); r.font.color.rgb = RGBColor.from_string(col)
    q = c.add_paragraph(); q.paragraph_format.space_after = Pt(1); rich(q, text)
    doc.add_paragraph().paragraph_format.space_after = Pt(0)


def field(par, instr, txt="1"):
    r = par.add_run()
    for kind in ("begin", "instr", "separate", "text", "end"):
        if kind == "instr":
            e = OxmlElement("w:instrText"); e.set(qn("xml:space"), "preserve"); e.text = f" {instr} "
        elif kind == "text":
            e = OxmlElement("w:t"); e.text = txt
        else:
            e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), kind)
        r._r.append(e)


fp = sec.footer.paragraphs[0]; fp.alignment = 1
r = fp.add_run("OpenMetadata overview   |   page "); r.font.size = Pt(8.5); r.font.color.rgb = GREY
field(fp, "PAGE")

p = doc.add_paragraph(); r = p.add_run("OpenMetadata overview"); r.bold = True; r.font.size = Pt(24); r.font.color.rgb = NAVY
p.paragraph_format.space_after = Pt(0)
p = doc.add_paragraph(); r = p.add_run("What it is, why it is used, how it will be used, and its strengths and weaknesses"); r.font.size = Pt(12); r.font.color.rgb = BLUE

doc.add_heading("1. What OpenMetadata is", 1)
P("OpenMetadata is an open-source (Apache 2.0) data catalogue. It connects to an organisation's databases, dashboards and pipelines, collects information about them (tables, columns, owners, usage) and keeps it in one searchable place. People then add business meaning on top: definitions, metrics, tags and ownership. It can be installed on the organisation's own servers.")

doc.add_heading("2. Why it is used", 1)
B([
    "**One place to find data.** Search across all connected systems instead of asking around.",
    "**One agreed definition.** A business term such as \"on-time arrival\", or a metric, is written once and reused by everyone.",
    "**Clear ownership.** Data sets, business areas and data products can each have a named owner.",
    "**Safer use of AI.** An AI agent reads approved definitions and company knowledge before it answers, instead of guessing what a term means.",
])

doc.add_heading("3. How it will be used", 1)
N([
    "**Connect** the data platforms, for example Databricks and PostgreSQL. OpenMetadata reads their tables and the column descriptions already written there.",
    "**Add meaning.** Create glossary terms and metrics, tag columns, set owners, group data into domains and data products, and add articles and notes as company knowledge.",
    "**Ask.** An AI agent asks OpenMetadata, through a standard interface (MCP), for the definition, the exact tables and columns, and any related knowledge.",
    "**Answer.** The agent writes SQL from that context and runs it on the data platform. OpenMetadata itself never runs SQL. The answer names the definition it used.",
])
CALL("EXAMPLE", "Question: which airports had the worst on-time performance in November? The agent looks up the on-time metric (operated flights that arrived less than 15 minutes late), finds the flights table, and runs the query on Databricks. In the test, the five lowest airports scored between 66.7% and 75.0%, against a target of 85%.", "EEF3FF", "1D4ED8")

doc.add_heading("4. Features", 1)
TABLE(["Feature", "What it does"], [
    ["**Data catalogue and search**", "One searchable list of tables, dashboards and pipelines with descriptions, owners and tags."],
    ["**Connectors**", "About 100 sources, including Databricks, PostgreSQL, SQL Server, Azure SQL and Power BI."],
    ["**Glossary and metrics**", "Business terms with related terms, and metrics with their official SQL."],
    ["**Tags and classification**", "Manual and automatic tagging, for example to mark sensitive data."],
    ["**Domains and data products**", "Group data by business area and publish owned, named data products."],
    ["**Ontology**", "A formal model of classes, relationships and attributes, stored in a graph and queryable with SPARQL."],
    ["**Context Center**", "Articles, memories, links and files that give an AI agent company knowledge."],
    ["**AI access (MCP)**", "A standard interface that lets an AI agent use OpenMetadata as tools. The agent can be limited to read-only tools."],
    ["**Open API**", "Everything in the interface is also available through a REST API."],
], [2800, 6226], keep=False)

doc.add_heading("5. Advantages", 1)
B([
    "**Open source and self-hosted.** Apache 2.0 licence, runs in Docker, no licence fee.",
    "**Wide connector coverage.** About 100 working connectors in the open-source build.",
    "**Reuses what already exists.** Comments written at the source are imported as descriptions, with no retyping.",
    "**One governed definition** shared by people and AI agents.",
    "**Built for AI agents.** MCP access and company knowledge are part of the product.",
    "**Open standards.** REST API, SPARQL and an OWL-based ontology.",
])

doc.add_heading("6. Disadvantages", 1)
TABLE(["Limitation", "Detail"], [
    ["**No Microsoft Fabric connector**", "Fabric is defined in the product but has no working code in the open-source edition, and the interface hides it. The same applies to Synapse, Data Factory, ADLS, SSAS, SSIS and SharePoint. Fabric data cannot be catalogued with a dedicated connector."],
    ["**Connector count is overstated**", "155 connection types are listed, but only about 100 have working code."],
    ["**Meaning is written by people**", "Glossary, metrics, tags, ontology and bindings are all entered by hand. The effort grows with the number of tables."],
    ["**No export to a BI semantic model**", "Definitions stay in OpenMetadata and cannot be pushed into a model such as a Power BI semantic model."],
    ["**Data is reached only through interfaces**", "Access is through MCP, REST or SPARQL. OpenMetadata does not run SQL, so an agent needs its own access to the data platform."],
    ["**Ontology tooling is limited**", "The Ontology Explorer page shows glossary terms and their links only. Typed classes, properties and bindings are created and read through the API."],
    ["**Automatic tagging needs review**", "It is pattern-based and wrongly marked some airport and timestamp columns as personal data."],
    ["**AI features need extra setup**", "Semantic search and memory extraction from documents are off by default and need a separate server-side AI configuration."],
    ["**Operational weight**", "It runs as several services (database, search engine, ingestion, graph store) and used about 5 GB of memory in the test setup."],
], [2900, 6126], keep=False)

doc.core_properties.title = "OpenMetadata overview"
doc.core_properties.author = ""
for z in doc.settings.element.findall(qn("w:zoom")): z.set(qn("w:percent"), "100")
doc.save(OUT)
print("saved", OUT)
