# Changelog — sdd-generators

The release history of the `sdd-generators` plugin, newest first. Each heading is a value
the `version` field of `.claude-plugin/plugin.json` has carried. This file is the plugin's
one history document: every other document of the kit describes the current release only.
Dates and diffs live in version control (`git log -- plugins/sdd-generators`).

How to use the current release, and in what order, is in [USAGE.md](USAGE.md). How a
release reaches a machine is in the kit's `AGENTS.md`, under "Update (end user)".

From 3.1.0 on, every change is written in three parts: **What changed**, **Why**, and
**Benefits**. Earlier releases get a short entry each.

## 4.0.0

**Breaking.** The kit's marketplace id is `claude-kit`; through 3.1.2 it was
`mcardia-claude-kit`. No skill, agent, script or template changed.

**What changed.** The `name` field of the kit's marketplace manifest is `claude-kit`. The
plugin is installed and updated as `sdd-generators@claude-kit`, and the marketplace is
refreshed with `claude plugin marketplace update claude-kit`. `USAGE.md` names the
marketplace and the install key that way.

**Why.** The repository is `mcardia/claude-kit`, and the marketplace id now says the same
thing: one name for the kit, in the address a machine adds and in the key it installs by.
The number is a major one because an install is keyed by `<plugin>@<marketplace id>`: the
key a machine holds and the key a project's settings enable both stop naming this plugin,
and neither is repaired by an update.

**Benefits.** The install commands carry one name instead of two. A machine set up from
this release on never sees the former id.

### Behaviour changes to know before updating

- **An install made as `sdd-generators@mcardia-claude-kit` does not carry over.** On a
  machine that added the marketplace under the former id, `claude-kit` names no
  marketplace and `sdd-generators@claude-kit` names no install. Move the machine once, in
  this order:

  ```sh
  claude plugin marketplace add mcardia/claude-kit
  claude plugin install sdd-generators@claude-kit
  claude plugin marketplace remove mcardia-claude-kit
  ```

  Run the `install` line once for each plugin of the kit the machine had —
  `claude plugin list` shows them as `<plugin>@mcardia-claude-kit` — and run `remove`
  last: removing a marketplace uninstalls every plugin installed from it, so removing
  first leaves the machine without them, the operator-decision gate included, until the
  installs are done.
- **A project that declares the marketplace in `.claude/settings.json` renames its keys.**
  The `extraKnownMarketplaces` key becomes `claude-kit`, and each `enabledPlugins` key
  becomes `<plugin>@claude-kit`.
- **The marketplace clone is at `~/.claude/plugins/marketplaces/claude-kit/`.** A command
  pasted from an earlier release that reads a file under
  `~/.claude/plugins/marketplaces/mcardia-claude-kit/` names the clone of the former id,
  which no update refreshes.

## 3.1.2

Documentation only. No skill, agent, script or template changed.

**What changed.** The install commands in `USAGE.md` name the kit's GitHub repository as
`mcardia/claude-kit`: `/plugin marketplace add mcardia/claude-kit` and its CLI form. The
marketplace id is unchanged — a plugin is still installed and updated as
`sdd-generators@mcardia-claude-kit`.

**Why.** The repository is `mcardia/claude-kit`. `marketplace add` takes a repository, so
the guide has to name the one that exists; `install` and `update` take the marketplace id,
which is the `name` field of the marketplace manifest and what an installed plugin is keyed
by.

**Benefits.** A new machine following the guide adds the marketplace from the repository's
own address. A machine that already has the kit changes nothing: its plugins keep their
keys and update by the same names.

## 3.1.1

Documentation, plus one line in the scaffold's closing output. No agent or template changed.

**What changed.** This changelog exists. `USAGE.md` is rewritten as the ordered guide: the
path for a new project, the path for an existing one, and for each step when to run it,
what it asks, what it writes, how to know it is done and what comes next. The kit's
`README.md` points at both files. The scaffold's printed next steps and its `SKILL.md`
now list `/sdd-generators:c4` after `spec`, as `USAGE.md` orders it. The kit's release
steps say a plugin's `CHANGELOG.md` gets the new version's entry in the same change.

**Why.** 3.1.0 turned nine independent commands into one path with an order. That order
was the row sequence of a table and the scaffold's closing output; no document said, per
step, when to run it, what it asks and how to know it is done. What a release changed was
only in pull-request text, which an installed plugin does not carry.

**Benefits.** The order, the upgrade notes and the history ship inside the plugin, so they
are on every machine that has it. The patch number is what delivers them: a plugin update
triggers only on a version change.

## 3.1.0

The kit gets one standard project organization and the means to create it. A new skill,
`scaffold`, lays the organization out in a new or existing repository, and the eight
document generators now share one rule for where the corpus is.

### The `scaffold` skill

**What changed.**

