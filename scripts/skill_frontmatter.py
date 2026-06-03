"""Frontmatter parser for Waza skill files.

Used by both `verify_skills.py` (validation pipeline) and `build_metadata.py`
(codegen). Kept dependency-free (stdlib only) so first-run install does not
require pip.

Waza frontmatter is intentionally tiny: top-level scalars `name`,
`description`, `when_to_use`, `dispatch_intent`. The legacy `metadata.version`
field is rejected by the verifier (single source of truth is the top-level
VERSION file).
"""

from __future__ import annotations

import ast


def fail(message: str) -> None:
    """Raise a uniform error for malformed frontmatter."""
    raise ValueError(message)


def parse_frontmatter(text: str) -> dict[str, str]:
    """Parse a tiny YAML-ish frontmatter block into a dict of scalars.

    The block must be delimited by `---` lines at the very start of the file.
    Only top-level `key: value` scalar pairs are supported. Values may be
    quoted (single or double); quotes are stripped via ``ast.literal_eval``
    when present, otherwise the raw stripped value is used.
    """
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        fail("frontmatter must start with '---'")

    result: dict[str, str] = {}
    closed = False
    for line in lines[1:]:
        if line.strip() == "---":
            closed = True
            break
        # Skip blank lines and comments inside the block.
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if ":" not in line:
            fail(f"invalid frontmatter line (missing ':'): {line!r}")
        key, _, value = line.partition(":")
        key = key.strip()
        value = value.strip()
        if not key:
            fail(f"invalid frontmatter line (empty key): {line!r}")
        # Strip surrounding quotes safely; fall back to the raw value when the
        # quoted form is not a valid Python literal.
        if value and value[0] in "\"'":
            try:
                value = ast.literal_eval(value)
            except (ValueError, SyntaxError):
                pass
        result[key] = value

    if not closed:
        fail("frontmatter must end with '---'")

    return result


def parse_when_to_use_keywords(value: str) -> list[str]:
    """Split a `when_to_use` string into normalized, de-duplicated keywords.

    Keywords are comma-separated; surrounding whitespace is trimmed, empties
    are dropped, and order is preserved while removing duplicates.
    """
    keywords: list[str] = []
    seen: set[str] = set()
    for raw in value.split(","):
        keyword = raw.strip()
        if not keyword:
            continue
        # Preserve first-seen order while removing duplicates.
        if keyword not in seen:
            seen.add(keyword)
            keywords.append(keyword)
    return keywords
