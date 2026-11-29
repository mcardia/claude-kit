#!/usr/bin/env python3
"""Behavioural tests for the `scaffold` skill.

Run them:

    python3 plugins/sdd-generators/skills/scaffold/test_scaffold.py

Each behavioural case runs the real `scaffold.py` as a subprocess against a real
temporary directory and asserts on the exit code, on what it printed and on the
bytes it left on disk. Nothing is mocked: what a scaffolder gets wrong is never
its arithmetic, it is which file it touched.

The expected file sets are written out here by hand instead of being read from
the script's manifest. A suite that derived them from the manifest would pass
for whatever the manifest said.

The static cases read the templates and the sibling skills as text. They hold
three promises no run can show: a template carries structure and placeholders
and never one project's content; no template states a value whose home is
elsewhere; and the eight generators agree, byte for byte, on where the corpus is.
"""
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "scaffold.py")
TEMPLATES = os.path.join(HERE, "templates")
SKILLS = os.path.dirname(HERE)

CORPUS = [
    "README.md",
    "standards/README.md",
    "standards/ai-execution.md",
    "architecture/decisions/README.md",
    "specs/README.md",
    "ops/README.md",
    "ops/runbooks/.template/runbook.md",
    "guides/README.md",
    "guides/.template/guide.md",
]
AGENTS = [".claude/agents/worker.md", ".claude/agents/verifier.md",
          ".claude/agents/cascade-validator.md"]
HOOKS = [".githooks/commit-msg", ".githooks/pre-commit"]

SINGLE_FILES = sorted(
    ["AGENTS.md", ".gitignore", ".github/pull_request_template.md"]
    + AGENTS + HOOKS + ["docs/" + path for path in CORPUS])

AGGREGATOR_FILES = sorted(
    ["AGENTS.md", "README.md", ".gitignore"] + AGENTS
    + ["docs/" + path for path in CORPUS + [".gitignore"] + HOOKS]
    + ["core/" + path for path in
       [".gitignore", ".github/pull_request_template.md"] + HOOKS])

SETTINGS = ".claude/settings.json"

# A constitution as the `constitution` skill renders it: its title and the two
# section headings the legacy guard recognises it by.
KIT_CONSTITUTION = (
    "# Agent Operating Rules\n\n## 1. Identity\n\nA sample.\n\n"
    "## 2. Source-of-truth hierarchy\n\n## 3. Artifact taxonomy and competence\n")

# The one sentence every generator carries about where the corpus is.
LOCATION = (
    "**Corpus root** — the directory that holds the project constitution. It is "
    "the repository root when the root `AGENTS.md` is itself the constitution "
    "(it does not name `docs/AGENTS.md`); otherwise it is `docs/`. Every path "
    "this skill names is relative to it. An artifact that already exists at "
    "another path is updated where it is.")

# skill -> the corpus-relative paths it must name, and the former defaults it
# must no longer name.
SKILL_PATHS = {
    "constitution": (["`AGENTS.md`", "`standards/methodology.md`"], []),
    "prd": (["`project/prd.md`"], []),
    "adr": (["`architecture/decisions/adr-NNN-<slug>.md`"], []),
    "spec": (["`specs/"], []),
    "c4": (["`architecture/diagrams`", "`specs/<feature>/diagrams`"], []),
    "traceability": (["`project/traceability.md`"], ["docs/traceability.md"]),
    "doclint": (["`scripts/ci/"], ["scripts/check-docs.sh"]),
    "readiness-audit": (["`standards/VERIFICATION.md`", "`plans/"],
                        ["docs/standards/VERIFICATION.md"]),
}

# skill -> what the one layout drawing (the plugin's USAGE.md) must attribute to
# it. Each entry is a name on a layout line whose owner column names the skill.
LAYOUT_OWNERS = {
    "constitution": ["AGENTS.md", "methodology.md"],
    "prd": ["prd.md"],
    "adr": ["adr-NNN-<slug>.md"],
    "spec": [".template/, <feature>/"],
    "c4": ["diagrams/"],
    "traceability": ["traceability.md"],
    "doclint": ["scripts/ci/"],
    "readiness-audit": ["VERIFICATION.md", "plans/"],
}

# Content that belongs to one project and to no template.
REFERENCE_TOKENS = [
    ("an absolute home path", re.compile(r"/Users/|/home/")),
    ("the word `estate`", re.compile(r"\bestate\b", re.I)),
    ("a retired agent name", re.compile(r"sdd-executor")),
    ("a foreign status word", re.compile(r"\bDecided\b")),
    ("a numbered decision id", re.compile(r"\bADR-\d")),
    ("a numbered requirement id", re.compile(r"\bFR-\d")),
    ("a database tool name", re.compile(r"mcp__postgres")),
    ("a project-specific secrets command", re.compile(r"make secrets")),
]

