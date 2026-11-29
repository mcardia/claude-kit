# sdd-generators

Generators that bootstrap the organization, the governance and the design documents of a
**Spec-Driven Development (SDD)** project. One of them scaffolds the project layout; the
others each run a focused, one-question-at-a-time interview and emit ready-to-use
Markdown (and, on request, a JSON twin with English keys).

They encode one core discipline — **one authority per fact**: every concrete fact is
*defined* in exactly one document; every other mention is a reference or a clearly
subordinate illustration.

This file is the guide to using them, and in what order. What each release changed, why
and to what benefit is in [CHANGELOG.md](CHANGELOG.md).

## Prerequisites

Install the plugin from the `mcardia-claude-kit` marketplace, in an interactive Claude
Code session:

```sh
/plugin marketplace add mcardia/mcardia-claude-kit
/plugin install sdd-generators@mcardia-claude-kit
```

The CLI form is `claude plugin marketplace add mcardia/mcardia-claude-kit` followed by
`claude plugin install sdd-generators@mcardia-claude-kit`. Updating an installed plugin is
a different sequence; it is written down once, in the kit's `AGENTS.md`, under "Update
(end user)".

What the path below needs on the machine:

- **`git`** — required. `scaffold` refuses a root that carries no `.git`, and the docs
  gate reads its file set from `git ls-files`.
- **`python3`** — required. The scaffold script, the `commit-msg` hook and the docs gate
  are Python, standard library only.
- **`gitleaks`** — optional. The `pre-commit` hook scans the staged diff with it; without
  it the hook warns that the diff was not scanned and lets the commit through.
- **`plantuml`** — optional. `c4` renders PNGs with it, and the docs gate's diagram check
  goes deeper when it is present. Its absence is a note, never a failure.