- A ninth command, `/sdd-generators:scaffold`. It drives a standard-library Python script
  (`skills/scaffold/scaffold.py`), a template tree and a behavioural suite
  (`skills/scaffold/test_scaffold.py`).
- **Layout.** It creates the structural root `AGENTS.md`, which names `docs/AGENTS.md` as
  the constitution, and the `docs/` corpus tree: the corpus `README.md`, a `README.md` for
  `standards/`, `architecture/decisions/`, `specs/`, `ops/` and `guides/` (the index,
  where the directory keeps one), the `ai-execution.md` standard as a draft, and the
  runbook and guide skeletons. One
  layout in two packagings: `single` (one repository, `docs/` is a directory) and
  `aggregator` (`docs/` and one code directory are git submodules, each with its own
  ignore file and hooks). The layout is drawn once, in `USAGE.md`.
- **Agents.** It writes `worker`, `verifier` and `cascade-validator` into the project's
  own `.claude/agents/`. Each carries the project's name and path, one shared rules block
  and a base tool list that `--extra-tools` extends. `--effort` sets the `effort` field
  and `--model` writes the subagent model pin into `.claude/settings.json`; with neither
  given, no value and no settings file are written.
- **Hooks.** It writes `.githooks/commit-msg` (the commit-message grammar) and
  `.githooks/pre-commit` (a staged-diff secret scan when `gitleaks` is installed, then the
  docs gate when the repository carries one) into every repository that takes commits of
  its own content. It also writes a `.gitignore` into each repository root and, in the
  code repository, a pull-request template with the completion receipt.
- **No-overwrite guarantee.** Every write is an exclusive create. An existing path is
  never opened for writing; the run reports each target as `created`, `present-identical`
  or `present-differs`, and `--check` prints the same plan and writes nothing.
- **Refusals before any write.** The script refuses when a repository root has no `.git`,
  when a target would resolve outside the root, when a template placeholder does not
  resolve, and under the legacy guard below.
- **Legacy guard.** It refuses where one of the generators' former default locations still
  exists: a root `AGENTS.md` that is itself the constitution, a root `methodology.md`,
  `standards/`, `specs/` or `architecture/`, a `docs/traceability.md`, a
  `scripts/check-docs.sh`. For a path that is recognisably the kit's own artifact it
  prints the `git mv` line and moves nothing. A path at one of those locations that is
  something else is named with no move proposed.
- **`--keep <path>`.** The user's explicit answer for an unrelated directory or file at a
  former default location: it stays where it is and the scaffold is created beside it.
  Repeatable. It does not apply to a root `AGENTS.md`, whose way out is one line naming
  `docs/AGENTS.md`.
- It never commits, pushes, creates a remote, adds a submodule, moves a file or changes
  git configuration. It prints those commands, every path quoted for the shell.

**Why.**

- The generators assumed an organization that nothing created. Each project assembled it
  by hand, and the indexes, agent definitions and hooks that execute a constitution's
  policy were rewritten per project.
- The script writes into a user's repository, so the failure to rule out is a file
  overwritten. An exclusive create makes that a property of the one write site instead of
  a promise in prose.
- Scaffolding beside a former default location would open a second tree for the same
  artifact, which is the drift the kit exists to prevent. So the run stops there.
- A move is printed only for a recognisable artifact because an unrelated root `AGENTS.md`
  or `specs/` directory, moved as proposed, would be installed as a corpus document.
  `--keep` exists because without it such a project could not scaffold at all without
  renaming its own directory.
- The three role agents are project policy, so they are project files. No template states
  a model or an effort value, because what a fleet of agents costs is the project's call.

**Benefits.**

- One command gives a repository the organization every other generator assumes.
- It is safe on a repository that already has content, and safe to run twice: a second run
  with the same answers creates nothing.
- A project on the former default layout is told exactly which moves reach the standard
  one, and loses nothing by declining them.
- The review and execution roles resolve by plain names in the project and are the
  project's to edit from the first commit.
- Once the hooks are activated, a commit that breaks the message grammar or the docs gate
  is stopped on the contributor's machine, and so is one that stages a secret where
  `gitleaks` is installed.

### One corpus root for the eight generators

**What changed.** `constitution`, `prd`, `adr`, `spec`, `c4`, `traceability`, `doclint`
and `readiness-audit` each carry the same sentence, in the same words, in a `Location`
section; `USAGE.md` quotes it once. The corpus root is the directory that holds the
constitution: the repository root when the root `AGENTS.md` is itself the constitution,
`docs/` otherwise. Every path a generator names is relative to it, and an artifact that
already exists at another path is updated where it is. Four defaults were restated to fit
one tree: the methodology is `standards/methodology.md`, the traceability matrix is
`project/traceability.md`, the docs gate is under `scripts/ci/`, and the verification
standard is `standards/VERIFICATION.md`.