# Values whose home is a settings file or an agent definition, never a template.
VALUE_TOKENS = [
    ("a model id", re.compile(r"claude-(opus|sonnet|haiku|fable)", re.I)),
    ("an effort value", re.compile(r"^effort:\s*(?!\{\{)\S", re.M)),
    ("a date", re.compile(r"\b20\d\d-\d\d-\d\d\b")),
]

COMMITS_ACCEPTED = [
    "feat: add the scaffold skill",
    "fix(parser): handle the empty case",
    "docs: explain the layout\n\nA body, after one blank line.",
    "feat!: drop the flag\n\nBREAKING CHANGE: the flag is gone",
    "Merge branch 'main' into feature",
    "revert: Anything The Original Said.",
]
COMMITS_REJECTED = [
    "",
    "added some stuff",
    "feature: a type outside the closed set",
    "fix: a subject that ends in a period.",
    "feat: subject\nbody with no blank line",
    "feat!: breaking with no footer",
    "feat: no bang\n\nBREAKING CHANGE: footer without the bang",
    "feat: " + "a" * 200,
]


class Suite:
    def __init__(self):
        self.passed = 0
        self.failures = []

    def check(self, label, got, expected, detail=""):
        if got == expected:
            self.passed += 1
        else:
            self.failures.append(
                f"{label}: expected {expected!r}, got {got!r} "
                f"({str(detail)[:160]})")


def scaffold(*args, script=SCRIPT):
    proc = subprocess.run([sys.executable, script, *args],
                          capture_output=True, text=True, timeout=60)
    return proc.returncode, proc.stdout, proc.stderr


def repo(*inner):
    """A temp project root. `.git` is created there and in each `inner` dir."""
    root = os.path.realpath(tempfile.mkdtemp(prefix="scaffold-test-"))
    os.makedirs(os.path.join(root, ".git"))
    for name in inner:
        os.makedirs(os.path.join(root, name, ".git"))
    return root


def files(root):
    """Every file under root outside `.git`, as {relative path: bytes}."""
    found = {}
    for current, dirs, names in os.walk(root):
        dirs[:] = [d for d in dirs if d != ".git"]
        for name in names:
            path = os.path.join(current, name)
            with open(path, "rb") as handle:
                found[os.path.relpath(path, root)] = handle.read()
    return found


def write(root, rel, text):
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


def single(root, *extra):
    return scaffold("-r", root, "-s", "single", "-p", "Sample", *extra)


def aggregator(root, *extra):
    return scaffold("-r", root, "-s", "aggregator", "-p", "Sample",
                    "-c", "core", *extra)


def statuses(stdout):
    """{target: status} out of the report lines."""
    found = {}
    for line in stdout.splitlines():
        match = re.match(r"  (created|would-create|present-identical|"
                         r"present-differs)\s+(\S+)$", line)
        if match:
            found[match.group(2)] = match.group(1)
    return found


def templates():
    """Every template, as (path under templates/, text)."""
    found = []
    for current, _dirs, names in os.walk(TEMPLATES):
        for name in sorted(names):
            path = os.path.join(current, name)
            with open(path, encoding="utf-8") as handle:
                found.append((os.path.relpath(path, TEMPLATES), handle.read()))
    return sorted(found)


def frontmatter(text):
    """The keys of a `---` frontmatter block, as {key: value}."""
    lines = text.splitlines()
    if not lines or lines[0] != "---":
        return {}
    keys = {}
    for line in lines[1:]:
        if line == "---":
            break
        key, _sep, value = line.partition(":")
        keys[key.strip()] = value.strip()
    return keys


# --- 1, 2, 4: the file set, idempotence, --check -----------------------------

def file_set_cases(suite):
    for label, run, expected, inner in (
            ("single", single, SINGLE_FILES, ()),
            ("aggregator", aggregator, AGGREGATOR_FILES, ("docs", "core"))):
        root = repo(*inner)
        try:
            code, out, err = run(root, "--check")
            suite.check(f"{label}/--check exits 0", code, 0, err)
            suite.check(f"{label}/--check writes nothing", files(root), {})
            suite.check(f"{label}/--check plans exactly the file set",
                        sorted(statuses(out)), expected)
            suite.check(f"{label}/--check reports every file as would-create",
                        set(statuses(out).values()), {"would-create"})

            code, out, err = run(root)
            suite.check(f"{label}/a fresh run exits 0", code, 0, err)
            suite.check(f"{label}/a fresh run creates exactly the file set",
                        sorted(files(root)), expected)
            suite.check(f"{label}/a fresh run reports every file as created",
                        set(statuses(out).values()), {"created"})
            suite.check(f"{label}/no output carries an unfilled placeholder",
                        [rel for rel, data in files(root).items()
                         if b"{{" in data], [])

            before = files(root)
            code, out, err = run(root)
            suite.check(f"{label}/a second run exits 0", code, 0, err)
            suite.check(f"{label}/a second run changes nothing",
                        files(root) == before, True)
            suite.check(f"{label}/a second run reports present-identical",
                        set(statuses(out).values()), {"present-identical"})
        finally:
            shutil.rmtree(root, ignore_errors=True)


