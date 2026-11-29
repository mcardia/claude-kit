#!/usr/bin/env python3
"""Scaffold the kit's standard project organization into a repository.

    python3 scaffold.py -r /abs/project -s single -p "Project" --check
    python3 scaffold.py -r /abs/project -s aggregator -p "Project" -c core

It creates what is missing and nothing else. Every write is an exclusive
create (`O_CREAT | O_EXCL | O_NOFOLLOW`): an existing path is never opened for
writing, never truncated, never deleted. A second run with the same answers
creates nothing.

It refuses, before any write, when:

  - a repository root it would write into carries no `.git`;
  - a location one of the kit's generators used to default to still exists —
    scaffolding beside it would open a second tree for the same artifact. A
    move is printed only for a path that is recognisably the kit's artifact;
    any other is named and left to the user, who moves it or passes `--keep`;
  - a placeholder of a template does not resolve;
  - a target would resolve outside `--root`.

It never commits, pushes, creates a remote, adds a submodule, moves a file or
touches git configuration. It prints the commands instead, every path quoted
for the shell.

Exit 0: done, or `--check` printed the plan. Exit 1: refused, nothing written.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import sys
from typing import NamedTuple

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATES = os.path.join(HERE, "templates")

SINGLE = "single"
AGGREGATOR = "aggregator"
BOTH = (SINGLE, AGGREGATOR)

CORPUS_DIR = "docs"

# Which repository roots a row lands in, relative to `--root`. `{code}` is the
# aggregator's code directory.
#   root     the project root only
#   corpus   the corpus directory
#   every    every repository root of the shape
#   hooked   every repository that takes commits of its own content: all of
#            them but the aggregator root, which only carries pins
#   code     the repository that holds the code
SCOPES = {
    "root":   {SINGLE: ("",), AGGREGATOR: ("",)},
    "corpus": {SINGLE: (CORPUS_DIR,), AGGREGATOR: (CORPUS_DIR,)},
    "every":  {SINGLE: ("",), AGGREGATOR: ("", CORPUS_DIR, "{code}")},
    "hooked": {SINGLE: ("",), AGGREGATOR: (CORPUS_DIR, "{code}")},
    "code":   {SINGLE: ("",), AGGREGATOR: ("{code}",)},
}


class Row(NamedTuple):
    template: str   # path under templates/, dot-free
    target: str     # path under each repository root of the scope
    shapes: tuple
    scope: str
    mode: int = 0o644


# The only map from a template to where it lands. Template paths carry no
# dot-prefixed component on purpose: a `.claude/` or `.github/` directory inside
# this repository would read as live configuration of the kit itself.
MANIFEST = (
    Row("root/AGENTS.single.md.tmpl", "AGENTS.md", (SINGLE,), "root"),
    Row("root/AGENTS.aggregator.md.tmpl", "AGENTS.md", (AGGREGATOR,), "root"),
    Row("root/README.aggregator.md.tmpl", "README.md", (AGGREGATOR,), "root"),
    Row("claude/agents/worker.md.tmpl", ".claude/agents/worker.md", BOTH, "root"),
    Row("claude/agents/verifier.md.tmpl", ".claude/agents/verifier.md", BOTH, "root"),
    Row("claude/agents/cascade-validator.md.tmpl",
        ".claude/agents/cascade-validator.md", BOTH, "root"),
    Row("corpus/README.md.tmpl", "README.md", BOTH, "corpus"),
    Row("corpus/standards/README.md.tmpl", "standards/README.md", BOTH, "corpus"),
    Row("corpus/standards/ai-execution.md.tmpl", "standards/ai-execution.md",
        BOTH, "corpus"),
    Row("corpus/architecture/decisions/README.md.tmpl",
        "architecture/decisions/README.md", BOTH, "corpus"),
    Row("corpus/specs/README.md.tmpl", "specs/README.md", BOTH, "corpus"),
    Row("corpus/ops/README.md.tmpl", "ops/README.md", BOTH, "corpus"),
    Row("corpus/ops/runbooks/template/runbook.md.tmpl",
        "ops/runbooks/.template/runbook.md", BOTH, "corpus"),
    Row("corpus/guides/README.md.tmpl", "guides/README.md", BOTH, "corpus"),
    Row("corpus/guides/template/guide.md.tmpl", "guides/.template/guide.md",
        BOTH, "corpus"),
    Row("repo/gitignore.tmpl", ".gitignore", BOTH, "every"),
    Row("repo/githooks/commit-msg.tmpl", ".githooks/commit-msg", BOTH, "hooked",
        0o755),
    Row("repo/githooks/pre-commit.tmpl", ".githooks/pre-commit", BOTH, "hooked",
        0o755),
    Row("repo/github/pull_request_template.md.tmpl",
        ".github/pull_request_template.md", BOTH, "code"),
)

RULES_FRAGMENT = "fragments/agent-rules.md.tmpl"
SETTINGS_TARGET = ".claude/settings.json"

BASE_TOOLS = ("Bash", "Read", "Edit", "Write", "ToolSearch", "StructuredOutput",
              "Monitor", "TaskStop", "WebFetch", "WebSearch", "LSP")

# The kit's former default locations: (path under --root, where it belongs in
# the standard layout). A root AGENTS.md is handled apart, because it is legacy
# only when it is itself the constitution.
LEGACY = (
    # Directories first: a file moved into `docs/standards/` before the
    # directory itself would make the directory move nest inside it.
    ("standards", "docs/standards"),
    ("specs", "docs/specs"),
    ("architecture", "docs/architecture"),
    ("methodology.md", "docs/standards/methodology.md"),
    ("docs/traceability.md", "docs/project/traceability.md"),
    ("scripts/check-docs.sh", "docs/scripts/ci/check-docs.sh"),
)
LEGACY_CONSTITUTION = ("AGENTS.md", "docs/AGENTS.md")

# What makes a path at one of those locations recognisably the kit's artifact.
# A move is printed for such a path only: moving anything else would install an
# unrelated file or tree as a corpus document.
#
# The constitution: at least two of the headings the `constitution` skill
# writes, at any heading level and with or without a section number.
CONSTITUTION_HEADINGS = ("agent operating rules", "source-of-truth hierarchy",
                         "artifact taxonomy and competence")
HEADING = re.compile(r"#{1,6}\s+(?:\d+\.\s+)?(.+?)\s*$")
# The directories: a file shape a generator writes there. The scaffold's own
# index READMEs are no marker, because they are only ever created under docs/.
STANDARD_FILES = ("methodology.md", "VERIFICATION.md")     # constitution, readiness-audit
SPEC_FILES = ("spec.md", "plan.md", "tasks.md")            # spec: all three, in one directory
ADR_FILE = re.compile(r"adr-\d+.*\.md\Z")                  # adr, under decisions/
NAMING_REGISTRY = os.path.join("diagrams", "naming-registry.md")   # c4

PLACEHOLDER = re.compile(r"\{\{(\??)([a-z_]+)\}\}")

CODE_DIR = re.compile(r"[A-Za-z0-9_][A-Za-z0-9._-]*\Z")
EFFORT = re.compile(r"[A-Za-z0-9-]+\Z")
MODEL = re.compile(r"[A-Za-z0-9._:\[\]-]+\Z")
TOOL = re.compile(r"[A-Za-z0-9_*:-]+\Z")

NEXT_STEPS = """\
Next steps:
  1. Fill the corpus with the generators, in this order:
       /sdd-generators:constitution   docs/AGENTS.md and docs/standards/methodology.md
       /sdd-generators:prd            docs/project/prd.md
       /sdd-generators:adr            docs/architecture/decisions/
       /sdd-generators:spec           docs/specs/<feature>/
       /sdd-generators:c4             docs/architecture/diagrams/
       /sdd-generators:traceability   docs/project/traceability.md
       /sdd-generators:doclint        docs/scripts/ci/
       /sdd-generators:readiness-audit
  2. Activate the hooks, once per clone:
{hook_lines}
  3. Run /fewer-permission-prompts to build the project's permission allowlist.
  4. The pre-push gate (tests, dependency currency) is the project's to author;
     /dependency-auditor:dependency-audit reports currency.
