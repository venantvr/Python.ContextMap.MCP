"""Proves that read-only access is enforced at the source: tries to write without going through the MCP server."""
import os
from urllib.error import HTTPError
from urllib.request import Request, urlopen

PORTAL = os.environ.get("CONTEXTMAP_URL", "http://127.0.0.1:18082")
ATTEMPTS = [
    ("read a card", "GET", "/services/sales.json", True),
    ("replace a card", "PUT", "/services/sales.json", False),
    ("delete a card", "DELETE", "/services/sales.json", False),
    ("leave the published folder", "GET", "/services/../../../../etc/passwd", False),
]

failures = 0
for what, method, path, allowed in ATTEMPTS:
    try:
        code = urlopen(Request(PORTAL + path, method=method, data=None if method == "GET" else b"{}"), timeout=3).status
    except HTTPError as error:
        code = error.code
    as_expected = (code == 200) == allowed
    failures += not as_expected
    print(f"{'ok' if as_expected else 'PROBLEM'}  {what:27} {method:6} -> HTTP {code}")
raise SystemExit(1 if failures else 0)
