# mcardia-claude-kit

A personal **Claude Code marketplace** of design and architecture tooling. It ships four
plugins:

- **`sdd-generators`** — a scaffold for the standard project organization, and
  interview-style generators that bootstrap the governance and design documents of any
  **Spec-Driven Development (SDD)** project.
- **`operator-decision-gate`** — applies and enforces a project's own rule about which
  decisions are the operator's, and refuses a handover that arrives without its record.
- **`autonomy-grant-gate`** — refuses a turn that ends without declaring its own state,
  while a continuous autonomy grant is active.
- **`dependency-auditor`** — a read-only audit of a project's direct dependencies.

The generators encode one core discipline — **one authority per fact**: every concrete
fact is *defined* in exactly one document; every other mention is a reference or a
clearly subordinate illustration. That is what keeps a document set from drifting apart
as it grows.

## Install (marketplace)

```sh
/plugin marketplace add mcardia/mcardia-claude-kit
/plugin install sdd-generators@mcardia-claude-kit
/plugin install operator-decision-gate@mcardia-claude-kit
/plugin install autonomy-grant-gate@mcardia-claude-kit
/plugin install dependency-auditor@mcardia-claude-kit
```

Each plugin installs on its own; take the ones you want. Installing one makes its
commands available to you across **all** your projects.