Nothing was committed: review the new files and commit them yourself."""


class Refusal(Exception):
    """A guard failed. Nothing has been written."""


class Target(NamedTuple):
    rel: str        # path under --root, as reported
    path: str       # absolute path
    content: bytes
    mode: int


def read_template(name):
    with open(os.path.join(TEMPLATES, name), encoding="utf-8") as handle:
        return handle.read()


def render(text, values, origin):
    """Fill the placeholders of one template.

    `{{name}}` must resolve to a non-empty value. `{{?name}}` may be empty, and
    a line carrying an empty one is dropped whole.
    """
    out = []
    for line in text.splitlines(keepends=True):
        dropped = False

        def fill(match):
            nonlocal dropped
            optional, name = match.group(1) == "?", match.group(2)
            value = values.get(name)
            if optional and name in values and not value:
                dropped = True
                return ""
            if not value:
                raise Refusal(f"unresolved placeholder {match.group(0)} "
                              f"in template {origin}")
            return value

        filled = PLACEHOLDER.sub(fill, line)
        if not dropped:
            out.append(filled)
    rendered = "".join(out)
    if "{{" in rendered:
        raise Refusal(f"template {origin} leaves a `{{{{` behind after "
                      f"rendering: a placeholder outside the closed set")
    return rendered


def repository_roots(shape, code_dir):
    """Every repository root of the shape, relative to --root, in order."""
    return [base.replace("{code}", code_dir or "")
            for base in SCOPES["every"][shape]]


def check_repositories(root, shape, code_dir):
    """Each repository root carries `.git`, or the run refuses."""
    missing = [rel for rel in repository_roots(shape, code_dir)
               if not os.path.lexists(os.path.join(root, rel, ".git"))]
    if not missing:
        return
    lines = ["not a git repository, so nothing was written. Run first:"]
    for rel in missing:
        if rel == "":
            lines.append(f"  git init {shlex.quote(root)}")
        else:
            lines.append(f"  git -C {shlex.quote(root)} submodule add "
                         f"<{rel}-repository-url> {shlex.quote(rel)}")
    if any(missing_rel and os.path.lexists(os.path.join(root, missing_rel))
           for missing_rel in missing):
        lines.append("`git submodule add` needs the path absent or empty: a plain "
                     "directory already there has to be moved out first.")
    raise Refusal("\n".join(lines))


def names_corpus_constitution(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            return "docs/AGENTS.md" in handle.read()
    except OSError:
        return False


def is_kit_constitution(path):
    """True when the file carries the headings the `constitution` skill writes."""
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            headings = {match.group(1).casefold()
                        for match in map(HEADING.match, handle) if match}
    except OSError:
        return False
    return sum(name in headings for name in CONSTITUTION_HEADINGS) >= 2


def is_kit_artifact(root, source):
    """True when the path at a former default location is the kit's artifact.

    A directory is recognised by a file shape a generator writes there. The
    single files are taken by name.
    """
    base = os.path.join(root, source)
    if source not in ("standards", "specs", "architecture"):
        return True
    if not os.path.isdir(base):
        return False
    if source == "standards":
        return any(os.path.isfile(os.path.join(base, name))
                   for name in STANDARD_FILES)
    if source == "specs":
        return any(all(os.path.isfile(os.path.join(entry.path, name))
                       for name in SPEC_FILES)
                   for entry in os.scandir(base) if entry.is_dir())
    decisions = os.path.join(base, "decisions")
    return (os.path.isfile(os.path.join(base, NAMING_REGISTRY))
            or (os.path.isdir(decisions)
                and any(ADR_FILE.match(name) for name in os.listdir(decisions))))


def move_line(root, shape, source, destination):
    """The command that moves a legacy location into the standard layout.

    In a single repository every move is a `git mv`. In an aggregator the
    corpus is a repository of its own, so a move that starts inside `docs/` is
    a `git mv` there and one that starts at the root crosses a repository
    boundary, which git cannot do in one command.
    """
    quote = shlex.quote
    note = ""
    if os.path.lexists(os.path.join(root, destination)):
        note = "   # the destination exists: merge the two by hand"
    crosses = shape == AGGREGATOR and not source.startswith(CORPUS_DIR + "/")
    if shape == AGGREGATOR and not crosses:
        corpus = os.path.join(root, CORPUS_DIR)
        inner_source = source[len(CORPUS_DIR) + 1:]
        inner_destination = destination[len(CORPUS_DIR) + 1:]
        parent = os.path.dirname(inner_destination)
        make = (f"mkdir -p {quote(os.path.join(corpus, parent))} && "
                if parent else "")
        return (f"  {make}git -C {quote(corpus)} mv {quote(inner_source)} "
                f"{quote(inner_destination)}{note}")
    parent = os.path.dirname(destination)
    make = f"mkdir -p {quote(os.path.join(root, parent))} && " if parent else ""
    if crosses:
        return (f"  {make}mv {quote(os.path.join(root, source))} "
                f"{quote(os.path.join(root, destination))}"
                f"   # crosses into the {CORPUS_DIR} repository: commit both sides"
                f"{note}")
    return (f"  {make}git -C {quote(root)} mv {quote(source)} "
            f"{quote(destination)}{note}")


def check_legacy(root, shape, keep):
    """A former default location still in place refuses the run.

    A path that is recognisably the kit's artifact gets its move printed. Any
    other is named and left to the user: no move is printed for a file or a
    tree that may have nothing to do with the kit. `keep` holds the locations
    the user has already decided to leave where they are.
    """
    moves, undecided = [], []
    constitution = os.path.join(root, LEGACY_CONSTITUTION[0])
    if (os.path.isfile(constitution)
            and not os.path.lexists(os.path.join(root, LEGACY_CONSTITUTION[1]))
            and not names_corpus_constitution(constitution)):
        if is_kit_constitution(constitution):
            moves.append(LEGACY_CONSTITUTION)
        else:
            undecided.append(
                f"  {LEGACY_CONSTITUTION[0]}: if it is this project's "
                f"constitution, move it to {LEGACY_CONSTITUTION[1]} yourself; if "
                f"it is not, add a line to it that names "
                f"{LEGACY_CONSTITUTION[1]} as the constitution. Then run again.")
    for source, destination in LEGACY:
        if source in keep or not os.path.lexists(os.path.join(root, source)):
            continue
        if is_kit_artifact(root, source):
            moves.append((source, destination))
        else:
            undecided.append(
                f"  {source}/: if it holds this project's corpus documents, move "
                f"it to {destination} yourself; if it is unrelated, run again "
                f"with --keep {source}.")
    lines = []
    if moves:
        lines += ["this project keeps artifacts where the generators used to put "
                  "them, so nothing was written.",
                  "Scaffolding beside them would open a second tree for the same "
                  "artifact. Move them first:"]
        lines.extend(move_line(root, shape, source, destination)
                     for source, destination in moves)
    if undecided:
        lines += ["a path the generators used to default to is in use and is not "
                  "recognisably one of their artifacts, so nothing was written "
                  "and no move is proposed.",
                  "Decide for each:"]
        lines.extend(undecided)
    if lines:
        raise Refusal("\n".join(lines))


def contained(root, path):
    """True when `path`, with its symlinks resolved, stays under `root`."""
    real_root = os.path.realpath(root)
    real = os.path.realpath(path)
    return real == real_root or real.startswith(real_root + os.sep)


def build_plan(root, shape, values, model):
    """Render every target of the shape. Raises before anything is written."""
    code_dir = values.get("code_dir") or ""
    plan = []
    for row in MANIFEST:
        if shape not in row.shapes:
            continue
        content = render(read_template(row.template), values, row.template)
        for base in SCOPES[row.scope][shape]:
            base = base.replace("{code}", code_dir)
            rel = os.path.join(base, row.target) if base else row.target
            plan.append(Target(rel, os.path.join(root, rel),
                               content.encode("utf-8"), row.mode))
    if model:
        settings = {"env": {"CLAUDE_CODE_SUBAGENT_MODEL": model,
                            "CLAUDE_CODE_SUBAGENT_MODEL_FORCE": "1"}}
        plan.append(Target(SETTINGS_TARGET, os.path.join(root, SETTINGS_TARGET),
                           (json.dumps(settings, indent=2) + "\n").encode("utf-8"),
                           0o644))
    for target in plan:
        if not contained(root, target.path):
            raise Refusal(f"target {target.rel} resolves outside {root}: a "
                          f"symbolic link on its path leaves the project")
        parent = os.path.dirname(target.path)
        while len(parent) >= len(root):
            if os.path.lexists(parent) and not os.path.isdir(parent):
                raise Refusal(f"{os.path.relpath(parent, root)} exists and is not "
                              f"a directory, so {target.rel} cannot be created")
            parent = os.path.dirname(parent)
    return plan


def classify(target):
    """`create`, `present-identical` or `present-differs` — reads only."""
    if not os.path.lexists(target.path):
        return "create"
    if os.path.isfile(target.path) and not os.path.islink(target.path):
        with open(target.path, "rb") as handle:
            if handle.read() == target.content:
                return "present-identical"
    return "present-differs"


def create(target):
    """Exclusive create. Returns False when the path appeared meanwhile."""
    os.makedirs(os.path.dirname(target.path), exist_ok=True)
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(target.path, flags, target.mode)
    except FileExistsError:
        return False
    with os.fdopen(descriptor, "wb") as handle:
        handle.write(target.content)
        if target.mode & 0o111:
            # A hook has to be executable whatever the umask says.
            os.fchmod(handle.fileno(), target.mode)
    return True


def missing_ignore_lines(target):
    """The template's ignore patterns an existing .gitignore does not carry."""
    def patterns(data):
        return [line.strip() for line in data.decode("utf-8", "replace").splitlines()
                if line.strip() and not line.lstrip().startswith("#")]
    try:
        with open(target.path, "rb") as handle:
            present = set(patterns(handle.read()))
    except OSError:
        return []
    return [line for line in patterns(target.content) if line not in present]


