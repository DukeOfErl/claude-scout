"""User-facing lines: one grammar, a three-line budget, once per day (session-start-notice spec)."""
import unicodedata
from dataclasses import dataclass

BUDGET = 3
YELLOW, CYAN, RESET = "\033[33m", "\033[36m", "\033[0m"

# Lower ranks are shown first.
RANK_PERSISTENCE = 0
RANK_SOURCE_FAIL = 1
RANK_LEFTOVER = 2
RANK_GAP = 3
RANK_SILENCE = 4
RANK_OPTION = 5
RANK_INFO = 6


def strip_controls(text):
    """Remove control characters, so text from state or sources cannot drive the terminal."""
    return "".join(ch for ch in str(text) if unicodedata.category(ch) != "Cc")


@dataclass
class Notice:
    key: str
    rank: int
    text: str
    daily: bool = True

    @property
    def colour(self):
        if self.text.startswith("Scout warning:"):
            return YELLOW
        if self.text.startswith("Scout refresh:"):
            return CYAN
        return ""


def render(notices, record, today):
    """Choose what to show today, mark it shown, and return the message text (or '')."""
    shown = record.setdefault("shown", {})
    day = today.isoformat()
    due = [n for n in notices if not (n.daily and shown.get(n.key) == day)]
    due.sort(key=lambda n: n.rank)  # stable: equal ranks keep their order
    visible, hidden = due[:BUDGET], due[BUDGET:]
    lines = []
    for notice in visible:
        if notice.daily:
            shown[notice.key] = day
        text = strip_controls(notice.text)
        lines.append(f"{notice.colour}{text}{RESET}" if notice.colour else text)
    if hidden:
        lines.append(f"Scout: {len(hidden)} more, see /scout:status")
    return "\n".join(lines), [n.key for n in visible]
