---
description: "Generates a project-tailored docs gate in Python under the corpus root (scripts/ci/check_docs.py, its check-docs.sh alias and its fixture suite): dead cross-references, stale markers, canonical-name drift, policy violations, traceability coverage, diagram integrity, index completeness, ADR numbering, atemporality. The mechanized regression guard for the SDD corpus."
disable-model-invocation: true
---

# Generator: SDD docs gate (`scripts/ci/check_docs.py`)

# Objective

Author a **project-tailored docs gate** for the SDD documentation corpus and wire it into the project's gates. The gate mechanizes the finding classes that documentation audits repeatedly surface, so agents and humans stop paying for them. Each check has a **number**, and numbers are **append-only**: a check that is dropped leaves its number unused, so a finding printed last month still names the same check today.

1. **Dead path references** — corpus paths cited in docs that do not exist (with an allowlist for artifacts that tasks author later).
2. **Stale markers** — phrases that betray an unsynced document ("to be authored", "once authored", "future dedicated spec", project-specific ones).
3. **Canonical-name drift** — module/crate/package names outside the project's canonical map (the single worst drift class in autonomous batch authoring).
4. **Policy violations** — terms the project's decisions forbid outside exclusion phrasing (e.g., a banned platform, a superseded technology).
5. **Decision-range citations** — references to ADR numbers beyond the authored set.
6. **Traceability coverage** — every requirement ID from the PRD and every spec directory appears in the traceability matrix (if the project has one — see `/sdd-generators:traceability`).
7. **Diagram integrity** — balanced Mermaid fences; exactly one `@startuml`/`@enduml` pair per PlantUML file; deep syntax check when a free/OSS `plantuml` binary is available (skip with a note otherwise).
8. **Index completeness** — every document of a directory that keeps an index has its row in that directory's `README.md`. Files under a `.template/` directory are exempt: a skeleton is not a document.
9. **ADR numbering** — the decision records are numbered contiguously from 001: no gap, no number used twice.
10. **Atemporality** — no `date:` key in a document's frontmatter, no revision-dating prose (a phrase such as "as of", "last revised" or "verified on" followed by a date), no pass or amendment marker in a document body. A timestamp inside example content is content, not dating: the check skips every fenced code block, and a dating phrase that is not followed by a date ("verified on both architectures") is prose.

**Every check cites its owning rule** — the constitution section, the standard, or the README the constitution delegates to, that states what the check enforces — in a comment on the check and in Phase 0's summary. A gate owns no fact: it enforces the facts the artifacts define. A check with no owning rule is **not emitted**; raise it to the user as a gap (state the rule first, or do without the check).

## Location

**Corpus root** — the directory that holds the project constitution. It is the repository root when the root `AGENTS.md` is itself the constitution (it does not name `docs/AGENTS.md`); otherwise it is `docs/`. Every path this skill names is relative to it. An artifact that already exists at another path is updated where it is.

This skill writes three files under `scripts/ci/`:

- `scripts/ci/check_docs.py` — the gate: Python, standard library only, one in-memory pass over the corpus.
- `scripts/ci/check-docs.sh` — the entry point hooks and CI call: an alias that execs the Python file and holds no logic.
- `scripts/ci/test_check_docs.py` — the gate's own suite: one fixture per check.

## Competence boundary

The gate checks **mechanical** consistency only. Semantic contradictions, unowned mandates, and wrong attributions belong to the readiness audit (`/sdd-generators:readiness-audit`); do not try to encode them as pattern matches. The gate is the always-on subset; the audit is the periodic deep pass.

## Phase 0 — Derive the project facts (do this first, from the corpus)

Scan the corpus and derive every parameter from what actually exists — never invent:

- **Constitution / methodology** (`AGENTS.md`, `standards/methodology.md`, `standards/`): the canonical-name authority (module/crate map, naming registry), the editing rules, any platform/technology policies (e.g., "Wayland-only", "no ORM") whose violation the gate should catch, and where gates are registered.
- **The owning rule of each check**: for each of the ten classes, the section that states it. Drop a class the corpus has no substrate or no rule for, and keep its number unused.
- **Corpus layout**: the top-level directories, which files are transient or historical records to exclude (fix plans under `plans/`, scratch dirs), diagram directories (Mermaid, PlantUML).
- **Indexes**: which directories keep an index `README.md` (typically `standards/`, `architecture/decisions/`, `ops/` for its runbooks, `guides/`), and what each must list.
- **Planned artifacts**: reference docs and scripts that specs/tasks cite but that implementation tasks author later — these seed the allowlist, each with a comment naming the authoring task. If a whole directory is planned (e.g., `reference/`), the blanket exemption must **expire automatically once the directory exists** — from then on only explicit allowlist entries pass.
- **Requirement IDs**: the PRD's ID scheme (e.g., `FR-\d{3}`) — derive the coverage list from the PRD at runtime, never hardcode it.
- **Traceability matrix path** (if present).

Present the derived configuration as a short summary — each check with its owning rule — and confirm it with the user before writing the files.

## Script requirements (hard rules)

- **Python, standard library only.** No shell parsing: `check-docs.sh` is two lines that exec the Python file. All tooling free and OSS; the optional `plantuml` binary is the one external tool, and its absence is a note, never a failure.
- **Scope is the corpus root, derived from the script's own path** — two levels above `scripts/ci/` — and never the git toplevel: when the corpus is `docs/` inside a larger repository, the toplevel is the wrong root. The file set is that directory **intersected with `git ls-files`**, minus the exclusions derived in Phase 0; an untracked file is not the gate's business.
- **One in-memory pass**: read each tracked document once into memory, then run every check over that structure. No per-check re-reading, no subprocess per file.
- Bail out with a clear message (exit 1) when no tracked document is found — never report "clean" on an empty set.
- Exit 0 clean / exit 1 with findings printed as `<file>:<line>: [<check number>] <message>`, sorted, paths relative to the corpus root.
- Each check is one function that takes the loaded corpus and yields findings; a comment on it names the check number, what it guards and its owning rule. Each allowlist entry carries a comment naming the task that will retire it.
- Case-insensitive matching for exclusion-phrase allowlists (sentence-initial capitals are legitimate).
- `test_check_docs.py` builds a throwaway git repository per fixture: one **clean** corpus that must exit 0, and for **each check** at least one corpus carrying exactly that defect, asserting exit 1 and that check's number in the output. A check without a failing fixture is not proven to work. Each false positive a check is refined against becomes an **allowed** fixture that must exit 0, so the refinement cannot be undone unnoticed.

## Verification (mandatory before finishing)

1. **Dogfood**: the gate must exit 0 on the current corpus. Every finding it raises is either a real defect (fix it with the user or record it) or a false positive (refine the check — never weaken it into uselessness).
2. **The suite**: `python3 scripts/ci/test_check_docs.py` passes, with at least one defect fixture per emitted check.
3. `python3 -m py_compile scripts/ci/check_docs.py` and `bash -n scripts/ci/check-docs.sh`.

## Wiring

- **The pre-commit hook.** The `.githooks/pre-commit` that `/sdd-generators:scaffold` writes already runs `check-docs.sh` when it finds it — at `scripts/ci/` or at `docs/scripts/ci/` of the repository — so in a scaffolded project the gate is wired the moment the file exists and `git config core.hooksPath .githooks` has been run. In a project without that hook, register the gate in its own pre-commit hook or CI.
- Register the gate where the project lists its gates (the methodology or a CI/standards doc).
- If the constitution has an amendment/change protocol, add the gate to it ("run before committing any documentation change"). If the project uses `/sdd-generators:traceability`, point check 6 at the matrix.
- The constitution's taxonomy should say that tooling under `scripts/` owns no fact. If it is silent, raise that to the user rather than registering the script as an artifact.