def settings_cases(suite):
    """The model pin is written only when a model is given, and holds no more."""
    root = repo()
    try:
        single(root)
        suite.check("settings/no model, no settings file",
                    SETTINGS in files(root), False)
        code, _out, err = single(root, "-m", "some-model-id")
        suite.check("settings/a model exits 0", code, 0, err)
        data = json.loads(files(root)[SETTINGS])
        suite.check("settings/the file is the two-key env pin and nothing else",
                    data, {"env": {"CLAUDE_CODE_SUBAGENT_MODEL": "some-model-id",
                                   "CLAUDE_CODE_SUBAGENT_MODEL_FORCE": "1"}})
    finally:
        shutil.rmtree(root, ignore_errors=True)


# --- 3: an existing file is never touched ------------------------------------

def no_overwrite_cases(suite):
    root = repo()
    try:
        write(root, ".gitignore", "node_modules/\ntmp/\n")
        write(root, "docs/README.md", "# Mine\n")
        write(root, "AGENTS.md", "# Mine\n\nThe constitution is docs/AGENTS.md.\n")
        before = files(root)
        code, out, err = single(root)
        after = files(root)
        suite.check("no-overwrite/the run exits 0", code, 0, err)
        suite.check("no-overwrite/each existing file is byte-identical",
                    {rel: after[rel] for rel in before}, before)
        suite.check("no-overwrite/each existing file is reported present-differs",
                    [statuses(out).get(rel) for rel in sorted(before)],
                    ["present-differs"] * len(before))
        suite.check("no-overwrite/the rest of the file set is still created",
                    sorted(after), SINGLE_FILES)
        missing = [line for line in out.splitlines() if "missing lines:" in line]
        suite.check("no-overwrite/the .gitignore report lists the missing lines",
                    len(missing), 1, out)
        suite.check("no-overwrite/a line the file has is not listed as missing",
                    bool(missing) and " tmp/" in missing[0], False, missing)
        suite.check("no-overwrite/a line the file lacks is listed",
                    bool(missing) and "__pycache__/" in missing[0], True, missing)
    finally:
        shutil.rmtree(root, ignore_errors=True)


