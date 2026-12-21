"""Minimal MCP (JSON-RPC over HTTP) client used for probing and by the agent POC."""
import base64, json, urllib.request

OM = "http://localhost:8585"
_id = 0

def token():
    pw = base64.b64encode(b"admin").decode()
    req = urllib.request.Request(OM + "/api/v1/users/login", method="POST",
        data=json.dumps({"email": "admin@open-metadata.org", "password": pw}).encode(),
        headers={"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req))["accessToken"]

def rpc(tok, method, params=None):
    global _id; _id += 1
    body = {"jsonrpc": "2.0", "id": _id, "method": method}
    if params is not None: body["params"] = params
    req = urllib.request.Request(OM + "/mcp", method="POST", data=json.dumps(body).encode(),
        headers={"Authorization": "Bearer " + tok, "Content-Type": "application/json",
                 "Accept": "application/json, text/event-stream"})
    raw = urllib.request.urlopen(req, timeout=120).read().decode()
    if raw.lstrip().startswith("event:") or "\ndata:" in raw or raw.startswith("data:"):
        raw = [l[5:].strip() for l in raw.splitlines() if l.startswith("data:")][-1]
    return json.loads(raw)

def call_tool(tok, name, args):
    r = rpc(tok, "tools/call", {"name": name, "arguments": args})
    if "error" in r: return {"error": r["error"]}
    res = r.get("result", {})
    txt = "".join(c.get("text", "") for c in res.get("content", []))
    try: return json.loads(txt)
    except ValueError: return txt

if __name__ == "__main__":
    t = token()
    tools = rpc(t, "tools/list")["result"]["tools"]
    for x in tools:
        if x["name"] in ("find_context", "get_concept_context", "ontology_describe", "sparql_query", "semantic_search", "get_entity_details"):
            print(x["name"], json.dumps(x.get("inputSchema", {}).get("properties", {}))[:420], "| required:", x.get("inputSchema", {}).get("required"))
