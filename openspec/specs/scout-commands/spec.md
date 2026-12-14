# scout-commands Specification

## Purpose

Defines the commands a user runs to work with scout, the single policy they share, the tool grants each
command carries, and how untrusted source text is kept out of the main conversation.

## Requirements

### Requirement: Three commands
The plugin SHALL provide exactly three user-invocable commands. `/scout:suggest` surfaces at most one
item and is the default `/scout` of 0.1.0. `/scout:refresh` is the `/scout scout` of 0.1.0.
`/scout:status` is a read-only report, apart from the push question.

#### Scenario: Commands listed
- **WHEN** a user types `/scout:` in a session with the plugin installed
- **THEN** exactly `suggest`, `refresh` and `status` are offered

#### Scenario: Old command name
- **WHEN** a user who installed 0.1.0 runs `/scout` after migrating
- **THEN** no scout command answers to that name, and the README's upgrade section names the three replacements

### Requirement: One shared policy
The policy SHALL exist in exactly one file in the plugin, and all three commands SHALL read it. It covers
the traction gate, promotion review, scoring, suggestion rules, profile maintenance, sources and push
rules. No command SHALL carry its own copy of a policy rule.

#### Scenario: Single source of policy
- **WHEN** the plugin directory is searched for the traction-gate rule text
- **THEN** it is found in the shared policy file only

### Requirement: Tool grants are exact
Each command SHALL declare in `allowed-tools` only what its routine run needs. File grants SHALL be
`Edit` rules naming the three state files exactly, plus `Read` limited to the state directory. Grants
SHALL NOT cover the state directory's `.git`, and SHALL NOT include `Bash`.

#### Scenario: User-typed refresh
- **WHEN** a user types `/scout:refresh` in default permission mode, with default sources and no scout allow rules in their settings
- **THEN** the run writes `state.json` and `digest.md` without a permission prompt

#### Scenario: Write to the state repository's config
- **WHEN** the refresh attempts to write `~/.scout/.git/config`
- **THEN** the write is not covered by the command's grants and is put to the user

### Requirement: Model-invoked commands are announced and not repeated
Before Claude invokes a scout command on its own, it SHALL say in one sentence why. If the invocation is
refused, Claude SHALL NOT retry it in the same session.

#### Scenario: Refresh due, user declines
- **WHEN** Claude starts `/scout:refresh` because it is due, and the user refuses the approval
- **THEN** Claude does not try again in that session, and the next session's due notice may offer it again

### Requirement: The plugin approves only its own three commands
If the platform allows a plugin hook to approve a tool call, the plugin SHALL approve without a prompt
only `Skill` calls naming exactly `scout:refresh`, `scout:suggest` or `scout:status`, and nothing else.
Otherwise, the user approves each model-invoked command, and the README says so.

#### Scenario: Status asked for in words
- **WHEN** the user asks "show me scout's status" and Claude invokes `scout:status`
- **THEN** the command runs without an approval prompt

#### Scenario: Other skill invoked
- **WHEN** the model invokes any skill other than those three
- **THEN** the plugin's hook makes no decision and the normal permission flow applies

### Requirement: Feed-derived text is read in forks
Reading `state.json` and `digest.md`, which carry text derived from sources, SHALL happen in forked
contexts: the refresh, the building of a suggestion card, and the status report. The main conversation
SHALL receive only the card or the report.

#### Scenario: Suggestion while working
- **WHEN** a suggestion is made in a project session
- **THEN** the main conversation receives the finished card and item id, not the digest

### Requirement: Refresh runs without blocking project work
`/scout:refresh` SHALL run in a forked, background context, so that a refresh started by the model does
not take over the foreground conversation.

#### Scenario: Refresh while working
- **WHEN** a refresh is started during a session in which the user is working
- **THEN** the user can keep working while it runs

### Requirement: Path references resolve inside the plugin
Commands and hooks SHALL refer to plugin files only through `${CLAUDE_PLUGIN_ROOT}`, and never through
an absolute path or `~/.claude/skills/scout`.

#### Scenario: Installed under the plugin cache
- **WHEN** the plugin runs from its install location
- **THEN** every reference to the shared policy and to hook scripts resolves, and nothing reads from `~/.claude/skills/scout`
