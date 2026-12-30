# Living context map

An MCP server that tells the agent **whether one bounded context may call another, and in which way**.

The agent needs a payment status in Sales. The shortest path is to call Payment directly, using its words. The context map says otherwise: go through an adapter, the Anti-Corruption Layer. But this map is usually a drawing in a slide deck, out of date and unreadable for an agent.

## Start

```bash
./setup.sh                  # starts a portal where each service publishes its own card and installs the server
.venv/bin/python demo.py    # plays the agent, scene by scene
```

You need Docker and Python 3.10 or later. Port used: `127.0.0.1:18082`. To stop and erase everything: `docker compose down -v`.

Then open this folder with Claude Code (`.mcp.json`) or VS Code (`.vscode/mcp.json`) and ask:

- *Draw the context map.*
- *May Payment call Sales?*
- *If Sales changes its model, which teams are affected?*

Excerpt of `demo.py`:

```text
May Sales call Payment?
  call     : can_call({'source': 'sales', 'target': 'payment'})
  {
    "allowed": true,
    "context": "payment",
    "relation": "ACL",
    "through": "API POST /settlements, translated by PaymentClient",
    "advice": "go through the adapter (Anti-Corruption Layer): do not let the words of the other model in"
  }
  remember : Yes, but through the adapter. The agent gets the way to do it, not just the permission.
```

## How it works

```mermaid
flowchart LR
  cards["One card per service<br/>suppliers and customers"] --> portal["Portal<br/>read only"] --> mcp["MCP server"] --> agent["Agent"]
  portal --> ci["check_ci.py<br/>blocks if two cards disagree"]
```

| Tool | Use |
| --- | --- |
| `read_map` | The full context map: contexts, relations (upstream -> downstream) and a Mermaid diagram ready to paste. |
| `can_call` | May the source depend on the target, and in which way? |
| `blast_radius` | Who may be affected, directly or in cascade, if this context changes its model? |
| `find_inconsistencies` | Relations declared on one side only: the sign of a dependency the upstream team does not know about. |

Everything is in [`mcp_contextmap_ro.py`](mcp_contextmap_ro.py). The data is fictional: a small online shop.

## Who guarantees read-only access?

The portal: an nginx server that can only read files, on a folder mounted read only.

```bash
.venv/bin/python check_lock.py    # tries to write without going through the MCP server
```

A sentence such as “you must not write” in a prompt guarantees nothing. And read only does not mean harmless, because whatever is read is sent to an LLM:

| Risk | Here | Answer |
| --- | --- | --- |
| Information disclosure | The map shows an attacker where to go next | It is served on 127.0.0.1 only. Put authentication in front of a shared portal |
| Spoofing | A team publishes a card in the name of another one | Each card lives in its service's repository and goes through its review |
| Prompt injection | An order hidden in the summary of a card | Same answer: a reviewed card, and an agent that treats it as data |

## The gate stays in CI

```bash
.venv/bin/python check_ci.py   # code 1: Analytics reads Shipping's database, and Shipping does not know
```

Each relation is declared on both sides. When the two sides disagree, someone depends on you without your knowledge.

The MCP server **advises**, and an agent may ignore advice. `check_ci.py` **blocks**: run it in the CI of every repository.

## Use it for real

Publish a `service.json` card from the CI of each service to a static server, and set `CONTEXTMAP_URL` to it.

**Do not install it if** all contexts live in one repository: a map in a text file, read by the agent, is enough.

## Limits

- The map says what the teams declare, not what the code does. To check the code, see [Python.Coupling.MCP](https://github.com/venantvr/Python.Coupling.MCP).
- The advice for each relation is a general rule. The details stay with the teams.

---

Same family: [EventCatalog](https://github.com/venantvr/Python.EventCatalog.MCP) · [ReadModel](https://github.com/venantvr/Python.ReadModel.MCP) · [Ownership](https://github.com/venantvr/Python.Ownership.MCP) · [Glossary](https://github.com/venantvr/Python.Glossary.MCP) · [Coupling](https://github.com/venantvr/Python.Coupling.MCP) · [ADR](https://github.com/venantvr/Python.ADR.MCP)

Teaching code, with the passwords and tokens of a local demonstration. Not production-ready.
