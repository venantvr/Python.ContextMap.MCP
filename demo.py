"""Plays the agent: starts the server the way the IDE does (.mcp.json) and shows what it answers.

    .venv/bin/python demo.py

Each scene says what the answer must contain, so the demo is also a test (exit code 1 if a scene fails).
"""
import asyncio
import json
import os
from pathlib import Path

from mcp import Client, StdioServerParameters, stdio_client

os.chdir(Path(__file__).resolve().parent)

# (the agent's question, tool, arguments, text expected in the answer, what to remember)
# An argument that starts with "@" is read from a file.
SCENES = [('What does the system look like?',
  'read_map',
  {},
  'flowchart LR',
  'The map is built from the card of each service. Nobody draws it by hand.'),
 ('May Sales call Payment?',
  'can_call',
  {'source': 'sales', 'target': 'payment'},
  'Anti-Corruption',
  'Yes, but through the adapter. The agent gets the way to do it, not just the permission.'),
 ('And may Payment call Sales?',
  'can_call',
  {'source': 'payment', 'target': 'sales'},
  'cycle',
  'No: the dependency already exists in the other direction.'),
 ('If Sales changes its model, who is affected?',
  'blast_radius',
  {'context': 'sales'},
  'analytics',
  'The effect spreads from neighbour to neighbour.'),
 ('Do the teams share the same view?',
  'find_inconsistencies',
  {},
  'shipping does not know',
  "Analytics reads Shipping's database and Shipping does not know it. check_ci.py blocks on this.")]


async def main() -> int:
    name, config = next(iter(json.loads(Path(".mcp.json").read_text(encoding="utf-8"))["mcpServers"].items()))
    failures = 0
    with open(os.devnull, "w") as silence:  # hides the technical log of the server
        async with Client(stdio_client(StdioServerParameters(**config), errlog=silence)) as agent:
            print(f"Server {name}\nInstructions given to the agent: {agent.instructions}\n\nTools:")
            for tool in (await agent.list_tools()).tools:
                print(f"  {tool.name:22} {tool.description}")
            for question, tool, arguments, expected, lesson in SCENES:
                sent = {k: Path(v[1:]).read_text(encoding="utf-8") if isinstance(v, str) and v.startswith("@") else v
                        for k, v in arguments.items()}
                answer = await agent.call_tool(tool, sent)
                texts = [block.text for block in answer.content]
                try:
                    text = "\n".join(json.dumps(json.loads(t), indent=2, ensure_ascii=False) for t in texts)
                except ValueError:
                    text = "\n".join(texts)
                passed = not answer.is_error and expected in text
                failures += not passed
                print(f"\n{'─' * 90}\n{question}\n  call     : {tool}({arguments or ''})")
                print("\n".join("  " + line for line in text.splitlines()))
                print(f"  remember : {lesson}" + ("" if passed else f"\n  FAILED   : {expected!r} is missing from the answer"))
    print(f"\n{len(SCENES) - failures}/{len(SCENES)} scenes as expected")
    return 1 if failures else 0


raise SystemExit(asyncio.run(main()))
