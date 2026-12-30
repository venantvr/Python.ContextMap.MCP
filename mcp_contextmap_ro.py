import json
import os
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import urlopen

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

PORTAL = os.environ.get("CONTEXTMAP_URL", "http://127.0.0.1:18082")

mcp = MCPServer("store-contextmap-ro", instructions=(
    "Before writing a call from one service to another, call can_call. "
    "These answers are advice: only CI (check_ci.py) allows a merge."))

# What each relation demands from the code of the context that depends on the other one.
ADVICE = {
    "ACL": "go through the adapter (Anti-Corruption Layer): do not let the words of the other model in",
    "OHS/PL": "use the public API and its published language, nothing else",
    "Customer/Supplier": "use the agreed contract; any change is negotiated with the upstream team",
    "Conformist": "take the upstream model as it is, and expect to follow its changes",
    "Shared Kernel": "shared code: every change needs the agreement of both teams",
}


def get(path: str):
    try:
        with urlopen(PORTAL + path, timeout=3) as response:
            return json.load(response)
    except HTTPError as error:
        raise ToolError(f"The portal refused {path} (HTTP {error.code}).") from None
    except (URLError, TimeoutError):
        raise ToolError("Portal unreachable. Run: docker compose up -d --wait") from None


def cards() -> dict[str, dict]:
    """Builds the map from the cards published by each service: nobody maintains a central map."""
    read = (get("/services/" + quote(f["name"])) for f in get("/services/") if f["name"].endswith(".json"))
    return {card["context"]: card for card in read}


def known(context_map: dict, context: str) -> dict:
    if context not in context_map:
        raise ToolError(f"No card for context: {context}. Known: {', '.join(context_map)}.")
    return context_map[context]


@mcp.tool()
def read_map() -> dict:
    """The full context map: contexts, relations (upstream -> downstream) and a Mermaid diagram ready to paste."""
    context_map = cards()
    relations = [{"upstream": s["context"], "downstream": name, "relation": s["relation"], "through": s["through"]}
                 for name, card in context_map.items() for s in card["suppliers"]]
    lines = [f'  {r["upstream"]} -->|"{r["relation"]}"| {r["downstream"]}' for r in relations]
    return {"contexts": [{k: c[k] for k in ("context", "summary", "team")} for c in context_map.values()],
            "relations": relations, "mermaid": "\n".join(["flowchart LR", *lines])}


@mcp.tool()
def can_call(source: str, target: str) -> dict:
    """May the source depend on the target, and in which way?"""
    context_map = cards()
    for relation in known(context_map, source)["suppliers"]:
        if relation["context"] == target:
            return {"allowed": True, **relation, "advice": ADVICE.get(relation["relation"], "relation not described")}
    reverse = any(s["context"] == source for s in context_map.get(target, {}).get("suppliers", []))
    return {"allowed": False, "context": target, "advice": (
        f"{target} already depends on {source}: a direct call would create a cycle. Publish an event instead."
        if reverse else "Relation missing from the map: decide with the other team before writing any code.")}


@mcp.tool()
def blast_radius(context: str) -> dict:
    """Who may be affected, directly or in cascade, if this context changes its model?"""
    context_map = cards()
    known(context_map, context)
    distance, queue = {context: 0}, [context]
    for current in queue:  # the queue grows while it is read: neighbours first, then their neighbours
        for name, card in context_map.items():
            if name not in distance and any(s["context"] == current for s in card["suppliers"]):
                distance[name] = distance[current] + 1
                queue.append(name)
    return {"context": context, "affected": [
        {"context": name, "distance": distance[name], "team": context_map[name]["team"]} for name in queue[1:]]}


@mcp.tool()
def find_inconsistencies() -> list[dict]:
    """Relations declared on one side only: the sign of a dependency the upstream team does not know about."""
    context_map, found = cards(), []
    for name, card in context_map.items():
        for s in card["suppliers"]:
            upstream = context_map.get(s["context"])  # missing = external system, such as the bank
            if upstream and name not in upstream["customers"]:
                found.append({"problem": f"{s['context']} does not know that {name} depends on it", "through": s["through"]})
        for customer in card["customers"]:
            if name not in [s["context"] for s in context_map.get(customer, {}).get("suppliers", [])]:
                found.append({"problem": f"{name} believes it serves {customer}, which does not declare it", "through": ""})
    return found


if __name__ == "__main__":
    mcp.run()
