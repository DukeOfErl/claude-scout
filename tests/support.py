"""Shared test helpers: import path for the plugin's hook package, fixture locations."""
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLUGIN = os.path.join(REPO, "plugins", "scout")
HOOKS = os.path.join(PLUGIN, "hooks")
FIXTURES = os.path.join(REPO, "tests", "fixtures")

if HOOKS not in sys.path:
    sys.path.insert(0, HOOKS)