- **`operator-decision-gate`** — optional, a separate plugin of the same marketplace. It
  enforces the operator-decision section, if the constitution has one (see
  [The operator-decision section](#the-operator-decision-section)).

## Commands

Each skill is invoked explicitly (it never auto-triggers). A project runs them in this
order; [A new project, step by step](#a-new-project-step-by-step) and
[An existing project](#an-existing-project) walk it.

| Command | Produces | Role |
|---|---|---|
| `/sdd-generators:scaffold` | the project layout: root `AGENTS.md`, the `docs/` tree and its indexes, `.claude/agents/`, git hooks, PR template | the standard organization every other generator assumes; creates what is missing and never overwrites |
| `/sdd-generators:constitution` | `AGENTS.md` + `standards/methodology.md` | method pillars, source-of-truth hierarchy, artifact taxonomy (the anti-drift core), and the optional operator-decision section |
| `/sdd-generators:prd` | `project/prd.md` | problem, goals + metrics, scope, behavior, non-functional targets |
| `/sdd-generators:adr` | one `architecture/decisions/adr-NNN-<slug>.md` | a single architecture decision: context, options, decision, trade-offs |
| `/sdd-generators:spec` | `specs/<feature>/{spec,plan,tasks}.md` | per-feature WHAT → HOW → tasks |
| `/sdd-generators:c4` | C4 PlantUML diagrams | canonical C1+C2 and the naming registry at platform scope; C3 per feature |
| `/sdd-generators:traceability` | `project/traceability.md` | requirement/criterion/target → owning spec/task; cross-feature criteria registry |
| `/sdd-generators:doclint` | `scripts/ci/check_docs.py`, its `check-docs.sh` alias and its fixture suite | project-tailored docs gate in Python: dead references, stale markers, name drift, coverage, diagram integrity, index completeness, ADR numbering, atemporality |
| `/sdd-generators:readiness-audit` | audit verdict + fix plan | multi-lens agent audit → cross-verified fix plan → fresh-eyes re-verification that declares READY |

Every path in the "Produces" column except the scaffold's is relative to the **corpus
root** (next section).

Authority flows top-down: **ADRs > standards > reference docs > running system**. Specs
derive from ADRs and never override them.

## Where the generators write: the corpus root

The eight document generators share one location rule, stated in each of them in the
same words:

> **Corpus root** — the directory that holds the project constitution. It is the
> repository root when the root `AGENTS.md` is itself the constitution (it does not name
> `docs/AGENTS.md`); otherwise it is `docs/`. Every path this skill names is relative to
> it. An artifact that already exists at another path is updated where it is.

So a scaffolded project — and a new project with no `AGENTS.md` at all — gets its corpus
under `docs/`. A project whose root `AGENTS.md` is its constitution keeps the root as its
corpus root, and an artifact it already has (a `docs/traceability.md`, a
`scripts/check-docs.sh`) is updated in place rather than duplicated at the new default.

## The project layout

One layout, two packagings. The corpus is `docs/` and the constitution is
`docs/AGENTS.md`; the root `AGENTS.md` is structural and names it. In a **single**
repository `docs/` is a directory. In an **aggregator**, `docs/` and one code directory
are git submodules. Corpus-internal paths are identical in both. The right-hand column
names the skill that writes each entry.

```text
<project>/
├── AGENTS.md                structural: names docs/AGENTS.md                    scaffold
├── README.md                aggregator only                                      scaffold
├── .claude/
│   ├── settings.json        the subagent model pin, only when one is given      scaffold
│   ├── agents/              worker.md, verifier.md, cascade-validator.md        scaffold
│   └── skills/              the project's own procedures                        not created
├── docs/                    the corpus root
│   ├── AGENTS.md            the constitution                                     constitution
│   ├── README.md            directory map and where to start                    scaffold
│   ├── standards/           README.md (index), ai-execution.md                  scaffold
│   │                        methodology.md                                       constitution
│   │                        VERIFICATION.md                                      readiness-audit
│   ├── architecture/
│   │   ├── decisions/       README.md (index)                                    scaffold
│   │   │                    adr-NNN-<slug>.md                                    adr
│   │   └── diagrams/        C4 diagrams and the naming registry                 c4
│   ├── specs/               README.md                                            scaffold
│   │                        .template/, <feature>/                               spec
│   ├── project/             prd.md, traceability.md                              prd, traceability
│   ├── ops/                 README.md, runbooks/.template/runbook.md            scaffold
│   ├── guides/              README.md, .template/guide.md                       scaffold
│   ├── scripts/ci/          check_docs.py, check-docs.sh, test_check_docs.py    doclint
│   ├── plans/               transient fix plans                                  readiness-audit
│   ├── reference/           reference docs and contracts                        not created
│   └── _loadouts/           per-audience reading lists, optional                not created
└── in each repository root  single: the project root; aggregator: the root, docs/ and the code directory
    ├── .gitignore                                                                scaffold
    ├── .githooks/           commit-msg, pre-commit; not at the aggregator root  scaffold
    └── .github/             pull_request_template.md; code repository only      scaffold
```

Scratch is a git-ignored `tmp/` at the project root; nothing creates it.

`/sdd-generators:scaffold` refuses to run where one of the generators' former default
locations still exists — a root constitution, a root `methodology.md`, `standards/`,
`specs/` or `architecture/`, a `docs/traceability.md`, a `scripts/check-docs.sh` — and
prints the `git mv` lines instead. It moves nothing itself; a project that prefers its
current layout simply does not scaffold, and the generators keep updating its artifacts
where they are. A move is printed only for a path that is recognisably the kit's own
artifact: a root `AGENTS.md` or one of those three directories that is something else is
named, no move is proposed, and the user decides — the root file gets a line naming
`docs/AGENTS.md`, an unrelated directory is passed as `--keep <path>`.

## A new project, step by step

The order, for a project that starts empty:

1. `/sdd-generators:scaffold` — the layout
2. `/sdd-generators:constitution` — the rules every other document obeys
3. `/sdd-generators:prd` — product intent
4. `/sdd-generators:adr` — once per architecture decision
5. `/sdd-generators:spec` — once per feature
6. `/sdd-generators:c4` — once at platform scope, then once per feature
7. `/sdd-generators:traceability` — who owns each requirement
8. `/sdd-generators:doclint` — the docs gate
9. `/sdd-generators:readiness-audit` — the READY verdict
10. `git config core.hooksPath .githooks` — the hooks start enforcing

The order follows authority: each step reads what the steps before it wrote and never
restates it. Every path below is written for the standard layout, where the corpus root
is `docs/`.

### 1. `scaffold` — the layout

- **When.** First, once per project, in a repository that already exists: run `git init`
  before it. For an aggregator, `docs/` and the code directory are already submodules.
  Where a `.git` is missing the script refuses and prints the `git init` or
  `git submodule add` line to run.
- **Asks.** Project root (an absolute path), project name, shape (`single` or
  `aggregator`), code directory (aggregator only, exactly one), tracker home (optional),
  subagent model id (optional, no default), agent effort (optional, no default), extra
  agent tools (optional). It then runs the script with `--check`, shows the plan and waits
  for a yes before writing.
- **Writes.** Every entry the layout drawing attributes to `scaffold`. It commits nothing.
- **Done when.** The run reports every target as `created` or `present-identical`, and the
  new files are reviewed and committed. The `ai-execution.md` standard it wrote is a draft
  with one slot left to fill, the role-to-tier mapping.
- **Next.** `/sdd-generators:constitution`. The root `AGENTS.md` already names
  `docs/AGENTS.md`, which does not exist until that step writes it.

### 2. `constitution` — the rules every other document obeys

- **When.** Right after the scaffold and before any other document. Once per project,
  amended deliberately afterwards.
- **Asks.** One opening question — does the project adopt the kit's standard defaults? On
  a yes every stage is a confirm-or-adjust of a proposed answer; on a no every stage is an
  open question. Then ten stages: project identity; method pillars; source-of-truth
  hierarchy; artifact taxonomy and competence, closing with where execution state lives;
  file-editing and tooling discipline; Git workflow; review process; operator decisions
  (optional, and never pre-filled); Definition of Done; the anti-fabrication clause.
- **Writes.** `docs/AGENTS.md` and `docs/standards/methodology.md`, and the methodology
  row in `docs/standards/README.md`.
- **Done when.** Both files exist; the authority hierarchy is a strict order with no ties;
  no fact is owned by two artifact types; the Definition of Done is a closed, checkable
  list; and neither file carries an architecture decision or a product requirement.
- **Next.** `/sdd-generators:prd`.

Run without a scaffold in a project that has no root `AGENTS.md`, this step still writes
`docs/AGENTS.md`, and nothing that is loaded on its own names that path. The skill says so
and gives the two remedies: run the scaffold, or add one line to a root `AGENTS.md` naming
`docs/AGENTS.md` as the constitution.

### 3. `prd` — product intent

- **When.** After the constitution, before any decision or spec: the PRD is what they
  cite for the problem, the goals and the targets.
- **Asks.** Eleven stages: context and overview; problem and opportunity; goals and
  success metrics; scope; functional requirements as behavior; non-functional targets;
  dependencies; risks and mitigation; acceptance criteria; tests and validation; candidate
  ADRs.
- **Writes.** `docs/project/prd.md`.
- **Done when.** Every goal has a metric and a target, scope names what is out as well as
  what is in, and the document closes with the list of candidate ADRs. It holds no
  architecture and no decision.
- **Next.** `/sdd-generators:adr`, once per candidate on that list.

### 4. `adr` — once per architecture decision

- **When.** Once for each candidate the PRD listed, and again whenever a later step stops
  on a decision nothing backs. One decision per record: two decisions are two runs.
- **Asks.** Seven stages: the decision in one sentence; context; decision drivers;
  considered options, at least two; decision and rationale; consequences and trade-offs;
  links and status.
- **Writes.** `docs/architecture/decisions/adr-NNN-<slug>.md`, numbered from the directory
  as it stands — contiguous, never skipped, never reused — and its row in
  `docs/architecture/decisions/README.md`.
- **Done when.** Every candidate has its record, each with a status, and the index lists
  every one of them.
- **Next.** `/sdd-generators:spec`.

### 5. `spec` — once per feature

- **When.** Once per feature, after the decisions that back it are recorded.
- **Asks.** It first scans the repository for existing documentation and confirms a short
  context map. Then eight stages in strict order: the feature (WHAT); acceptance criteria;
  functional requirements; backing decisions — `spec.md` is confirmed here; technical
  approach (HOW); contracts and data; test strategy — `plan.md` is confirmed here; tasks.
  It stops and asks for an ADR when the feature needs a decision that none backs.
- **Writes.** `docs/specs/<feature>/spec.md`, `plan.md` and `tasks.md`. Its first run in a
  project also writes the skeletons in `docs/specs/.template/`.
- **Done when.** The three files exist, each agreed before the next was written, and no
  required ADR is left open.
- **Next.** `/sdd-generators:c4`.

### 6. `c4` — structural diagrams

- **When.** Once at **platform** scope, as soon as the ADRs exist: it reads the ADRs and
  the architecture overview and needs no spec. Then once at **feature** scope for each
  feature that has its `spec.md` and `plan.md`. Platform goes first, so a feature diagram
  reuses the registry's names instead of coining its own.
- **Asks.** Nothing: it is not an interview. It takes arguments:
  `/sdd-generators:c4 [--scope=platform|feature] <source> [output-folder] [--registry=PATH] [--no-images]`.
- **Writes.** Platform: `platform-c1.puml`, `platform-c2.puml` and `naming-registry.md`
  under `docs/architecture/diagrams/`. Feature: `<feature>-c3.puml` and the
  `<feature>-c4.md` analysis under `docs/specs/<feature>/diagrams/`, plus
  `<feature>-c4.puml` only when the plan carries code-level detail. PNGs beside them,
  unless `--no-images` is passed or `plantuml` is absent.
- **Done when.** Its report lists the files it created, and at feature scope says whether
  C1 and C2 were skipped because the platform model was found — the expected outcome when
  platform ran first — or generated as a fallback.
- **Next.** `/sdd-generators:traceability`.

### 7. `traceability` — who owns each requirement

- **When.** Once the PRD and the specs it maps exist, and again in the same stage whenever
  a requirement, criterion or task mapping moves.
- **Asks.** No interview stages. It derives the mapping from the PRD, the specs and the
  constitution, presents the draft tables and confirms the gaps with the user before
  writing — an unowned requirement or criterion above all.
- **Writes.** `docs/project/traceability.md`, and registers the matrix in the
  constitution's artifact taxonomy.
- **Done when.** Every requirement, acceptance criterion and non-functional target of the
  PRD has an owning spec or task, or is named as deliberately unowned with where its owner
  is queued.
- **Next.** `/sdd-generators:doclint`.

### 8. `doclint` — the docs gate

- **When.** Once the corpus has its documents and git tracks them: the gate reads tracked
  files only and refuses to report "clean" on an empty set.
- **Asks.** No interview stages. It derives every parameter from the corpus, presents the
  configuration — each check with the rule that owns it — and confirms it before writing.
  A check with no owning rule is not emitted; it is raised as a gap.
- **Writes.** `check_docs.py`, `check-docs.sh` and `test_check_docs.py` under
  `docs/scripts/ci/`, and registers the gate where the project lists its gates.
- **Done when.** The gate exits 0 on the current corpus, and
  `python3 docs/scripts/ci/test_check_docs.py` passes with at least one defect fixture for
  every check that was emitted.
- **Next.** `/sdd-generators:readiness-audit`.

### 9. `readiness-audit` — the READY verdict

- **When.** Before the corpus, or a wave of several specs, is declared ready for
  implementation; after autonomous batch authoring; or on the user's order. A change to
  one document needs the docs gate and the amendment protocol, not an audit.
- **Asks.** No interview. It spawns at least four `docs-auditor` agents in parallel, one
  lens each, checks every finding at source, and presents the fix plan; executing the plan
  follows the project's own approval rules.
- **Writes.** On its first run `docs/standards/VERIFICATION.md` and its row in
  `docs/standards/README.md`. Then the fix plan, `docs/plans/plan-readiness-fixes.md`, a
  transient file dropped once its steps have landed, and the fixes themselves, one commit
  per step.
- **Done when.** A fresh `docs-auditor` that did not make the fixes returns `READY`. The
  fixing session's own judgment never closes the cycle.
- **Next.** Activate the hooks.

### 10. Activate the hooks

- **When.** Once per clone. Running it earlier, any time after the scaffold, does no harm:
  the `pre-commit` hook skips the docs gate until the gate exists. It closes the path
  because this is the point where both hooks have their rule to enforce: the methodology
  has fixed the commit-message convention, and `doclint` has written the gate.
- **Asks.** Nothing. The scaffold printed the exact line for each repository:
  `git -C <repository> config core.hooksPath .githooks`. A single repository has one; an
  aggregator has one for `docs/` and one for the code directory, and none for its root.
- **Writes.** One git configuration value per repository, and no file.
- **Done when.** `git config core.hooksPath` prints `.githooks` in each of them.
- **Next.** Implementation. The scaffold's closing output names two more things that are
  the project's to do: run `/fewer-permission-prompts` to build its permission allowlist,
  and author its own pre-push gate.

The `commit-msg` hook enforces the grammar the methodology's "Commit messages" rule owns.
Where the project chose a convention other than the one the hook checks, the hook is
changed to follow the methodology before it is activated.

## An existing project

An existing repository takes the same path, with a look before the first write.

### 1. Run `scaffold --check` first

`--check` writes nothing. It ends one of three ways:

- **A refusal for a missing `.git`**, with the `git init` or `git submodule add` line to
  run first.
- **A refusal from the legacy guard**, with the moves or the decisions below.
- **The plan**: each target as `would-create`, `present-identical` or `present-differs`.

### 2. Answer the legacy guard

The guard fires where a former default location of the generators still exists. For each
one that is recognisably the kit's artifact it prints the move to the standard layout:

| Former default | Standard location | Recognised as the kit's when |
|---|---|---|
| root `AGENTS.md` that does not name `docs/AGENTS.md` | `docs/AGENTS.md` | it carries at least two of the headings `constitution` writes |
| `methodology.md` | `docs/standards/methodology.md` | by name |
| `standards/` | `docs/standards/` | it holds `methodology.md` or `VERIFICATION.md` |
| `specs/` | `docs/specs/` | one of its directories holds `spec.md`, `plan.md` and `tasks.md` |
| `architecture/` | `docs/architecture/` | it holds a numbered ADR under `decisions/`, or `diagrams/naming-registry.md` |
| `docs/traceability.md` | `docs/project/traceability.md` | by name |
| `scripts/check-docs.sh` | `docs/scripts/ci/check-docs.sh` | by name |

There are three answers, and each is the user's:

- **Move.** Run the printed lines; the script runs none of them. In a single repository
  each is a `git mv`. In an aggregator a move that starts at the root crosses into the
  `docs/` repository, so it is a plain `mv` and both sides are committed. Where the
  destination already exists the line says so, and the two are merged by hand. The moves
  rewrite no reference: fix the paths that documents cite, and where the project has a
  docs gate run `/sdd-generators:doclint` again so the gate matches the new layout.
- **Keep.** A path at one of those locations that is *not* the kit's artifact — an
  OpenAPI `specs/`, an unrelated `architecture/` — is named, and no move is proposed. Pass
  it as `--keep <path>`, once per path, and the scaffold is created beside it. `--keep`
  takes any location of the table except its first row, the three files taken by name
  included. A root `AGENTS.md` that is not a constitution takes no `--keep`: it gets
  one line naming `docs/AGENTS.md` as the constitution. An agent running the skill never
  adds `--keep` on its own reading of a directory.
- **Decline.** Keep the current layout and do not scaffold. The generators keep updating
  every artifact where it is, with the repository root as the corpus root.

After a move or a keep, run `--check` again until it prints the plan.

### 3. Scaffold, and merge what differs

Run without `--check`. A `present-differs` file was left exactly as it was: the skill
offers the difference between it and what the scaffold would have written, and for a
`.gitignore` the script lists the missing lines. A merge happens only on the user's word
and by editing the file, never by running the script again, which cannot change it.

### 4. Run the chain where an artifact is missing

Walk the ten steps of the new-project path in the same order. Where the artifact already
exists, the step is skipped, or run to update the artifact in place; where it is missing,
the step is run as written. Three steps are worth running in any case:

- `/sdd-generators:spec` for the next feature. It scans the repository for the
  documentation that already exists and cites it instead of restating it.
- `/sdd-generators:doclint`. It derives the gate from the corpus as it stands, so it is
  what catches a reference the moves left dangling.
- `/sdd-generators:readiness-audit`. It is what decides, with evidence, whether the corpus
  as it was inherited is READY.

Then activate the hooks, as in step 10.

## Re-running is safe

- **`scaffold` never overwrites.** Every write is an exclusive create, so an existing path
  is never opened for writing. A second run with the same answers creates nothing and
  reports every target `present-identical`. A run with different answers leaves every
  existing file unchanged and reports as `present-differs` each one the new answers would
  have written differently.
- **`--check` is free.** It prints the plan and writes nothing, at any point.
- **A new answer is an edit, not a re-run.** To change what a scaffolded file says, edit
  it — it is the project's file. The scaffold only ever creates what is missing.
- **`scaffold` touches no git state.** It does not commit, push, create a remote, add a
  submodule, move a file or change configuration; it prints those commands.
- **The generators update, they do not duplicate.** An artifact that already exists is
  updated where it is, including one that sits outside the standard layout.
- **Numbers and first-run files are stable.** `adr` reads the directory before numbering
  and never reuses a number. `spec` writes `specs/.template/` and `readiness-audit` writes
  `VERIFICATION.md` only where they do not exist yet. An index row is added only when its
  index exists.
- **`c4` does not multiply the platform picture.** A feature run skips C1 and C2 when the
  platform model exists.
- **Gate findings keep their meaning.** The docs gate's check numbers are append-only: a
  dropped check leaves its number unused.

## The operator-decision section

**The operator-decision section this interview can write is read by another plugin.**
`/sdd-generators:constitution` has an operator-decisions stage that collects the whole
rule — what counts as one, the gate, the grade scale and the line, the categories
reserved whatever the grade, the record's fields, and where a record lands — and an
`AGENTS.md` template that renders it. This plugin writes that section and never reads it.
What applies and enforces it is `operator-decision-gate`, a separate install in this same
marketplace, and that plugin never writes the section: two authors for one fact is the
drift this kit exists to prevent. The stage is skippable and the interview talks nobody
out of skipping it — a project that declines gets no section, and a project that keeps it
without installing the gate has a rule that binds whoever reads it and nothing that
refuses a violation.

## Using a generator

Invoke the command, answer the interview one question at a time, and the tool emits the
document(s) in the standard format — and, on request, a JSON twin with English keys.

`/sdd-generators:spec` begins by **scanning the repository for existing documentation**
— PRD, ADRs, standards/methodology, reference and data-model docs, API/wire contracts,
C4/Mermaid diagrams, and sibling specs — then shows a short context map and confirms it
before the interview. It cites and references those authorities rather than restating
them, so you do not need to paste them in by hand.

Each interview generator is also a plain prompt: open its `skills/<name>/SKILL.md`, skip
the YAML frontmatter, and paste the body into any AI tool. **`scaffold` is the one skill
that is not a paste-able prompt**: it drives a script (`skills/scaffold/scaffold.py`) and
a template tree, and without them there is nothing to run. The script also runs on its
own — `python3 scaffold.py --help` — and `--check` prints the plan without writing.

## Agents

The plugin registers one subagent. It is the authority on what its own lenses mean — the
skills name a lens and never restate it, so there is one definition to keep true. It pins
its effort in its definition and does not pin a model, because what a fleet of agents
costs is the operator's call, not the plugin's.

- **`docs-auditor`** — the single-lens, context-isolated corpus auditor that
  `/sdd-generators:readiness-audit` spawns N ≥ 4 times in parallel, and again as the
  fresh-eyes re-verifier.

The three role agents — `worker`, `verifier`, `cascade-validator` — are **not** plugin
agents. `/sdd-generators:scaffold` generates them into the project's own
`.claude/agents/`, where they carry the project's name, path and rules, resolve by their
plain names, and are the project's to edit from then on.

### How a project uses the role agents

The session a person drives is the **coordinating session**. It briefs the agents, reviews
between spawns and is never a spawned agent itself. It spawns each role by its plain name:

| Agent | Spawn it for | It returns |
|---|---|---|
| `worker` | work that produces: one `tasks.md` task, a correction after review, authoring, a grounding pass | the deliverable, as its final text |
| `verifier` | work that checks: a receipt check, a review finder, a refute check, a judge. Brief it with the claim, not the argument | `UPHELD`, `REFUTED` or `UPHELD-WITH-CORRECTIONS`, with the evidence |
| `cascade-validator` | stage 2 of the review before merge: ruling on the stage-1 findings document, not on the diff | each finding `CONFIRMED`, `OVER-FLAGGED` or `WRONG` against the corpus, what was missed, and which findings to act on |

- **Executing a feature.** One `worker` spawn executes exactly one `tasks.md` task: one
  checkbox, one red-green-refactor cycle, one commit. Its pull request, or its commit body
  where there is no pull request, carries the completion receipt — deviations, gates run,
  introduced identifiers — which is also what the scaffolded pull-request template asks
  for.
- **Reviewing before merge.** Under the kit's default review rule, stage 1 is a review of
  the diff; the built-in `/code-review` does it. Stage 2 is `cascade-validator` on that
  review's findings document. The coordinating session then records which findings it
  accepts. A substantive correction is a fresh `worker` spawn that receives the accepted
  findings verbatim.
- **Checking a claim.** A recommendation, a finding or a fix goes to `verifier`, which
  checks cause, remedy, side effects and conflict with decided text at source, and
  defaults to `REFUTED` when uncertain.

The scaffolded `docs/standards/ai-execution.md` owns these roles, the executor contract,
the resume protocol and the failure ladder; it is a draft until its role-to-tier mapping
is filled in. It also says where the two values live and states neither: the **model** is
the subagent model pin in `.claude/settings.json` when one was given, the harness default
otherwise; the **effort** is the `effort` field of the agent definition, left out when
none was given. Each definition carries one shared rules block, including the rule to read
`docs/AGENTS.md` before changing or judging anything under `docs/`.

## What this plugin deliberately does not do

Every component costs context tokens in **every** session, whether or not it fires, so a
component only survives here when Claude Code ships nothing that does its job. These jobs
were removed on purpose — use the built-in instead:

- **Review a diff before it merges** → `/code-review` (`low`…`max`), or `/code-review ultra`
  for a multi-agent cloud review of a branch or PR. **Security review** → `/security-review`.
- **Validate a review's findings against the design corpus** (ADRs, standards, specs) → no
  built-in does this, and no plugin agent does either. It is project policy, so it runs as
  the project's own `cascade-validator` in `.claude/agents/`; `/sdd-generators:scaffold`
  writes the starting copy.
- **Execute tasks as orchestrated multi-agent work** → the Workflow tool (phases,
  `pipeline()`, `parallel()`, resume) and the Agent tool for a single task.
- **Author Mermaid behavior diagrams** → Claude writes Mermaid from a spec unaided;
  Artifacts render it natively, and the built-in `artifact-diagramming` skill covers when a
  diagram earns its place.
- **Scope and run deep research** → the built-in `deep-research` skill.

TDD rules, review conventions and model assignments stay *project* policy. The plugin
ships none of them as live configuration: `/sdd-generators:constitution` writes the
project's `AGENTS.md` and `methodology.md`, and `/sdd-generators:scaffold` writes the
project's own starting copies of what executes that policy — the three agent definitions,
the `ai-execution.md` standard, and the subagent model pin only when a model is given. No
template states a model or an effort value, and once written the copies belong to the
project.
