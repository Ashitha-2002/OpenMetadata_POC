"""Verifies everything EXCEPT the LLM: MCP connection, the read-only tool list, Context Center content, SQL, agent object.
  .venv\Scripts\python check_setup.py
"""
import asyncio
import json
import os

from airline_agent import agent as A


def line(ok, msg):
    print(("PASS  " if ok else "FAIL  ") + msg)
    return ok


async def main():
    tools = await A.om_tools.get_tools()
    names = sorted(t.name for t in tools)
    line(set(names) <= A.TOOLS and "create_entity" not in names and "patch_entity" not in names,
         f"MCP connected, {len(names)} read-only tools exposed: {', '.join(names)}")
    tok = A.mcp_probe.token()
    d = A.mcp_probe.call_tool(tok, "get_entity_details", {"entityType": "table", "fqn": "airline_databricks.airline.ops_gold.flights", "include": ["context"]})
    line("How on-time performance is measured" in json.dumps(d, default=str), "flights context contains the Context Center article")
    m = A.mcp_probe.call_tool(tok, "search_metadata", {"query": "on-time", "entityType": "contextMemory"})
    line(m.get("totalFound", 0) >= 1, f"memories found by search_metadata: {m.get('totalFound')}")
    r = A.run_sql("SELECT tail_number, COUNT(*) AS faults FROM ops.maintenance_events WHERE ata_chapter = '29-10' GROUP BY tail_number ORDER BY faults DESC LIMIT 3")
    line("rows" in r and r["rows"], "run_sql on PostgreSQL: " + (str(r["rows"][:3]) if "rows" in r else str(r)))
    bad = A.run_sql("SHOW TABLES")
    line("error" in bad, "run_sql refuses anything that is not a single SELECT: " + str(bad.get("error")))
    for t in ("airline.ops_gold.flights", "retail.gold.fact_visit"):
        r = A.run_sql("SELECT COUNT(*) AS n FROM " + t)
        line("rows" in r, f"run_sql on Databricks {t}: " + str(r.get("rows") or r.get("error"))[:110])
    print("INFO  model:", A.root_agent.model.model, "| LLM call not tested here")
    await A.om_tools.close()


asyncio.run(main())