## Reference template

Use this structure as the starting point, replacing the `<derived: …>` slots with Phase 0 facts and deleting the checks the project has no substrate or no owning rule for (their numbers stay unused).

`scripts/ci/check_docs.py`:

```python
#!/usr/bin/env python3
"""Docs gate for the <derived: project> corpus. Registered in <derived: where gates are listed>.

Exit 0: clean. Exit 1: findings, as <file>:<line>: [<check>] <message>.
Check numbers are append-only: a retired check leaves its number unused.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys

# The corpus root is where this script lives, two levels above scripts/ci/ —
# never the git toplevel, which is the wrong root when the corpus is docs/.
CORPUS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

DOC_SUFFIXES = (".md", ".puml", ".mmd")
EXCLUDED = ("plans/",)                     # <derived: transient and historical paths>
TOP_LEVEL = ("standards", "architecture", "specs", "project", "ops", "guides")  # <derived>

# 1. Planned artifacts: cited now, authored later. path -> the task that retires the entry.
PLANNED = {}                               # <derived: {"reference/data-model.md": "specs/<slug> task 3"}>
PLANNED_DIRS = ()                          # <derived: ("reference/",)> — expires once the directory exists

# 2. Stale markers.
STALE = re.compile(r"once authored|to be authored|future dedicated spec", re.I)  # <derived: project-specific>

# 8. Index README -> the directory whose documents it must list.
INDEXES = {                                # <derived>
    "standards/README.md": "standards/",
    "architecture/decisions/README.md": "architecture/decisions/",
}

ADR_FILE = re.compile(r"architecture/decisions/adr-(\d+)-[a-z0-9-]+\.md$")
ADR_CITED = re.compile(r"\bADR-(\d+)\b")
FENCE = "`" * 3

# 10. Dating, as the owning rule names it: a `date:` key in the frontmatter, and
# a revision-dating phrase followed by a date. The phrase alone is prose.
DATE_KEY = re.compile(r"date\s*:", re.I)
MONTH = (r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?"
         r"|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.?")
A_DATE = (r"(?:\d{4}-\d{2}(?:-\d{2})?|\d{1,2}[/.]\d{1,2}[/.]\d{2,4}"
          rf"|(?:\d{{1,2}}\s+)?{MONTH},?\s+\d|(?:19|20)\d{{2}}\b)")
DATED = re.compile(r"\b(?:as of|last (?:revised|updated|reviewed)"
                   r"|(?:verified|revised|updated|amended) on)[\s:]+" + A_DATE, re.I)
FENCE_LINE = re.compile(r" {0,3}(`{3,}|~{3,})(.*)$")


def load():
    """One pass: every tracked document under the corpus root, read once."""
    listed = subprocess.run(["git", "-C", CORPUS, "ls-files", "-z", "--", "."],
                            capture_output=True, text=True)
    docs = {}
    for path in filter(None, listed.stdout.split("\0")):
        if not path.endswith(DOC_SUFFIXES) or path.startswith(EXCLUDED):
            continue
        try:
            with open(os.path.join(CORPUS, path), encoding="utf-8") as handle:
                docs[path] = handle.read().splitlines()
        except (OSError, UnicodeDecodeError):
            continue
    return docs


def lines_of(docs):
    for path in sorted(docs):
        for number, line in enumerate(docs[path], 1):
            yield path, number, line


def check_dead_paths(docs):
    """1. A cited corpus path exists or is planned. Owning rule: <derived>."""
    cited = re.compile(r"\b(?:%s)/[A-Za-z0-9._/-]+" % "|".join(TOP_LEVEL))
    for path, number, line in lines_of(docs):
        for target in cited.findall(line):
            target = target.rstrip(".,:")
            if target.endswith(("-", "/")) or os.path.exists(os.path.join(CORPUS, target)):
                continue
            planned_dir = any(target.startswith(d) and not os.path.isdir(os.path.join(CORPUS, d))
                              for d in PLANNED_DIRS)
            if target not in PLANNED and not planned_dir:
                yield path, number, 1, f"dead path reference: {target}"