**Why.** Each generator used to state its own default, and the defaults did not describe
one tree: the constitution and the docs gate at the repository root, the traceability
matrix and the verification standard under `docs/`. A project that ran them all got a
corpus in two places.

**Benefits.**

- One rule decides where every document lands, in a scaffolded project and in one that
  never scaffolds.
- A project keeps the layout it has: its existing artifacts are updated in place and never
  duplicated at a new default.
- The scaffold suite holds the eight skills to the one sentence, so the rule cannot drift
  between them.

### `constitution`: the standard defaults and the execution-state question

**What changed.**

- One opening question: does the project adopt the kit's standard defaults? On a yes,
  every stage is pre-filled from the Smart Defaults list and runs as confirm-or-adjust,
  each item still marked as a hypothesis. On a no, the stages run as open questions, as
  before. Every stage is still visited either way, and the operator-decisions stage is
  never pre-filled.
- The Smart Defaults list gains READMEs as indexes, the two-stage review with a synthesis,
  issue references by `Refs`, local-first gates, atemporal bodies, the scripting language
  and execution state.
- The artifact-taxonomy stage closes with one more question: where execution state lives,
  and which corpus artifacts, if any, carry a slice of it. The answer renders as one
  bullet under the taxonomy table and as `execution_state` in the JSON twin.
- The `AGENTS.md` template gains two slots under editing and tooling discipline — the
  atemporality rule and the scripting-language rule — and one preamble sentence: a
  contributor's personal configuration is never required executor context.
- The operator-decision block is unchanged and no section was renumbered.

**Why.** A project that wants the kit's defaults had to be walked through every stage as
if it had none. And the corpus records decisions and targets while a tracker records
progress: a constitution that never says so leaves room for a second, drifting record of
what is done.

**Benefits.**

- A project adopting the defaults confirms answers instead of composing them, and nothing
  is adopted unseen.
- The atemporality rule the generated docs gate enforces has an owning section in the
  constitution to cite.
- The `operator-decision-gate` plugin reads the same section shape as before.

### `doclint`: a Python gate, with three more checks

**What changed.**