def exclusive_create_case(suite):
    """The write itself refuses an existing path, whatever the plan believed.

    The report classifies a target before it is written, so no run can show what
    happens when a file appears in between. This is the one case that calls the
    function instead of the command, because the exclusive create is the
    guarantee an existing project is given and it has to hold alone.
    """
    import importlib.util
    spec = importlib.util.spec_from_file_location("scaffold_under_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.dont_write_bytecode = True
    spec.loader.exec_module(module)

    root = repo()
    outside = os.path.realpath(tempfile.mkdtemp(prefix="scaffold-outside-"))
    try:
        existing = os.path.join(root, "existing.md")
        write(root, "existing.md", "mine\n")
        made = module.create(module.Target("existing.md", existing, b"theirs\n", 0o644))
        suite.check("exclusive/create refuses a path that exists", made, False)
        suite.check("exclusive/the existing bytes are untouched",
                    files(root)["existing.md"], b"mine\n")

        link = os.path.join(root, "link.md")
        os.symlink(os.path.join(outside, "elsewhere.md"), link)
        made = module.create(module.Target("link.md", link, b"theirs\n", 0o644))
        suite.check("exclusive/create refuses a dangling symbolic link", made, False)
        suite.check("exclusive/nothing is written where the link points",
                    os.listdir(outside), [])
    finally:
        shutil.rmtree(root, ignore_errors=True)
        shutil.rmtree(outside, ignore_errors=True)


# --- 5: every repository root carries .git -----------------------------------

def repository_cases(suite):
    cases = (
        ("single with no .git", single, (), [""], "git init"),
        ("aggregator with no .git in docs", aggregator, ("core",), ["docs"],
         "submodule add <docs-repository-url> docs"),
        ("aggregator with no .git in the code directory", aggregator, ("docs",),
         ["core"], "submodule add <core-repository-url> core"),
    )
    for label, run, inner, bare, expected in cases:
        root = repo(*inner)
        try:
            if "" in bare:
                shutil.rmtree(os.path.join(root, ".git"))
            for name in bare:
                if name:
                    os.makedirs(os.path.join(root, name))
            code, _out, err = run(root)
            suite.check(f"repository/{label} is refused", code, 1, err)
            suite.check(f"repository/{label} writes nothing", files(root), {})
            suite.check(f"repository/{label} prints the command to run first",
                        expected in err, True, err)
        finally:
            shutil.rmtree(root, ignore_errors=True)


# --- 6: a former default location refuses the run ----------------------------

def legacy_cases(suite):
    # Each case plants what a generator of the kit writes at a former default
    # location: (label, the location, where it belongs, the files planted).
    three = ("spec.md", "plan.md", "tasks.md")
    cases = (
        ("a root constitution", "AGENTS.md", "docs/AGENTS.md",
         {"AGENTS.md": KIT_CONSTITUTION}),
        ("a root constitution with unnumbered headings", "AGENTS.md",
         "docs/AGENTS.md",
         {"AGENTS.md": "# Rules\n\n## Source-of-truth hierarchy\n\n"
                       "## Artifact taxonomy and competence\n"}),
        ("a root methodology.md", "methodology.md",
         "docs/standards/methodology.md", {"methodology.md": "# Kept\n"}),
        ("a root standards/ holding the methodology", "standards",
         "docs/standards", {"standards/methodology.md": "# Kept\n"}),
        ("a root standards/ holding the audit standard", "standards",
         "docs/standards", {"standards/VERIFICATION.md": "# Kept\n"}),
        ("a root specs/ holding a feature", "specs", "docs/specs",
         {f"specs/sample/{name}": "# Kept\n" for name in three}),
        ("a root specs/ holding the skeletons", "specs", "docs/specs",
         {f"specs/.template/{name}": "# Kept\n" for name in three}),
        ("a root architecture/ holding a decision", "architecture",
         "docs/architecture",
         {"architecture/decisions/adr-001-sample.md": "# Kept\n"}),
        ("a root architecture/ holding the naming registry", "architecture",
         "docs/architecture",
         {"architecture/diagrams/naming-registry.md": "# Kept\n"}),
        ("docs/traceability.md", "docs/traceability.md",
         "docs/project/traceability.md", {"docs/traceability.md": "# Kept\n"}),
        ("scripts/check-docs.sh", "scripts/check-docs.sh",
         "docs/scripts/ci/check-docs.sh", {"scripts/check-docs.sh": "# Kept\n"}),
    )
    for label, source, destination, planted in cases:
        root = repo()
        try:
            for rel, text in planted.items():
                write(root, rel, text)
            before = files(root)
            code, _out, err = single(root)
            suite.check(f"legacy/{label} is refused", code, 1, err)
            suite.check(f"legacy/{label} leaves the tree as it was",
                        files(root), before)
            suite.check(f"legacy/{label} prints its git mv line",
                        f"git -C {root} mv {source} {destination}" in err,
                        True, err)
        finally:
            shutil.rmtree(root, ignore_errors=True)

    # A path at a former default location that is not the kit's artifact is
    # still refused, but no move is printed for it: the move would install an
    # unrelated file or tree as a corpus document.
    unrelated = (
        ("a root AGENTS.md of build notes", "AGENTS.md",
         {"AGENTS.md": "# Build notes\n\nRun the build before a commit.\n"}),
        ("a root AGENTS.md with one constitution heading and no more",
         "AGENTS.md", {"AGENTS.md": "# Agent Operating Rules\n\nBe brief.\n"}),
        ("a root standards/ of another kind", "standards",
         {"standards/wiring-colours.txt": "brown is live\n"}),
        ("a root specs/ of API descriptions", "specs",
         {"specs/public-api.yaml": "openapi: 3.1.0\n",
          "specs/v1/spec.md": "# One file, not the three\n"}),
        ("a root architecture/ of machine code", "architecture",
         {"architecture/arm64/boot.s": "ret\n"}),
    )
    for label, source, planted in unrelated:
        root = repo()
        try:
            for rel, text in planted.items():
                write(root, rel, text)
            before = files(root)
            code, _out, err = single(root)
            suite.check(f"legacy/{label} is refused", code, 1, err)
            suite.check(f"legacy/{label} leaves the tree as it was",
                        files(root), before)
            suite.check(f"legacy/{label} prints no move", " mv " in err, False, err)
            suite.check(f"legacy/{label} is named, and the user is asked to decide",
                        f"\n  {source}" in err and "Decide for each" in err,
                        True, err)
            if source == "AGENTS.md":
                # Its way out is the pointer line, never --keep: a root
                # AGENTS.md that does not name docs/AGENTS.md is what the
                # generators read as the constitution itself.
                code, _out, err = single(root, "--keep", source)
                suite.check(f"legacy/{label} cannot be passed to --keep",
                            code, 2, err)
                suite.check(f"legacy/{label}: a rejected --keep writes nothing",
                            files(root), before)
                continue
            suite.check(f"legacy/{label} is told about --keep",
                        f"--keep {source}" in err, True, err)
            code, _out, err = single(root, "--keep", source)
            after = files(root)
            suite.check(f"legacy/ALLOWED: {label}, with --keep", code, 0, err)
            suite.check(f"legacy/{label}: --keep leaves the kept files as they were",
                        {rel: after[rel] for rel in before}, before)
            suite.check(f"legacy/{label}: --keep scaffolds beside them",
                        sorted(after), sorted(SINGLE_FILES + list(before)))
        finally:
            shutil.rmtree(root, ignore_errors=True)

    # One of each in the same project: the kit's artifact gets its move, the
    # unrelated one gets none.
    root = repo()
    try:
        write(root, "standards/methodology.md", "# Kept\n")
        write(root, "specs/public-api.yaml", "openapi: 3.1.0\n")
        code, _out, err = single(root)
        suite.check("legacy/mixed: the run is refused", code, 1, err)
        suite.check("legacy/mixed: the kit's artifact gets its move",
                    f"git -C {root} mv standards docs/standards" in err, True, err)
        suite.check("legacy/mixed: the unrelated path gets none",
                    err.count(" mv "), 1, err)
        suite.check("legacy/mixed: the unrelated path is named",
                    "\n  specs/: " in err, True, err)
    finally:
        shutil.rmtree(root, ignore_errors=True)

    # A root AGENTS.md is legacy only when it is itself the constitution.
    for label, root_text, corpus_text in (
            ("a root AGENTS.md that names docs/AGENTS.md",
             "See docs/AGENTS.md.\n", None),
            ("a root AGENTS.md beside an existing docs/AGENTS.md",
             "# Rules\n", "# Constitution\n")):
        root = repo()
        try:
            write(root, "AGENTS.md", root_text)
            if corpus_text:
                write(root, "docs/AGENTS.md", corpus_text)
            code, _out, err = single(root)
            suite.check(f"legacy/ALLOWED: {label}", code, 0, err)
        finally:
            shutil.rmtree(root, ignore_errors=True)

    # In an aggregator the corpus is its own repository: the move is made there.
    root = repo("docs", "core")
    try:
        write(root, "docs/traceability.md", "# Kept\n")
        code, _out, err = aggregator(root)
        suite.check("legacy/aggregator: docs/traceability.md is refused",
                    code, 1, err)
        suite.check("legacy/aggregator: the move is a git mv inside docs",
                    f"git -C {os.path.join(root, 'docs')} mv traceability.md "
                    f"project/traceability.md" in err, True, err)
    finally:
        shutil.rmtree(root, ignore_errors=True)

    # The fixture above and the guard both rest on what the skill renders.
    with open(os.path.join(SKILLS, "constitution", "SKILL.md"),
              encoding="utf-8") as handle:
        rendered = handle.read().splitlines()
    suite.check("legacy/the constitution skill still writes the recognised headings",
                [line for line in KIT_CONSTITUTION.splitlines()
                 if line.startswith("#") and line not in rendered], [])


# --- every printed command is quoted for the shell ---------------------------

def printed_command(text, marker):
    """The one printed line that carries `marker`, split as a shell splits it."""
    lines = [line for line in text.splitlines() if marker in line]
    if len(lines) != 1:
        return lines
    return shlex.split(lines[0], comments=True)


def quoting_cases(suite):
    """A root with a space in it comes back as one argument of every command."""
    parent = os.path.realpath(tempfile.mkdtemp(prefix="scaffold-test-"))
    try:
        def project(name, *git_in):
            root = os.path.join(parent, name, "my project")
            for base in git_in:
                os.makedirs(os.path.join(root, base, ".git"))
            os.makedirs(root, exist_ok=True)
            return root

        root = project("no-git")
        code, _out, err = single(root)
        suite.check("quoting/git init: the run is refused", code, 1, err)
        suite.check("quoting/git init", printed_command(err, "git init"),
                    ["git", "init", root])

        root = project("fresh", "")
        code, out, err = single(root)
        suite.check("quoting/hooks: the run exits 0", code, 0, err)
        suite.check("quoting/git -C … config core.hooksPath",
                    printed_command(out, "core.hooksPath"),
                    ["git", "-C", root, "config", "core.hooksPath", ".githooks"])

        root = project("single-move", "")
        write(root, "docs/traceability.md", "# Kept\n")
        code, _out, err = single(root)
        suite.check("quoting/single move: the run is refused", code, 1, err)
        suite.check("quoting/mkdir -p and git -C … mv",
                    printed_command(err, " mv "),
                    ["mkdir", "-p", os.path.join(root, "docs", "project"), "&&",
                     "git", "-C", root, "mv", "docs/traceability.md",
                     "docs/project/traceability.md"])

        root = project("no-submodule", "", "core")
        code, _out, err = aggregator(root)
        suite.check("quoting/submodule: the run is refused", code, 1, err)
        suite.check("quoting/git -C … submodule add",
                    printed_command(err, "submodule add <"),
                    ["git", "-C", root, "submodule", "add",
                     "<docs-repository-url>", "docs"])

        root = project("inner-move", "", "docs", "core")
        write(root, "docs/traceability.md", "# Kept\n")
        code, _out, err = aggregator(root)
        suite.check("quoting/inner move: the run is refused", code, 1, err)
        suite.check("quoting/a git mv inside the corpus repository",
                    printed_command(err, " mv "),
                    ["mkdir", "-p", os.path.join(root, "docs", "project"), "&&",
                     "git", "-C", os.path.join(root, "docs"), "mv",
                     "traceability.md", "project/traceability.md"])

        root = project("crossing-move", "", "docs", "core")
        write(root, "methodology.md", "# Kept\n")
        code, _out, err = aggregator(root)
        suite.check("quoting/crossing move: the run is refused", code, 1, err)
        suite.check("quoting/a plain mv across the repository boundary",
                    printed_command(err, " mv "),
                    ["mkdir", "-p", os.path.join(root, "docs", "standards"), "&&",
                     "mv", os.path.join(root, "methodology.md"),
                     os.path.join(root, "docs", "standards", "methodology.md")])
    finally:
        shutil.rmtree(parent, ignore_errors=True)


# --- 7: every placeholder resolves, before any write --------------------------

def placeholder_cases(suite):
    for label, relative, injected in (
            ("a placeholder outside the closed set",
             "templates/corpus/guides/README.md.tmpl", "\n{{nope}}\n"),
            ("a placeholder the shape has no value for",
             "templates/root/AGENTS.single.md.tmpl", "\n{{code_dir}}\n"),
            ("a malformed placeholder",
             "templates/corpus/README.md.tmpl", "\n{{ project }}\n")):
        copy = os.path.realpath(tempfile.mkdtemp(prefix="scaffold-copy-"))
        root = repo()
        try:
            shutil.copy(SCRIPT, copy)
            shutil.copytree(TEMPLATES, os.path.join(copy, "templates"))
            with open(os.path.join(copy, relative), "a", encoding="utf-8") as fh:
                fh.write(injected)
            code, _out, err = scaffold("-r", root, "-s", "single", "-p", "Sample",
                                       script=os.path.join(copy, "scaffold.py"))
            suite.check(f"placeholder/{label} is refused", code, 1, err)
            suite.check(f"placeholder/{label} writes nothing", files(root), {})
        finally:
            shutil.rmtree(copy, ignore_errors=True)
            shutil.rmtree(root, ignore_errors=True)


# --- 8: no target outside --root ---------------------------------------------

def containment_cases(suite):
    outside = os.path.realpath(tempfile.mkdtemp(prefix="scaffold-outside-"))
    root = repo()
    try:
        os.symlink(outside, os.path.join(root, "docs"))
        code, _out, err = single(root)
        suite.check("containment/a docs/ that links out of the project is refused",
                    code, 1, err)
        suite.check("containment/nothing is written through the link",
                    os.listdir(outside), [])
        suite.check("containment/nothing is written in the project either",
                    files(root), {})
    finally:
        shutil.rmtree(root, ignore_errors=True)
        shutil.rmtree(outside, ignore_errors=True)

    root = repo("docs")
    try:
        for label, code_dir in (("a parent path", "../elsewhere"),
                                ("a nested path", "a/b"),
                                ("the corpus directory", "docs")):
            code, _out, err = scaffold("-r", root, "-s", "aggregator", "-p",
                                       "Sample", "-c", code_dir)
            suite.check(f"containment/--code-dir as {label} is refused",
                        code, 1, err)
        suite.check("containment/a refused --code-dir writes nothing",
                    files(root), {})
        code, _out, err = scaffold("-r", "relative/path", "-s", "single",
                                   "-p", "Sample")
        suite.check("containment/a relative --root is refused", code, 1, err)
    finally:
        shutil.rmtree(root, ignore_errors=True)


# --- 9, 10, 13: what a template may carry ------------------------------------

def template_cases(suite):
    found = templates()
    suite.check("templates/there is something to read", len(found) > 0, True)
    for label, pattern in REFERENCE_TOKENS + VALUE_TOKENS:
        suite.check(f"templates/no template carries {label}",
                    [rel for rel, text in found if pattern.search(text)], [])
    suite.check("templates/no path has a dot-prefixed component",
                [rel for rel, _text in found
                 if any(part.startswith(".") for part in rel.split(os.sep))], [])
    suite.check("templates/every file ends in .tmpl",
                [rel for rel, _text in found if not rel.endswith(".tmpl")], [])
    dot_dirs = [os.path.relpath(os.path.join(current, name), TEMPLATES)
                for current, dirs, _names in os.walk(TEMPLATES)
                for name in dirs if name.startswith(".")]
    suite.check("templates/no directory starts with a dot", dot_dirs, [])


# --- 11: the generated agent definitions -------------------------------------

def agent_cases(suite):
    with open(os.path.join(TEMPLATES, "fragments", "agent-rules.md.tmpl"),
              encoding="utf-8") as handle:
        fragment = handle.read()
    for label, extra, effort in (("no effort given", (), None),
                                 ("an effort given", ("-e", "sample"), "sample")):
        root = repo()
        try:
            single(root, "-T", "mcp__sample__query", *extra)
            rules = fragment.replace("{{project_root}}", root).rstrip("\n")
            for rel in AGENTS:
                with open(os.path.join(root, rel), encoding="utf-8") as handle:
                    text = handle.read()
                keys = frontmatter(text)
                name = os.path.basename(rel)[:-3]
                suite.check(f"agents/{name}, {label}: the frontmatter keys",
                            sorted(keys),
                            sorted(["name", "description", "omitClaudeMd", "tools"]
                                   + (["effort"] if effort else [])))
                suite.check(f"agents/{name}, {label}: named after its file",
                            keys.get("name"), name)
                suite.check(f"agents/{name}, {label}: no model line",
                            "model" in keys, False)
                suite.check(f"agents/{name}, {label}: the effort it was given",
                            keys.get("effort"), effort)
                tools = [tool.strip() for tool in keys.get("tools", "").split(",")]
                suite.check(f"agents/{name}, {label}: StructuredOutput is a tool",
                            "StructuredOutput" in tools, True, tools)
                suite.check(f"agents/{name}, {label}: the extra tool is appended",
                            tools[-1], "mcp__sample__query")
                suite.check(f"agents/{name}, {label}: carries the one rules block",
                            rules in text, True)
        finally:
            shutil.rmtree(root, ignore_errors=True)


# --- 12: the generated hooks --------------------------------------------------

def hook_cases(suite):
    root = repo("docs", "core")
    try:
        aggregator(root)
        for base in ("docs", "core"):
            for hook in HOOKS:
                suite.check(f"hooks/{base}/{hook} is executable",
                            os.access(os.path.join(root, base, hook), os.X_OK), True)
        suite.check("hooks/the aggregator root carries none",
                    os.path.exists(os.path.join(root, ".githooks")), False)

        commit_msg = os.path.join(root, "core", ".githooks", "commit-msg")
        message = os.path.join(root, "message.txt")
        for expected, messages in ((0, COMMITS_ACCEPTED), (1, COMMITS_REJECTED)):
            for text in messages:
                with open(message, "w", encoding="utf-8") as handle:
                    handle.write(text + "\n")
                proc = subprocess.run([commit_msg, message], capture_output=True,
                                      text=True, timeout=30)
                verb = "accepts" if expected == 0 else "rejects"
                suite.check(f"hooks/commit-msg {verb} {text[:48]!r}",
                            proc.returncode, expected, proc.stderr)

        proc = subprocess.run(["bash", "-n", os.path.join(
            root, "core", ".githooks", "pre-commit")], capture_output=True,
            text=True, timeout=30)
        suite.check("hooks/pre-commit parses", proc.returncode, 0, proc.stderr)
    finally:
        shutil.rmtree(root, ignore_errors=True)


# --- 14: the eight generators agree on where the corpus is -------------------

def location_cases(suite):
    for skill, (named, retired) in sorted(SKILL_PATHS.items()):
        with open(os.path.join(SKILLS, skill, "SKILL.md"), encoding="utf-8") as fh:
            text = fh.read()
        suite.check(f"location/{skill} carries the sentence exactly once",
                    text.count(LOCATION), 1)
        suite.check(f"location/{skill} names its corpus-relative paths",
                    [path for path in named if path not in text], [])
        suite.check(f"location/{skill} names no former default",
                    [path for path in retired if path in text], [])
    with open(os.path.join(SKILLS, "scaffold", "SKILL.md"), encoding="utf-8") as fh:
        suite.check("location/scaffold creates the layout and takes no sentence",
                    LOCATION in fh.read(), False)

    # The layout is drawn once, and each skill owns there what it names here.
    with open(os.path.join(os.path.dirname(SKILLS), "USAGE.md"),
              encoding="utf-8") as fh:
        usage = fh.read()
    drawings = re.findall(r"^```text\n(<project>/\n.*?)^```$", usage, re.S | re.M)
    suite.check("layout/the plugin's USAGE.md draws the layout exactly once",
                len(drawings), 1)
    lines = drawings[0].splitlines() if drawings else []
    for skill, names in sorted(LAYOUT_OWNERS.items()):
        for name in names:
            owned = [line for line in lines if name in line
                     and re.search(rf"(?<![\w-]){re.escape(skill)}(?![\w-])",
                                   line.split(name, 1)[1])]
            suite.check(f"layout/{name} is attributed to {skill}",
                        len(owned) >= 1, True)
    suite.check("layout/the sentence USAGE.md quotes is the skills' sentence",
                " ".join(line.lstrip("> ") for line in usage.splitlines()
                         if line.startswith(">")), LOCATION)


# --- every link a scaffolded document carries resolves -----------------------

LINK = re.compile(r"\]\(([^)#\s]+)(?:#[^)]*)?\)")
CONSTITUTION = os.path.join("docs", "AGENTS.md")
MAY_LINK_CONSTITUTION = {"AGENTS.md", os.path.join("docs", "README.md")}


def link_cases(suite):
    """A fresh scaffold links to nothing it did not create.

    The one exception is the constitution, which the `constitution` generator
    writes: the structural root file and the corpus README point at it, because
    pointing at it is their job.
    """
    for label, run, inner in (("single", single, ()),
                              ("aggregator", aggregator, ("docs", "core"))):
        root = repo(*inner)
        try:
            run(root)
            dangling = []
            for rel, data in sorted(files(root).items()):
                if not rel.endswith(".md"):
                    continue
                for target in LINK.findall(data.decode("utf-8")):
                    if "://" in target:
                        continue
                    resolved = os.path.normpath(
                        os.path.join(os.path.dirname(rel), target))
                    if resolved == CONSTITUTION and rel in MAY_LINK_CONSTITUTION:
                        continue
                    if not os.path.exists(os.path.join(root, resolved)):
                        dangling.append(f"{rel} -> {target}")
            suite.check(f"links/{label}: no document links to a file the "
                        f"scaffold does not create", dangling, [])
        finally:
            shutil.rmtree(root, ignore_errors=True)


# --- the docs-lint skeleton the sibling skill emits is Python ----------------

def doclint_case(suite):
    with open(os.path.join(SKILLS, "doclint", "SKILL.md"), encoding="utf-8") as fh:
        text = fh.read()
    fences = re.findall(r"^```python\n(.*?)^```$", text, re.S | re.M)
    suite.check("doclint/the reference gate and its suite are python fences",
                len(fences), 2)
    for number, source in enumerate(fences, 1):
        try:
            compile(source, f"doclint-fence-{number}", "exec")
            problem = None
        except SyntaxError as error:
            problem = f"line {error.lineno}: {error.msg}"
        suite.check(f"doclint/python fence {number} compiles", problem, None)
    # Shell stays an alias: a shell fence that grew logic is the parser coming back.
    for number, source in enumerate(
            re.findall(r"^```bash\n(.*?)^```$", text, re.S | re.M), 1):
        code = [line for line in source.splitlines()
                if line.strip() and not line.lstrip().startswith("#")]
        suite.check(f"doclint/shell fence {number} is an exec alias and no more",
                    (len(code), code[0].startswith("exec ") if code else False),
                    (1, True), code)


def main():
    suite = Suite()
    file_set_cases(suite)
    settings_cases(suite)
    no_overwrite_cases(suite)
    exclusive_create_case(suite)
    repository_cases(suite)
    legacy_cases(suite)
    quoting_cases(suite)
    placeholder_cases(suite)
    containment_cases(suite)
    template_cases(suite)
    agent_cases(suite)
    hook_cases(suite)
    location_cases(suite)
    link_cases(suite)
    doclint_case(suite)

    total = suite.passed + len(suite.failures)
    print(f"{suite.passed}/{total} passed")
    for line in suite.failures:
        print(f"  FAIL  {line}")
    return 1 if suite.failures else 0


if __name__ == "__main__":
    sys.exit(main())