Updating an existing machine is a different sequence, because `update` never adds a
plugin the machine does not already have — follow
[Update (end user)](AGENTS.md#update-end-user), which is the only place that path is
written down.

## Commands

### sdd-generators

`scaffold` lays out the project; each of the other generators runs a focused,
one-question-at-a-time interview and emits ready-to-use Markdown (and, on request, a JSON
twin with English keys). A project runs them in this order.
[plugins/sdd-generators/USAGE.md](plugins/sdd-generators/USAGE.md) is the step-by-step
guide, for a new project and for an existing one, and
[plugins/sdd-generators/CHANGELOG.md](plugins/sdd-generators/CHANGELOG.md) records what
each release changed, why, and to what benefit.

| Command | Produces | Role |
|---|---|---|
| `/sdd-generators:scaffold` | the project layout: root `AGENTS.md`, the `docs/` tree and its indexes, `.claude/agents/`, git hooks, PR template | the standard organization every other generator assumes; creates what is missing and never overwrites |
| `/sdd-generators:constitution` | `AGENTS.md` + `standards/methodology.md` | method pillars, source-of-truth hierarchy, artifact taxonomy (the anti-drift core), and the optional operator-decision section |
| `/sdd-generators:prd` | `project/prd.md` | problem, goals + metrics, scope, behavior, non-functional targets |
| `/sdd-generators:adr` | one `architecture/decisions/adr-NNN-<slug>.md` | a single architecture decision: context, options, decision, trade-offs |
| `/sdd-generators:spec` | `specs/<feature>/{spec,plan,tasks}.md` | per-feature WHAT → HOW → tasks |
| `/sdd-generators:c4` | C4 PlantUML diagrams | canonical C1+C2 and the naming registry at platform scope; C3 per feature |
| `/sdd-generators:traceability` | `project/traceability.md` | requirement/criterion/target → owning spec/task |
| `/sdd-generators:doclint` | `scripts/ci/check_docs.py` + its `check-docs.sh` alias and suite | project-tailored docs gate in Python: dead references, stale markers, name drift, coverage, index completeness, ADR numbering, atemporality |
| `/sdd-generators:readiness-audit` | audit verdict + fix plan | multi-lens agent audit → cross-verified fix plan → fresh-eyes re-verification |

The generators' paths are relative to the **corpus root** — `docs/` in the standard
layout — and an artifact that already exists elsewhere is updated where it is. The whole
layout, and which skill writes each part of it, is drawn once, in
[The project layout](plugins/sdd-generators/USAGE.md#the-project-layout).

Authority flows top-down: **ADRs > standards > reference docs > running system**. Specs
derive from ADRs and never override them.

### What `sdd-generators` deliberately does not do

Every component costs context tokens in **every** session, whether or not it fires. So a
component only survives here when Claude Code ships nothing that does its job. These jobs
were removed from the plugin because a built-in already does them — use the built-in:

| Job | Use this built-in instead | Removed from the plugin |
|---|---|---|
| Review a diff before it merges | `/code-review` (`low`…`max`), `/code-review ultra` for a multi-agent cloud review of a branch or PR | `cascade-reviewer` |
| Validate a review's findings against the design corpus (ADRs, standards, specs) | **No built-in does this**, and no plugin agent does either — it is a project-policy step, so it runs as the consuming project's own `cascade-validator` in `.claude/agents/`, whose starting copy `/sdd-generators:scaffold` writes. `/code-review`'s verify pass is a different axis: it rules a finding `CONFIRMED`/`PLAUSIBLE` against the *code*, not against the corpus | `cascade-validator` (as a plugin agent) |
| Security review of pending changes | `/security-review` | — |
| Author Mermaid behavior diagrams (sequence, state, flowchart, class, ER) | Claude writes Mermaid from a spec unaided; Artifacts render ` ```mermaid ` fences natively, and the built-in `artifact-diagramming` skill covers when a diagram earns its place | `mermaid`, `mermaid-diagram-generator` |
| Scope and run deep research | the built-in `deep-research` skill — it asks its own clarifying questions, fans out searches, adversarially verifies claims, and synthesizes a cited report | `research-briefing`, `research-document` |

General task execution as orchestrated multi-agent work was removed too (`sdd-executor`):
the **Workflow** tool covers it, and this plugin registers no workflow of its own.

Two further reductions were internal rather than delegated to a built-in: the
`c4-diagram-generator` agent was folded into the `/sdd-generators:c4` skill, and the lens
definitions duplicated in `readiness-audit` now live only in the `docs-auditor` agent —
one authority per fact, applied to the plugin itself.

What remains is the part no built-in covers: the **SDD corpus discipline** — a standard
project layout, a constitution that fixes the source-of-truth hierarchy, the document
generators that obey it, a traceability matrix, a generated docs gate, and a multi-lens
adversarial readiness audit. TDD rules, review conventions and model assignments stay
*project* policy, and the plugin ships none of them as live configuration:
`/sdd-generators:constitution` writes the project's `AGENTS.md` and `methodology.md`, and
`/sdd-generators:scaffold` writes the project's own starting copies of what executes that
policy — the `worker`, `verifier` and `cascade-validator` agent definitions, the
`ai-execution.md` standard, and the subagent model pin only when a model is given. No
template states a model or an effort value, and once written the copies belong to the
project.

### operator-decision-gate

| Command | Produces | Role |
|---|---|---|
| `/operator-decision-gate:od` | an operator-decision record | applies the project's **own** operator-decision rule: verify cause and remedy at source → adversarial panel → grade → execute it or hand it over, as one fixed record either way |

It also ships a saved workflow (`od-gate`, the `4N + 1` adversarial panel, plus a refuter and a judge for each record above the line or claiming a reserved category) and two hooks
that refuse a handover missing its record — on a tracker write, and at the end of a turn.

**A project adopts the discipline by having the section in its constitution, and by
nothing else.** Every component reads the rule out of that section on every run, and the
plugin refuses nothing in a project that has none — no flag, no settings entry, no second
file to drift. This plugin never authors the section: the interview that does is
`/sdd-generators:constitution`, a separate install, whose operator-decisions stage is
skippable — decline it and this plugin stays inert, which is a supported answer rather
than a gap. A section written by hand works identically. See
[plugins/operator-decision-gate/USAGE.md](plugins/operator-decision-gate/USAGE.md).

### autonomy-grant-gate

No command, no agent, no skill: one `Stop` hook. A turn ends when the assistant stops
calling tools, so under a continuous autonomy grant — the operator said "continue
autonomously" and went away — naming the next step and stopping IS stopping. The hook
refuses a turn that ends without one line saying `IN FLIGHT: <what will re-invoke me>` or
`STOPPED: <queue empty | red gate | operator decision | question>`, and only while such a
grant is active in the session's transcript.

It checks the **form**, not whether stopping was right: three mechanical predicates were
measured over 45 transcripts and 2,358 turn-ends, and none of them fired on the stops
that actually cost time. Unlike the gate above it **ships a default vocabulary**, because
a grant is a conversational act and no corpus section declares it — a deliberate
departure, with an optional `.claude/autonomy-grant.json` override and a calibration
script that self-checks before printing a project's own numbers. See
[plugins/autonomy-grant-gate/USAGE.md](plugins/autonomy-grant-gate/USAGE.md).

### dependency-auditor

```sh
/dependency-auditor:dependency-audit [--project-folder=PATH] [--output-folder=PATH] [--ignore-folders=a,b,c]
```

A read-only report on outdated, vulnerable, deprecated, unmaintained, or license-risky
**direct** dependencies. Severity thresholds mirror a strict dependency-currency policy
(security advisory ≥ moderate or any available patch → immediate; minor/major older
than 30 days → due; no activity for over a year → stale). See
[plugins/dependency-auditor/USAGE.md](plugins/dependency-auditor/USAGE.md).

## Sharing with a project or team

A consuming project can declare this marketplace in its own `.claude/settings.json` so
that teammates are prompted to install it when they trust the workspace:

```json
{
  "extraKnownMarketplaces": {
    "mcardia-claude-kit": { "source": { "source": "github", "repo": "mcardia/mcardia-claude-kit" } }
  },
  "enabledPlugins": {
    "sdd-generators@mcardia-claude-kit": true,
    "operator-decision-gate@mcardia-claude-kit": true,
    "autonomy-grant-gate@mcardia-claude-kit": true,
    "dependency-auditor@mcardia-claude-kit": true
  }
}
```

## Where customizations can live (scopes)

| Scope | Location | Who gets it |
|---|---|---|
| Project | `<repo>/.claude/` | only sessions opened inside that repo |
| User | `~/.claude/` | all of your projects, your machine only |
| Plugin / marketplace | this kit, once installed | global for you, versioned, namespaced, shareable |

Paste-the-prompt still works: open a skill's `plugins/<plugin>/skills/<name>/SKILL.md`,
skip the YAML frontmatter, and paste the body into any AI tool. The one exception is
`/sdd-generators:scaffold`, which drives a script and a template tree.

## Credits

The plugin/marketplace packaging and the `dependency-auditor` were inspired by the
[Full Cycle Claude Marketplace](https://github.com/devfullcycle/claude-mkt-place) by
Wesley Willians / Full Cycle. The marketplace structure and the dependency-audit
workflow are adapted from that project; the SDD generators themselves are original to
this repository. (The upstream repository carried no license at the time of writing, so
the `dependency-auditor` was reimplemented from scratch rather than copied.)

## License

MIT — see [LICENSE](LICENSE).
