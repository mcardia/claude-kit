# sdd-generators

Generators that bootstrap the organization, the governance and the design documents of a
**Spec-Driven Development (SDD)** project. One of them scaffolds the project layout; the
others each run a focused, one-question-at-a-time interview and emit ready-to-use
Markdown (and, on request, a JSON twin with English keys).

They encode one core discipline — **one authority per fact**: every concrete fact is
*defined* in exactly one document; every other mention is a reference or a clearly
subordinate illustration.

## Commands

Each skill is invoked explicitly (it never auto-triggers). A typical project runs them
roughly in this order.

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
