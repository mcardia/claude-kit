---
description: "Runs the SDD readiness-audit cycle: independent multi-lens audit agents over the corpus, cross-verification at source, an executable fix plan, and a fresh-eyes re-verification that alone declares READY. Installs standards/VERIFICATION.md under the corpus root on first run."
disable-model-invocation: true
---

# Orchestrator: SDD readiness audit

# Objective

Decide, with evidence, whether a documentation corpus is **READY** for implementation — and, when it is not, drive it there. This skill orchestrates the cycle; the auditing itself is done by independent `docs-auditor` subagents (registered by this plugin).

READY means: internally consistent (no document contradicts another), complete (nothing mandated is owned by nothing), and current (no stale claims). It also means no agent-judgment call stands in for a check a script could make (harness), and no more complexity than the corpus's current scope needs (over-engineering) — verified by an agent that did not make the fixes.

## Location

**Corpus root** — the directory that holds the project constitution. It is the repository root when the root `AGENTS.md` is itself the constitution (it does not name `docs/AGENTS.md`); otherwise it is `docs/`. Every path this skill names is relative to it. An artifact that already exists at another path is updated where it is.

This skill writes `standards/VERIFICATION.md` on its first run and its fix plans under `plans/`.

## When to run

- Before declaring a corpus (or a multi-spec authoring wave) READY for implementation.
- After autonomous batch authoring — batch authoring is the known drift generator.
- On user order.

Single-document changes need the docs lint and the amendment protocol, not an audit.

## The cycle (follow in order)

### 1. Install the standard (first run only)

If `standards/VERIFICATION.md` (or the project's equivalent) does not exist, author it from the principles below, adapted to the project's paths, and register it in the constitution's taxonomy. When `standards/README.md` exists, add the VERIFICATION row to its index table in the same pass. The principles:

- Verify at source, never trust the report — findings need `file:line` evidence.
- Independent agents, no shared session context.
- Different lenses beat more of the same lens.
- Findings become an executable fix plan, not ad-hoc edits.
- Fresh eyes re-verify; only the re-verification verdict declares READY.
- Recurring finding classes graduate into the docs lint (`/sdd-generators:doclint`).

### 2. Audit

Spawn **N ≥ 4 independent `docs-auditor` agents in parallel**, one per lens: **consistency**, **completeness**, **harness**, **over-engineering**, plus any additional lens the surface warrants (security, terminology, test-coverage). The `docs-auditor` agent definition is the single authority on those four lenses — name the lens in the brief and do not restate it here. An **additional** lens has no definition in the agent, so a brief that asks for one must define it verbatim.

Each brief names the lens, the scope, and the corpus root — nothing of the session's own beliefs. Each lens's findings are self-contained, with no assumptions about another lens's results, and no lens invades another's scope. The orchestrating session reads no agent's output until the full batch returns, so step 3's cross-verification isn't anchored by whichever brief lands first.

### 3. Cross-verify

For every finding, check the evidence at source yourself (read/grep). Classify: **accepted** (blocker / major / minor) or **rejected** (with recorded reason). Never relay a finding you did not confirm.

### 4. Plan

Consolidate accepted findings into `plans/plan-readiness-fixes.md` (or the project's plan location) — a transient file, dropped once its steps have landed: validated findings with evidence first, then ordered execution steps, one commit per step, documentation-only where possible. Present to the user; execution follows the project's approval rules.

### 5. Execute

Per step, one commit each. Steps that change specs trigger the project's amendment protocol duties (diagram regeneration, traceability sync, docs lint) in the same stage.

### 6. Re-verify and declare

Spawn a fresh `docs-auditor` (re-verification lens) with only the fix list: verify each fix at source and scan for regressions the fixes introduced. Defects loop back to step 4. Its READY verdict — never the fixing session's own judgment — closes the cycle.

## Rules

- The orchestrating session never audits its own authored fixes as the final word.
- Historical records (fix plans, audit reports) are excluded from staleness checks — they legitimately quote old defects.
- English only; never estimate effort.
