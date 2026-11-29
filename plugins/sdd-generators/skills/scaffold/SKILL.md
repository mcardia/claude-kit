---
description: "Scaffolds the kit's standard project organization into a new or existing repository: the structural root AGENTS.md, the docs/ corpus tree with its indexes, the ai-execution standard, the runbook and guide skeletons, the worker, verifier and cascade-validator agent definitions, the subagent model pin, git hooks and the PR template. Never overwrites a file that exists; then names the generators that fill the rest."
disable-model-invocation: true
---

# Scaffold: the standard project organization

# Objective

Give a repository the organization every other generator of this plugin assumes: one
design corpus under `docs/`, a structural `AGENTS.md` at the root that names the
constitution, the indexes the generators add their rows to, the three agent definitions
the project's review and execution run as, and the hooks that keep a commit honest.

The work is done by a script, not by you: `${CLAUDE_SKILL_DIR}/scaffold.py`. It creates
what is missing and **never opens an existing path for writing**. Your part is to collect
the answers, show the plan, run it, and handle the files it left alone.

This is the one skill of the plugin that is not a paste-able prompt: without the script
and its template tree there is nothing to run.

## What the layout is

The layout is documented once, in the plugin's `USAGE.md` ("The project layout"). Do not
restate it from memory: `--check` prints the exact file set for the shape and answers
you give it, and that output is what you show the user.

Two packagings of the same layout:

- **`single`** — one repository. The corpus is the `docs/` directory; the code is
  everything else.
- **`aggregator`** — the root repository carries `docs/` and **one** code directory as
  git submodules. Each is a repository of its own, with its own `.gitignore` and hooks.

Corpus-internal paths are identical in both.

## Inputs (ask one at a time)

1. **Project root** — the absolute path of the repository. Default: the current
   project directory.
2. **Project name** — as it should read in headings.
3. **Shape** — `single` or `aggregator`. Propose `aggregator` when the root has a
   `.gitmodules`, `single` otherwise; the user decides.
4. **Code directory** — aggregator only, exactly one directory name (for example the
   submodule that holds the code). A project with several code repositories picks the
   main one and adds the others' files by hand.
5. **Tracker home** — optional: where issues and tickets live, as a short phrase. Left
   empty, the line is omitted.
6. **Subagent model id** — optional, **no default**. When given, the script writes the
   subagent model pin into `.claude/settings.json`. Declined means no settings file is
   written and spawned agents run on the harness default. Never suggest a model id of
   your own; if the user wants a current one, verify it before proposing it.
7. **Agent effort** — optional, **no default**. When given, it becomes the `effort`
   field of the three agent definitions; declined, the field is left out.
8. **Extra agent tools** — optional, comma-separated tool names appended to the agents'
   base tool list (for example a project's read-only database tool).

## Interface

```text
python3 "${CLAUDE_SKILL_DIR}/scaffold.py" -r <absolute root> -s single|aggregator -p <name>
        [-c <code dir>] [-t <tracker>] [-m <model id>] [-e <effort>] [-T <tool,tool>]
        [-k <legacy location>]... [-n]
```

Long forms: `--root`, `--shape`, `--project`, `--code-dir`, `--tracker`, `--model`,
`--effort`, `--extra-tools`, `--keep`, `--check`.

## Flow (follow in order)

1. Collect the inputs.
2. Run the script with **`--check`**. It writes nothing and prints, per target,
   `would-create`, `present-identical` or `present-differs`.
3. Show that plan to the user and get a yes before going on.
4. Run it again without `--check`. Each target is reported `created`,
   `present-identical` or `present-differs`.
5. For each `present-differs` file: it was left exactly as it was. Offer the user the
   difference between it and what the scaffold would have written (for a `.gitignore`
   the script already lists the missing lines). **Merge only on the user's word, and
   only with the Edit tool** — never by re-running the script, which cannot change it.
6. Relay the next steps the script printed.

## When the script refuses

It refuses before any write, and says why. Relay the message and its commands; do not
work around it.

- **A repository root carries no `.git`.** In an aggregator, scaffolding into a plain
  `docs/` directory would make the later `git submodule add` fail on a non-empty path.
  The script prints the `git init` or `git submodule add` lines to run first.
- **A legacy location exists** — a place a generator of this plugin used to default to:
  a root `AGENTS.md` that is itself the constitution, a root `methodology.md`,
  `standards/`, `specs/` or `architecture/`, a `docs/traceability.md`, a
  `scripts/check-docs.sh`. Scaffolding beside one would open a second tree for the same
  artifact. The script prints the `git mv` lines; the user runs them, or keeps the
  project on its current layout — the generators update an artifact where it already is.
- **One of those paths is in use by something else** — a root `AGENTS.md` that is not a
  constitution, or a `standards/`, `specs/` or `architecture/` directory that holds none
  of the files a generator writes. The script names the path, prints **no** move for it
  and asks for a decision. Put that decision to the user and do not make it for them. A
  root `AGENTS.md` that is not the constitution gets a line naming `docs/AGENTS.md`
  (with the Edit tool, on the user's word); an unrelated directory is passed as
  `--keep <path>`, once per path, and the scaffold is then created beside it. Never add
  `--keep` on your own reading of the directory.
- **A target would resolve outside the root**, or a placeholder does not resolve.

## What this skill never does

It does not commit, push, create a remote, run `git submodule add`, run `git mv`, or
change git configuration — it prints those commands and the user runs them. It does not
write a permission allowlist: `/fewer-permission-prompts` builds one from real use.

## After it

The scaffold is the skeleton; the generators fill it, in this order:
`/sdd-generators:constitution`, `/sdd-generators:prd`, `/sdd-generators:adr`,
`/sdd-generators:spec`, `/sdd-generators:c4`, `/sdd-generators:traceability`, `/sdd-generators:doclint`,
`/sdd-generators:readiness-audit`. The `ai-execution.md` standard it wrote is a
**draft** with one slot to fill — the role-to-tier mapping.

## Style

- English only. Never estimate effort.
- Report what the script printed; do not paraphrase a refusal into something softer.
