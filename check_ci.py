"""The gate: exits with code 1 if two cards contradict each other.

    .venv/bin/python check_ci.py
"""
import sys

from mcp_contextmap_ro import find_inconsistencies

inconsistencies = find_inconsistencies()
for i in inconsistencies:
    print(f"REJECTED  {i['problem']}" + (f"  ({i['through']})" if i["through"] else ""))
print(f"{len(inconsistencies)} inconsistency(ies)")
sys.exit(1 if inconsistencies else 0)