def tools_line(extra):
    tools = list(BASE_TOOLS)
    for name in extra:
        if name not in tools:
            tools.append(name)
    return ", ".join(tools)


def parse_extra_tools(text):
    return [name.strip() for name in (text or "").split(",") if name.strip()]


def validate(args):
    """Reject an answer that would break a path, a YAML line or a placeholder."""
    if not os.path.isabs(args.root):
        raise Refusal("--root must be an absolute path")
    if not os.path.isdir(args.root):
        raise Refusal(f"--root {args.root} is not a directory")
    for flag, value in (("--project", args.project), ("--tracker", args.tracker)):
        if value and (re.search(r'[\n\r"\\]', value) or "{{" in value):
            raise Refusal(f"{flag} may not contain a line break, a double quote, "
                          f"a backslash or `{{{{`")
    if not args.project.strip():
        raise Refusal("--project may not be empty")
    if args.shape == AGGREGATOR:
        if not args.code_dir:
            raise Refusal("--shape aggregator needs --code-dir: the one directory "
                          "that holds the code")
        if not CODE_DIR.match(args.code_dir) or args.code_dir == CORPUS_DIR:
            raise Refusal(f"--code-dir must be one directory name other than "
                          f"`{CORPUS_DIR}`: letters, digits, `.`, `_` and `-`")
    elif args.code_dir:
        raise Refusal("--code-dir applies to --shape aggregator only: a single "
                      "repository holds its code outside docs/")
    if args.effort and not EFFORT.match(args.effort):
        raise Refusal("--effort must be one word")
    if args.model and not MODEL.match(args.model):
        raise Refusal("--model must be one model id, without spaces")
    for name in parse_extra_tools(args.extra_tools):
        if not TOOL.match(name):
            raise Refusal(f"--extra-tools: {name!r} is not a tool name")


