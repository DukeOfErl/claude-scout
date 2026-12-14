# 0010. Record the Claude Code platform facts the plugin relies on

- **Status:** accepted
- **Date:** 2026-12-09
- **Pull request:** (plugin-packaging)

## Context

The plugin design (`openspec/changes/plugin-packaging/design.md`) relies on platform behaviour that
changes between Claude Code releases. The first draft of the plan got several of these facts wrong, so
each one is recorded here with the evidence behind it.

## Decision

These facts were checked on 2026-12-09, against Claude Code **2.1.340** (`claude --version`) and against
the docs pages fetched that day as `https://code.claude.com/docs/en/<page>.md`.

### From the docs

| Fact | Page and section |
|---|---|
| `~/.claude/` and `.git` are protected directories. Writes prompt in default and acceptEdits mode, go to the classifier in auto mode, and settings allow rules do not pre-approve them. | permission-modes, "Protected paths" |
| `Write(path)` rules never match. `Edit(path)` covers all file-editing tools. Paths use gitignore syntax, and `~/` means home. | permissions, "`Write(path)` … rules don't match", "How path patterns match" |
| `Edit(*)`-style wildcard rules pre-approve only inside the working directories. | permissions, "Allow a file tool outside the working directories" |
| Hooks on one event run in parallel. | hooks, "Hook handler fields" |
| On `Stop`/`SubagentStop`, `decision: block` and `hookSpecificOutput.additionalContext` both continue the conversation. | hooks, decision-control table |
| SessionStart `source` is `startup`, `resume`, `clear`, `compact` or `fork`. | hooks, SessionStart input |
| `async: true` runs a command hook in the background, and `timeout` is not enforced on it. | hooks, common fields |
| Exec form (`command` + `args`) passes each argument unquoted. It is needed for paths containing spaces, and for `${user_config.*}` in hooks. | hooks, "Exec form and shell form" |
| `CLAUDE_PLUGIN_ROOT`, `CLAUDE_PLUGIN_DATA` and `CLAUDE_PROJECT_DIR` are exported to hooks. `CLAUDE_PLUGIN_OPTION_<KEY>` is exported for every option. | hooks, exec form; plugins-reference, user configuration |
| `${CLAUDE_PLUGIN_DATA}` is `~/.claude/plugins/data/<id>/` and is deleted on uninstall. | plugins-reference, variables table |
| `${CLAUDE_PLUGIN_ROOT}` and `${CLAUDE_PLUGIN_DATA}` are substituted in SKILL.md content and in **Bash** rules in `allowed-tools`. Substitution in `Read`/`Edit` rules is not documented. | skills, string substitutions |
| `${user_config.KEY}` is substituted in skill and agent content (non-sensitive values only) and in exec-form hook args. | plugins-reference, user configuration |
| `version` is not checked against semver, so pre-release strings are accepted. | plugins-reference, `version` |
| The manifest `network.hosts` field declares hosts. It does not allow or block any of them. | plugins-reference, fields |
| `SubagentStop` input carries `agent_id` and `agent_type`. | hooks, common input fields |

### From probes

A throwaway plugin was loaded with
`claude -p … --plugin-dir <probe> --setting-sources project --permission-mode default`, with user
settings excluded. The probe plugin is kept out of the repo. Its skills and hooks are described here.

| Probe | Result |
|---|---|
| A user-typed skill with `allowed-tools: Edit(~/.scout-probe/state.json)` writes that file, which is outside the working directory. | **Allowed** with no prompt. |
| The same skill writes `~/.scout-probe/.git/config`. | **Denied**: a protected path, not covered by the grant. |
| The same skill writes `~/.scout-probe/other.json`. | **Denied**: not granted. |
| Control: a skill with no `allowed-tools` writes `~/.scout-probe/control.json`. | **Denied**, which shows the probe can fail. |
| Model-invoked `Skill` call to a plugin skill **with** `allowed-tools`, where a plugin `PreToolUse` hook returns `permissionDecision: allow` for exactly that skill name. | **Allowed**, and the skill's grant then applied (its write succeeded). |
| Model-invoked `Skill` call to a sibling skill with `allowed-tools` that the hook does not approve. | **Denied**. This is the control for the row above. |
| Model-invoked `Skill` calls to plugin skills **without** `allowed-tools`. | Allowed with no approval. A skill that grants nothing needs no approval. |
| `context: fork` with `agent: probe:refresher` (namespaced). | `SubagentStop.agent_type` is `probe:refresher`. |
| `context: fork` with `agent: refresher` (bare). | It silently ran as `general-purpose`, so the agent must be namespaced. |
| A skill `Read`s `${CLAUDE_PLUGIN_ROOT}/policy.md` with no `Read` grant, or with `Read(${CLAUDE_PLUGIN_ROOT}/**)`. | **Denied both times**: the variable is not substituted in `Read` rules, and reads outside the working directory need approval. |
| Skill injection `` !`cat "${CLAUDE_PLUGIN_ROOT}/policy.md"` `` with a matching Bash allow rule. | **Blocked**: `cat` of a file outside the working directory is refused, whatever the rule says. |
| Skill injection `` !`python3 "${CLAUDE_PLUGIN_ROOT}/scripts/show-policy"` `` with `allowed-tools: Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/show-policy")`, from a plugin path containing a space. | **Allowed**, and the policy text is inlined. The control without the rule needs approval. |
| A user-typed skill with `allowed-tools: Edit(~/.scout-probe/state.json)` spawns an agent through the Agent tool, and the agent writes that file. | **Allowed** with no prompt: the skill's grants carry into the agent it spawns. |
| A skill grant used on a **later turn** of the same session (`claude -p --resume`): turn 1 invokes a skill with `Edit(~/.scout-probe/state.json)`, turn 2 asks for that write. | **Denied**: grants last only for the turn that invoked the skill. So scout records a later reaction by invoking `/scout:suggest record …` again. |
| SessionStart / Stop / PreToolUse / SubagentStop stdin and env. | As documented: `source: startup` on start; `tool_input.skill` on PreToolUse(Skill); the three `CLAUDE_*` variables in env. |

**Re-run on 2026-12-11 against 2.1.345** with `tests/probes/allowed_tools_probe.py`: all 11 probe cases match the table above.

### Interactive (observed by the maintainer, 2026-12-11)

A probe skill with `context: fork`, `agent: probe:refresher` and `background: true` ran a 25-second task.

- The user could keep typing while it ran. The fork finished, and its result reached the main
  conversation as a message from the background agent, which Claude then relayed.
- **A `systemMessage` returned by a `SubagentStop` hook was not shown to the user.** No line from the
  probe's hook appeared. Anything the user must see has to be emitted from a main-thread `Stop` or from
  `SessionStart`.
- In print mode (`-p`), the same fork can end with the session before finishing. An independent re-run
  in another session saw that. Headless tests of background forks are therefore not conclusive.
- A SessionStart `systemMessage` wrapped in `\033[33m…\033[0m` showed in yellow in the terminal, as the
  0.1.0 silence warning, so ANSI colour in `systemMessage` renders there.
- `--setting-sources project` does not keep claude.ai connectors out of a session. Isolation tests
  should not assume it does.

## Trade-off

Each recorded fact is a snapshot of 2.1.340. A later release can change any of them. The headless probes
are kept as a manual regression check (`tests/probes/`, task 8.2), to be re-run when the minimum
supported version moves.