- The generator emits Python instead of bash, as three files under `scripts/ci/` of the
  corpus root: `check_docs.py` (the gate, standard library only, one in-memory pass),
  `check-docs.sh` (an alias that execs it and holds no logic) and `test_check_docs.py`
  (the gate's own fixture suite). It used to emit one bash file, `scripts/check-docs.sh`.
- Three checks are added: **8** index completeness, **9** contiguous ADR numbering,
  **10** atemporality. Check 10 skips fenced code blocks and fires on a dating phrase only
  when a date follows it.
- Check numbers are append-only: a dropped check leaves its number unused.
- Every check cites its owning rule, and a check with no owning rule is not emitted; it is
  raised to the user as a gap.
- The gate's scope is the corpus root derived from its own path, intersected with
  `git ls-files`, never the git toplevel.
- Verification is a fixture suite instead of hand-run negative probes: one clean corpus,
  at least one defect fixture per check, and one allowed fixture per false positive a
  check was refined against.

**Why.** A script that parses file content is Python under the kit's standard defaults,
and the bash gate was the exception. The git toplevel is the wrong root when the corpus is
`docs/` inside a larger repository. A probe run once by hand proves a check on the day it
ran; a committed fixture proves it on every run. The three added checks guard what the
standard layout and defaults state: one index row per document, contiguous decision
numbers and atemporal bodies.

**Benefits.**

- The gate is testable, and ships with the suite that tests it.
- A finding printed by an older run still names the same check.
- A refinement against a false positive cannot be undone unnoticed.
- In a scaffolded project the gate is wired the moment the file exists: the scaffolded
  `pre-commit` hook already looks for it.

### Index rows maintained by `adr`, `constitution` and `readiness-audit`

**What changed.** When the index exists, the generator that writes a document adds its row
in the same pass: `adr` adds the decision to `architecture/decisions/README.md` (number as
a link, title, status), `constitution` adds the methodology row to `standards/README.md`,
and `readiness-audit` adds the `VERIFICATION.md` row there on its first run. `adr` also
reads the decision directory before numbering: the next number is contiguous, never
skipped and never reused.

**Why.** The scaffold creates the indexes, and a generator that left its row to be added
by hand would hand the next docs-gate run a finding of its own making.

**Benefits.** An index is complete the moment its document exists, and checks 8 and 9 of
the docs gate pass on a corpus the generators wrote.

### Behaviour changes to know before updating

- **`constitution` in a project with no root `AGENTS.md` writes `docs/AGENTS.md`.** It
  used to write the root file. With no root `AGENTS.md`, nothing that is loaded on its own
  names the constitution. The skill says so before the interview and on delivery, and
  gives the two remedies: run `/sdd-generators:scaffold`, or add one line to a root
  `AGENTS.md` naming `docs/AGENTS.md` as the constitution.
- **Artifacts that already exist are updated where they are.** A project whose root
  `AGENTS.md` is its constitution keeps the repository root as its corpus root, and an
  existing `docs/traceability.md` or `scripts/check-docs.sh` is updated in place. Nothing
  moves unless the user moves it.
- **A new document lands at the new default.** In a project that has not authored a given
  artifact yet, the methodology, the traceability matrix and the docs gate land at the
  paths named above, relative to the corpus root.
- **`scaffold` refuses on the former default layout** and prints the moves. Declining them
  is supported: the project simply does not scaffold.

### Known limits

- The generated agent definitions carry the absolute project root, in two rules of each
  file. A clone at another path, or a git worktree, edits them.
- The `.gitignore` template's `.env*` pattern also ignores a `.env.example`.
- The `commit-msg` hook enforces one grammar: a closed type set, a subject-length ceiling
  and the `!` / `BREAKING CHANGE:` pairing. A project whose methodology picks another
  convention changes the hook to follow it.
- `doclint` does not state how an existing bash gate is converted, and the reference gate
  derives the corpus root as two levels above `scripts/ci/`: a gate kept at another depth
  needs that derivation adjusted.

## 3.0.1

`docs-auditor` loads only the tools it uses and no `CLAUDE.md`: it carries `omitClaudeMd`
and a read-only tool allowlist. The auditor reads the corpus constitution itself and must
not inherit the orchestrator's beliefs, and every spawn was paying for context it never
used.

## 3.0.0

**Breaking.** The operator-decision gate left this plugin and became
`operator-decision-gate`, a separate install: the `od` skill, the `od-lens` agent, the
`od-gate` workflow and both hooks are no longer shipped here. The operator-decisions stage
of the `constitution` interview stays, since that generator owns `AGENTS.md`; the gate
only reads the section it renders. A machine that had the gate through `sdd-generators`
installs the new plugin once to keep it.

## 2.1.0

The operator-decision gate: an `od` skill, an `od-lens` agent, an `od-gate` workflow and
two hooks that refuse a handover missing its record. `constitution` gains the optional
operator-decisions stage and the `AGENTS.md` section that renders it.

## 2.0.1

The mandatory `model: opus` pin on `docs-auditor` and `c4` is lifted. Both run on the
model of the invoking session; Opus is a suggestion.

## 2.0.0

**Breaking.** The plugin is reduced to what no Claude Code built-in covers. Removed: the
`mermaid`, `research-briefing` and `research-document` skills, and the `cascade-reviewer`,
`cascade-validator`, `sdd-executor`, `mermaid-diagram-generator` and
`c4-diagram-generator` agents. The C4 agent is folded into the `c4` skill, and the lens
definitions live only in `docs-auditor`. The built-in that takes over each removed job is
listed in `USAGE.md`. The release commit records the always-on cost going from 17
components to 9.

## 1.4.3

The executability lens is removed from `readiness-audit`. The over-engineering lens is
redefined to ask whether a capability should exist at all, with a suspect list and the
evidence each finding must trace. No 1.4.2 was published.

## 1.4.1

The executability lens becomes opt-in and off by default; the audit's spawn floor returns
to four lenses.

## 1.4.0

`readiness-audit` spawns the harness and over-engineering lenses as core lenses beside
consistency and completeness, and gains an executability lens. The default diagram paths
become `architecture/diagrams` (platform) and `specs/<feature>/diagrams` (feature).

## 1.3.0

Three new skills — `traceability`, `doclint`, `readiness-audit` — and four agents:
`docs-auditor`, `cascade-reviewer`, `cascade-validator`, `sdd-executor`. `spec` installs
`specs/.template/` on its first run in a project, and the `constitution` template gains
the amendment protocol.

## 1.2.0

The C4 and Mermaid generators ship as registered subagents. `c4` gains its two scopes —
`platform` (canonical C1 and C2, plus the naming registry) and `feature` (C3 that reuses
the registry's names verbatim) — and `mermaid` stops emitting C4 structural views.

## 1.1.2

The `name` field is dropped from the skills' frontmatter, so the skill picker shows the
command name.

## 1.1.1

The `adr`, `constitution` and `prd` descriptions are quoted: a colon in an unquoted
description was invalid YAML and the skill failed to load.

## 1.1.0

`spec` starts with a discovery phase: it scans the repository for existing documentation,
shows a short context map and confirms it before the interview.

## 1.0.0

The first plugin release. Eight generators become skills invoked as
`/sdd-generators:<name>`: `constitution`, `prd`, `adr`, `spec`, `research-briefing`,
`research-document`, `c4` and `mermaid`.