def run(args, out):
    validate(args)
    root = os.path.abspath(args.root)
    code_dir = args.code_dir if args.shape == AGGREGATOR else None

    check_repositories(root, args.shape, code_dir)
    check_legacy(root, args.shape, args.keep)

    values = {
        "project": args.project.strip(),
        "project_root": root,
        "code_dir": code_dir,
        "tracker": (args.tracker or "").strip(),
        "agent_effort": args.effort or "",
        "agent_tools": tools_line(parse_extra_tools(args.extra_tools)),
    }
    values["agent_rules"] = render(read_template(RULES_FRAGMENT), values,
                                   RULES_FRAGMENT).rstrip("\n")
    plan = build_plan(root, args.shape, values, args.model)

    counts = {"created": 0, "would-create": 0,
              "present-identical": 0, "present-differs": 0}
    out.write(f"scaffold{' --check' if args.check else ''}: {args.shape} layout "
              f"for \"{values['project']}\" at {root}\n")
    for target in plan:
        state = classify(target)
        if state == "create":
            if args.check:
                state = "would-create"
            else:
                state = "created" if create(target) else classify(target)
        counts[state] += 1
        out.write(f"  {state:<18} {target.rel}\n")
        if state == "present-differs" and os.path.basename(target.rel) == ".gitignore":
            missing = missing_ignore_lines(target)
            if missing:
                out.write(f"  {'':<18}   missing lines: {'  '.join(missing)}\n")
    out.write(", ".join(f"{count} {state}" for state, count in counts.items()
                        if count) + "\n")

    if args.check:
        out.write("Nothing was written. Run again without --check to create "
                  "the would-create files.\n")
        return
    if counts["present-differs"]:
        out.write("A present-differs file was left exactly as it was.\n")
    hooked = [base.replace("{code}", code_dir or "")
              for base in SCOPES["hooked"][args.shape]]
    hook_lines = "\n".join(
        f"       git -C {shlex.quote(os.path.join(root, base) if base else root)} "
        f"config core.hooksPath .githooks" for base in hooked)
    out.write(NEXT_STEPS.format(hook_lines=hook_lines) + "\n")


