# Scout architecture

One diagram per story. Boxes are real files; arrows are real calls or events.

## 1. What gets installed

```mermaid
flowchart LR
    repo["GitHub repo<br/>claude-scout"] -->|"/plugin marketplace add"| mkt["~/.claude/plugins/marketplaces/<br/>(whole repo clone)"]
    mkt -->|"/plugin install scout"| cache["plugin cache<br/>plugins/scout only"]
    cache --> skills["skills: suggest, refresh, status"]
    cache --> agents["agents: scout:reader, scout:refresher"]
    cache --> hooks["hooks: SessionStart, PreToolUse,<br/>PostToolUse, Stop, SubagentStop"]
    hooks --> data["${CLAUDE_PLUGIN_DATA}/record.json<br/>(hooks only)"]
    skills --> state["~/.scout/<br/>state.json, digest.md, profile.json"]
```

Developer material (`openspec/`, `docs/`, `tests/`, this repo's `CLAUDE.md`) is in the marketplace clone
but never in the loaded plugin.

## 2. One session, in time

```mermaid
sequenceDiagram
    participant U as User
    participant CC as Claude Code
    participant H as Scout hooks
    participant M as Claude
    participant F as scout:refresher (fork)
    CC->>H: SessionStart (startup)
    H-->>U: ≤3 lines (warnings, setup hint)
    H-->>M: context: refresh due, suggestion due, project + hash
    M->>CC: Skill scout:refresh (announced in one sentence)
    CC->>H: PreToolUse(Skill)
    H-->>CC: allow (exactly scout:refresh / suggest / status)
    CC->>F: fork with inlined policy and exact grants
    F->>F: fetch sources, gate, review, write state
    CC->>H: PostToolUse(Write ~/.scout/*.json)
    H-->>F: exit 2 on invalid JSON, so F repairs it
    F-->>M: run report
    CC->>H: SubagentStop / Stop → on_stop.py
    H->>H: commit if ~/.scout is a repo
```

## 3. The end-of-turn commit

```mermaid
flowchart TD
    start["on_stop.py<br/>(Stop / SubagentStop)"] --> repo{"~/.scout/.git<br/>exists?"}
    repo -- no --> done["nothing"]
    repo -- yes --> checks{"real .git dir, no commondir,<br/>config keys allowlisted?"}
    checks -- no --> refuse["record failure + action<br/>(no git process ran)"]
    checks -- yes --> changed{"state files<br/>changed?"}
    changed -- no --> done
    changed -- yes --> safe{"no rebase/merge/…,<br/>on a branch, JSON parses,<br/>no secret pattern?"}
    safe -- no --> refuse
    safe -- yes --> commit["git add + commit -- files<br/>(GIT_* cleared, fsmonitor off,<br/>empty hooksPath, no signing)"]
    commit --> rec["record last commit + unpushed count"]
```
