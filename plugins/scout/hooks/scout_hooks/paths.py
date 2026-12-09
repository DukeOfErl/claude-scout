"""Where scout's files live. Every path is derived from the environment passed in, so tests run
against temporary directories and a hook never guesses."""
import os
from dataclasses import dataclass
from typing import Mapping, Optional

STATE_FILES = ("state.json", "digest.md", "profile.json")


@dataclass(frozen=True)
class Paths:
    home: str
    state_dir: str
    default_state_dir: str
    config_dir: str
    data_dir: Optional[str]
    plugin_root: Optional[str]
    cache_dir: str

    def state(self, name):
        return os.path.join(self.state_dir, name)

    def display(self, path):
        """A path as the user would type it: ~/… when under home."""
        if path == self.home or path.startswith(self.home + os.sep):
            return "~" + path[len(self.home):]
        return path


def paths(env: Mapping[str, str]) -> Paths:
    home = env.get("HOME") or os.path.expanduser("~")
    default_state = os.path.join(home, ".scout")
    return Paths(
        home=home,
        state_dir=env.get("SCOUT_STATE_DIR") or default_state,
        default_state_dir=default_state,
        config_dir=env.get("CLAUDE_CONFIG_DIR") or os.path.join(home, ".claude"),
        data_dir=env.get("CLAUDE_PLUGIN_DATA") or None,
        plugin_root=env.get("CLAUDE_PLUGIN_ROOT") or None,
        cache_dir=os.path.join(home, ".cache", "scout"),
    )
