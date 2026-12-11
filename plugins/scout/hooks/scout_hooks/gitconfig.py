"""Read a repository's own git config as data, and check it against an allowlist.

Scout runs git outside the sandbox. A repository's config can name programs git will run
(core.fsmonitor, filter drivers, include of another file, and more), and it can redirect pushes
(pushurl, insteadOf). So before any git process starts, the config is parsed here, without git,
and any section or key outside the short list a scout-only repository needs is refused by name.
The cost of a false refusal is a warning naming the key; the cost of a missed one is code execution.
"""
import re

# (section, subsection or "*") -> allowed keys. Names are lower-case; subsections are case-sensitive.
ALLOWED = {
    ("core", None): {"repositoryformatversion", "filemode", "bare", "logallrefupdates",
                     "ignorecase", "precomposeunicode", "symlinks"},
    ("remote", "origin"): {"url", "fetch"},
    ("branch", "*"): {"remote", "merge", "vscode-merge-base"},  # VS Code writes the last one
    ("pull", None): {"rebase"},
    ("user", None): {"name", "email"},
    ("extensions", None): {"objectformat"},
}

_SECTION = re.compile(r'^\[\s*([A-Za-z0-9.-]+)(?:\s+"((?:[^"\\]|\\.)*)")?\s*\]\s*(?:[#;].*)?$')
_KEY = re.compile(r"^([A-Za-z][A-Za-z0-9-]*)\s*(?:=.*)?$")


def entries(text):
    """Yield (section, subsection, key) for every key in the config text.

    Raises ValueError on a line this reader does not understand; the caller treats that as a refusal.
    """
    section = subsection = None
    continued = False
    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if continued:
            continued = line.endswith("\\")
            continue
        if not line or line[0] in "#;":
            continue
        match = _SECTION.match(line)
        if match:
            name, sub = match.group(1), match.group(2)
            if sub is None and "." in name:  # deprecated [section.subsection] form
                name, sub = name.split(".", 1)
            section, subsection = name.lower(), sub
            continue
        match = _KEY.match(line)
        if match and section is not None:
            continued = line.endswith("\\")
            yield section, subsection, match.group(1).lower()
            continue
        raise ValueError(f"line {number}")


def disallowed(text):
    """Return the first disallowed 'section.[sub.]key' (or a parse problem), or None if all are allowed."""
    try:
        for section, subsection, key in entries(text):
            allowed = ALLOWED.get((section, subsection))
            if allowed is None and subsection is not None:
                allowed = ALLOWED.get((section, "*"))
            if allowed is None or key not in allowed:
                return ".".join(part for part in (section, subsection, key) if part)
    except ValueError as exc:
        return f"(unreadable config {exc})"
    return None
