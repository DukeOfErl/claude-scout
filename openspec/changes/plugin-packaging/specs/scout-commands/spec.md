# Spec Delta

## Purpose

Defines the commands a user runs to work with scout, the single policy they share, and the tool grants
each command carries so that routine runs do not prompt.

## ADDED Requirements

### Requirement: Three commands
The plugin SHALL provide exactly three user-invocable commands: `/scout:suggest` (surface at most one
item, today's default `/scout`), `/scout:refresh` (today's `/scout scout`), and `/scout:status`
(read-only report, except for the push question).

#### Scenario: Commands listed
- **WHEN** a user types `/scout:` in a session with the plugin installed
- **THEN** exactly `suggest`, `refresh` and `status` are offered

#### Scenario: Old command name
- **WHEN** a user who installed 0.1.0 runs `/scout` after migrating
- **THEN** no scout command answers to that name, and the README's upgrade section names the three replacements

### Requirement: One shared policy
The policy (traction gate, promotion review, scoring, suggestion rules, profile maintenance, sources,
push rules) SHALL exist in exactly one file in the plugin. All three commands SHALL read it. No command
SHALL carry its own copy of a policy rule.

#### Scenario: Single source of policy
- **WHEN** the plugin directory is searched for the traction-gate rule text
- **THEN** it is found in the shared policy file only

#### Scenario: Command loads policy
- **WHEN** any of the three commands runs
- **THEN** it reads the shared policy before acting, and its own file holds only what is specific to that command

### Requirement: Tool grants travel with the commands
Each command SHALL declare in `allowed-tools` the tools its routine run needs. A user-typed command SHALL
then run without permission prompts for those tools. Grants SHALL be as narrow as the platform permits
and SHALL NOT include `Bash` patterns that run arbitrary commands.

#### Scenario: User-typed refresh
- **WHEN** a user types `/scout:refresh` with default sources and no scout allow rules in their settings
- **THEN** the run fetches the default sources and writes state without a permission prompt

#### Scenario: Model-invoked refresh
- **WHEN** the model starts the refresh itself, after the SessionStart hook says it is due
- **THEN** the user is asked once to approve the skill invocation, and the README says this prompt is expected

### Requirement: Refresh runs without blocking project work
`/scout:refresh` SHALL run in a forked or background context. A refresh started by the model SHALL NOT
take over the foreground conversation.

#### Scenario: Refresh while working
- **WHEN** a refresh is started during a session in which the user is working on a project
- **THEN** the user can keep working while it runs, and its result arrives as a report when it finishes

### Requirement: Path references resolve inside the plugin
Commands and hooks SHALL refer to plugin files only through the plugin's root path variable, never
through an absolute path or `~/.claude/skills/scout`.

#### Scenario: Installed under the plugin cache
- **WHEN** the plugin runs from its install location in the plugin cache
- **THEN** every reference to the shared policy and to hook scripts resolves, and nothing reads from `~/.claude/skills/scout`