def check_stale_markers(docs):
    """2. No phrase that betrays an unsynced document. Owning rule: <derived>."""
    for path, number, line in lines_of(docs):
        if STALE.search(line):
            yield path, number, 2, "stale marker"


# 3. Canonical-name drift   <derived from the naming authority>
# 4. Policy violations      <derived from the decision records>


def adr_numbers(docs):
    return sorted(int(m.group(1)) for m in map(ADR_FILE.match, docs) if m)


def check_decision_range(docs):
    """5. No citation of an ADR beyond the authored set. Owning rule: <derived>."""
    highest = max(adr_numbers(docs), default=0)
    for path, number, line in lines_of(docs):
        for cited in ADR_CITED.findall(line):
            if int(cited) > highest:
                yield path, number, 5, f"ADR-{cited} is beyond the authored set (highest {highest:03d})"


# 6. Traceability coverage  <derived: requirement ids read from the PRD at run time>


def check_diagrams(docs):
    """7. Fences balance; one @startuml/@enduml pair per file. Owning rule: <derived>."""
    for path in sorted(docs):
        text = docs[path]
        if path.endswith(".md") and sum(1 for line in text if line.lstrip().startswith(FENCE)) % 2:
            yield path, 1, 7, "unbalanced code fence"
        if path.endswith(".puml"):
            pairs = (sum("@startuml" in line for line in text), sum("@enduml" in line for line in text))
            if pairs != (1, 1):
                yield path, 1, 7, "expected exactly one @startuml/@enduml pair"


def check_index_completeness(docs):
    """8. Every document of an indexed directory has its row. Owning rule: <derived>."""
    for index, directory in sorted(INDEXES.items()):
        if index not in docs:
            continue
        rows = "\n".join(docs[index])
        for path in sorted(docs):
            name = path[len(directory):]
            if (path.startswith(directory) and "/" not in name and name != "README.md"
                    and ".template" not in path.split("/") and name not in rows):
                yield index, 1, 8, f"no index row for {path}"


def check_adr_numbering(docs):
    """9. ADR numbers are contiguous from 001. Owning rule: <derived>."""
    for expected, found in enumerate(adr_numbers(docs), 1):
        if found != expected:
            yield "architecture/decisions/README.md", 1, 9, (
                f"ADR numbering is not contiguous: expected {expected:03d}, found {found:03d}")
            return


def outside_fences(lines):
    """(number, line) for every line that is not part of a fenced code block.

    A fence closes on a line of the same character, at least as long as the
    one that opened it and with nothing after it.
    """
    opener = ""
    for number, line in enumerate(lines, 1):
        fence = FENCE_LINE.match(line)
        if opener:
            if fence and fence.group(1).startswith(opener) and not fence.group(2).strip():
                opener = ""
        elif fence:
            opener = fence.group(1)
        else:
            yield number, line


def check_atemporality(docs):
    """10. No dating in a document body. Owning rule: <derived>.

    Example content is content, not dating: a fenced code block is skipped.
    """
    for path in sorted(docs):
        if not path.endswith(".md"):
            continue
        lines = docs[path]
        frontmatter = bool(lines) and lines[0].strip() == "---"
        for number, line in outside_fences(lines):
            if frontmatter and number > 1 and line.strip() == "---":
                frontmatter = False
            elif frontmatter and DATE_KEY.match(line):
                yield path, number, 10, "date key in the frontmatter"
            elif DATED.search(line):
                yield path, number, 10, "revision-dating prose"


CHECKS = (check_dead_paths, check_stale_markers, check_decision_range, check_diagrams,
          check_index_completeness, check_adr_numbering, check_atemporality)


