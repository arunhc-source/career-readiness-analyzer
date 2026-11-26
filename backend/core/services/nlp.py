"""Lightweight NLP skill extraction (pseudocode step 4: "Extract skills using NLP").

The extractor normalises text and does boundary-aware phrase matching against the
skill taxonomy stored in the database (name + aliases). It has no heavy model
dependency, so it is fast, deterministic and easy to explain in a viva. It can be
swapped for spaCy / transformer based NER later (see docs/FUTURE_ENHANCEMENTS.md).
"""
import re
from functools import lru_cache

# Characters that may legitimately be part of a skill token (c++, c#, node.js ...).
_LEFT = r"(?<![A-Za-z0-9+#])"
_RIGHT = r"(?![A-Za-z0-9+#])"


def normalize_text(text: str) -> str:
    text = text.replace("\u00a0", " ")
    text = re.sub(r"[\u2010-\u2015]", "-", text)      # unicode dashes -> '-'
    text = re.sub(r"[ \t]+", " ", text)
    return text


@lru_cache(maxsize=2048)
def _compile(term: str):
    flags = 0 if len(term) <= 2 else re.IGNORECASE      # 'C' must be an upper-case token
    pattern = _LEFT + re.escape(term).replace(r"\ ", r"\s+") + _RIGHT
    return re.compile(pattern, flags)


def extract_skills(text: str, skills):
    """Return the list of Skill objects whose name/alias occurs in ``text``."""
    text = normalize_text(text or "")
    found = []
    for skill in skills:
        if any(_compile(term).search(text) for term in skill.terms()):
            found.append(skill)
    return found
