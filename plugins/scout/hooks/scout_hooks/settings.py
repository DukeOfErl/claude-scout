"""The cadence setting: plugin option first, then the 0.1.0 profile key, then 7 (user-settings spec)."""
import math
from dataclasses import dataclass
from typing import Optional

DEFAULT_MIN_DAYS = 7
OPTION_ENV = "CLAUDE_PLUGIN_OPTION_MIN_DAYS_BETWEEN_SUGGESTIONS"


def _positive_int(value):
    """Return (int, 'ok'), (None, 'unset') or (None, 'invalid')."""
    if value is None or (isinstance(value, str) and not value.strip()):
        return None, "unset"
    if isinstance(value, bool):
        return None, "invalid"
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None, "invalid"
    if not math.isfinite(number) or number != int(number) or number < 1:
        return None, "invalid"
    return int(number), "ok"


@dataclass
class MinDays:
    value: int
    source: str  # setting | profile | default
    setting: Optional[int]
    profile: Optional[int]
    invalid_setting: Optional[str]

    @property
    def mismatch(self):
        return self.setting is not None and self.profile is not None and self.setting != self.profile


def effective_min_days(env, profile):
    raw = env.get(OPTION_ENV)
    setting, setting_status = _positive_int(raw)
    user = (profile or {}).get("user") if isinstance(profile, dict) else None
    profile_value, _ = _positive_int((user or {}).get("min_days_between_suggestions"))
    invalid = raw if setting_status == "invalid" else None
    if setting is not None:
        return MinDays(setting, "setting", setting, profile_value, None)
    if profile_value is not None:
        return MinDays(profile_value, "profile", None, profile_value, invalid)
    return MinDays(DEFAULT_MIN_DAYS, "default", None, None, invalid)