def main():
    docs = load()
    if not docs:
        print("check-docs: no tracked document under the corpus root")
        return 1
    findings = sorted(finding for check in CHECKS for finding in check(docs))
    for path, number, check, message in findings:
        print(f"{path}:{number}: [{check}] {message}")
    if not findings:
        print(f"check-docs: clean ({len(docs)} files)")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
```

`scripts/ci/check-docs.sh` — the whole file:

```bash
#!/usr/bin/env bash
exec python3 "$(dirname "${BASH_SOURCE[0]}")/check_docs.py" "$@"
```

`scripts/ci/test_check_docs.py` — the harness; add at least one `DEFECTS` entry per emitted check, and one `ALLOWED` entry per false positive a check was refined against:

```python
#!/usr/bin/env python3
"""Fixtures for the docs gate: one clean corpus, the defects each check must
catch, and the content a check must leave alone."""
import os
import shutil
import subprocess
import sys
import tempfile

GATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "check_docs.py")
FENCE = "`" * 3

CLEAN = {
    "AGENTS.md": "# Rules\n",
    "standards/README.md": "| [methodology.md](./methodology.md) | method |\n",
    "standards/methodology.md": "# Methodology\n",
}

# (check number, the one file that plants exactly that defect in the clean corpus).
DEFECTS = (
    (2, "standards/methodology.md", "# Methodology\n\nTo be authored.\n"),
    (8, "standards/unlisted.md", "# Unlisted\n"),
    (10, "standards/methodology.md", "# Methodology\n\nLast revised on 1999-12-31.\n"),
    (10, "standards/methodology.md", "---\ndate: 1999-12-31\n---\n\n# Methodology\n"),
    # <derived: at least one entry per emitted check>
)

# What a check must not fire on: (what it is, the one file that carries it).
ALLOWED = (
    ("a date: line inside a fenced example", "standards/methodology.md",
     "# Methodology\n\n" + FENCE + "yaml\ndate: 1999-12-31\n" + FENCE + "\n"),
    ("a dating phrase with no date after it", "standards/methodology.md",
     "# Methodology\n\nVerified on arm64 and last revised by its owner.\n"),
    # <derived: one entry per false positive a check was refined against>
)


def run_gate(files):
    """Build a throwaway repository holding `files`, run the gate copy inside it."""
    root = tempfile.mkdtemp(prefix="check-docs-")
    try:
        for path, text in list(files.items()) + [("scripts/ci/check_docs.py", open(GATE).read())]:
            full = os.path.join(root, path)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "w", encoding="utf-8") as handle:
                handle.write(text)
        subprocess.run(["git", "init", "-q", root], check=True)
        subprocess.run(["git", "-C", root, "add", "-A"], check=True)
        gate = os.path.join(root, "scripts", "ci", "check_docs.py")
        proc = subprocess.run([sys.executable, gate], capture_output=True, text=True)
        return proc.returncode, proc.stdout
    finally:
        shutil.rmtree(root, ignore_errors=True)


def main():
    failures = []
    code, out = run_gate(CLEAN)
    if code != 0:
        failures.append(f"the clean corpus must exit 0: {out}")
    for check, path, text in DEFECTS:
        code, out = run_gate({**CLEAN, path: text})
        if code != 1 or f"[{check}]" not in out:
            failures.append(f"check {check} did not fire on its fixture: {out}")
    for label, path, text in ALLOWED:
        code, out = run_gate({**CLEAN, path: text})
        if code != 0:
            failures.append(f"a check fired on {label}: {out}")
    total = 1 + len(DEFECTS) + len(ALLOWED)
    print(f"{total - len(failures)}/{total} passed")
    for line in failures:
        print(f"  FAIL  {line}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
```

## Style

- English only. The gate and its messages are terse and evidence-first.
- Never estimate effort anywhere in the output.