def parse(argv):
    parser = argparse.ArgumentParser(
        description="Scaffold the standard project organization. Creates what "
                    "is missing; never overwrites.")
    parser.add_argument("-r", "--root", required=True,
                        help="absolute path of the project root")
    parser.add_argument("-s", "--shape", required=True, choices=BOTH,
                        help="single: one repository, the corpus in docs/. "
                             "aggregator: docs/ and one code directory are "
                             "submodules")
    parser.add_argument("-p", "--project", required=True, help="project name")
    parser.add_argument("-c", "--code-dir",
                        help="aggregator only: the one directory that holds the code")
    parser.add_argument("-t", "--tracker",
                        help="where issues and tickets live (optional)")
    parser.add_argument("-m", "--model",
                        help="subagent model id to pin in .claude/settings.json; "
                             "omit it and no settings file is written")
    parser.add_argument("-e", "--effort",
                        help="effort written into the agent definitions; omit it "
                             "and the field is left out")
    parser.add_argument("-T", "--extra-tools",
                        help="comma-separated tools added to the agents' base list")
    parser.add_argument("-k", "--keep", action="append", default=[],
                        choices=[source for source, _destination in LEGACY],
                        metavar="PATH",
                        help="a former default location that is not the kit's "
                             "artifact: leave it where it is and scaffold beside "
                             "it. Repeatable")
    parser.add_argument("-n", "--check", action="store_true",
                        help="print the plan and write nothing")
    return parser.parse_args(argv)


def main(argv=None):
    args = parse(sys.argv[1:] if argv is None else argv)
    try:
        run(args, sys.stdout)
    except Refusal as refusal:
        print(f"scaffold: refused: {refusal}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
