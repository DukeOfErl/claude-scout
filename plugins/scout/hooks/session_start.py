"""SessionStart hook for scout (session-start-notice spec).

Runs at startup only. Tells Claude, as context, when a refresh or a suggestion is due, and gives it the
current project. Tells the user, within a three-line budget, what needs their attention. Always exits 0.
"""
import datetime
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from scout_hooks import safeio
    from scout_hooks.paths import paths as resolve_paths
    from scout_hooks.project import resolve_project, summary_hash
    from scout_hooks.record import Record
    from scout_hooks.render import (RANK_INFO, RANK_LEFTOVER, RANK_OPTION, RANK_PERSISTENCE, RANK_SILENCE,
                                    Notice, render)
    from scout_hooks.settings import effective_min_days
    UNAVAILABLE = None
except ImportError as exc:  # e.g. no fcntl on native Windows: stay quiet rather than fail every session
    UNAVAILABLE = exc

ACTIVE_DAYS_KEPT = 180
SILENCE_FLOOR = 7


def _date(value):
    try:
        return datetime.date.fromisoformat(str(value)[:10])
    except (TypeError, ValueError):
        return None


def _eligible(state):
    items = state.get("items")
    if not isinstance(items, list):
        return []
    return [item for item in items if isinstance(item, dict) and (
        item.get("status") == "shortlisted"
        or (item.get("status") == "new" and item.get("class") == "standard"))]


def _leftovers(p):
    found = []
    settings, status = safeio.load_json(os.path.join(p.config_dir, "settings.json"))
    hooks = settings.get("hooks") if isinstance(settings, dict) else None
    starts = hooks.get("SessionStart") if isinstance(hooks, dict) else None
    if status == safeio.OK and "scout/check-due.sh" in json.dumps(starts):
        found.append(f"the check-due.sh hook in {p.display(os.path.join(p.config_dir, 'settings.json'))}")
    skill = os.path.join(p.config_dir, "skills", "scout", "SKILL.md")
    text, status = safeio.read_text(skill, max_bytes=256 * 1024)
    if status == safeio.OK and any(line.strip() == "name: scout" for line in text.splitlines()[:10]):
        found.append(f"the skill in {p.display(os.path.dirname(skill))}")
    return found


def _manifest_options(p):
    if not p.plugin_root:
        return {}
    data, status = safeio.load_json(os.path.join(p.plugin_root, ".claude-plugin", "plugin.json"))
    if status != safeio.OK or not isinstance(data, dict):
        return {}
    options = data.get("userConfig") or {}
    return options if isinstance(options, dict) else {}


def _announce_new_options(p, record):
    options = _manifest_options(p)
    if "announced" not in record:
        record["announced"] = sorted(options)  # first run: the install dialog already showed them
        return
    pending = record.setdefault("pending_notices", [])
    for key in sorted(set(options) - set(record["announced"])):
        option = options[key] or {}
        title = option.get("title", key)
        description = option.get("description", "")
        pending.append({"key": f"option:{key}", "rank": RANK_OPTION, "daily": False,
                        "text": f"Scout: new setting \"{title}\": {description} "
                                "Change it in the plugin settings (/config)."})
        record["announced"].append(key)


def _pending_notices(record):
    notices = []
    for entry in record.get("pending_notices", []):
        if isinstance(entry, dict) and entry.get("text"):
            notices.append(Notice(str(entry.get("key", entry["text"])), int(entry.get("rank", RANK_INFO)),
                                  str(entry["text"]), bool(entry.get("daily", True))))
    return notices


def _drop_shown_pending(record, shown_keys):
    record["pending_notices"] = [e for e in record.get("pending_notices", [])
                                 if not (isinstance(e, dict) and e.get("key") in shown_keys)]


def build(payload, env, today):
    if not isinstance(payload, dict) or payload.get("source") != "startup":
        return {}
    p = resolve_paths(env)
    notices, context = [], []

    with Record(p) as rec:
        record = rec.data
        days = set(record.get("active_days", []))
        days.add(today.isoformat())
        record["active_days"] = sorted(days)[-ACTIVE_DAYS_KEPT:]
        _announce_new_options(p, record)

        failure = record.get("persist_failure")
        if isinstance(failure, dict):
            notices.append(Notice("persist", RANK_PERSISTENCE, daily=False, text=(
                f"Scout warning: state not committed since {failure.get('since', '?')} "
                f"({failure.get('reason', 'unknown reason')}). {failure.get('action', '')}").strip()))

        profile, profile_status = safeio.load_json(p.state("profile.json"))
        if profile_status == safeio.MISSING:
            notices = [Notice("setup", RANK_INFO, "Scout: installed. Run /scout:suggest to set up.")]
            message, shown = render(notices, record, today)
            rec.save()
            return {"systemMessage": message} if message else {}
        if profile_status != safeio.OK or not isinstance(profile, dict):
            notices.append(Notice("profile-unreadable", RANK_PERSISTENCE, text=(
                f"Scout warning: {p.display(p.state('profile.json'))} cannot be read ({profile_status}). "
                "Fix or restore it; scout will not run until it parses.")))
            profile = None

        found = _leftovers(p)
        if found:
            notices.append(Notice("leftover", RANK_LEFTOVER, text=(
                "Scout warning: 0.1.0 leftovers still active: " + "; ".join(found)
                + ". Remove them: see the README section \"Upgrading from 0.1.0\" at "
                "https://github.com/DukeOfErl/claude-scout#upgrading-from-010")))

        if p.state_dir != p.default_state_dir:
            context.append(f"Scout: the state directory is {p.state_dir}, not the default ~/.scout.")

        state, state_status = safeio.load_json(p.state("state.json"))
        state_ok = state_status in (safeio.OK, safeio.MISSING) and (state is None or isinstance(state, dict))
        if not state_ok:
            why = "invalid JSON" if state_status == safeio.INVALID else "not a readable regular file"
            commit = record.get("last_commit")
            fix = (f"Restore it with: git -C {p.display(p.state_dir)} checkout {commit} -- state.json"
                   if commit else "Fix or restore it by hand")
            notices.append(Notice("state-unreadable", RANK_PERSISTENCE, text=(
                f"Scout warning: {p.display(p.state('state.json'))} cannot be read ({why}). "
                f"{fix}; scout will not refresh until it parses.")))
            state = None
        state = state or {}

        if profile is not None and state_ok:
            min_days = effective_min_days(env, profile)
            if min_days.invalid_setting is not None:
                context.append(f"Scout: the days-between-suggestions setting {min_days.invalid_setting!r} "
                               f"is not a positive whole number; using the fallback of {min_days.value}.")
            if min_days.source == "profile":
                notices.append(Notice("setting-migrate", RANK_INFO, text=(
                    f"Scout: set \"Days between suggestions\" to {min_days.value} in the plugin settings (/config); until then scout uses {min_days.value} from profile.json.")))
            elif min_days.mismatch:
                notices.append(Notice("setting-mismatch", RANK_INFO, text=(
                    f"Scout: your \"Days between suggestions\" setting ({min_days.setting}) and profile.json "
                    f"({min_days.profile}) differ; scout uses {min_days.setting}. Once they match, the old "
                    "profile key is dropped.")))

            last_checked = _date(state.get("last_checked"))
            if last_checked is None or (today - last_checked).days >= 1:
                context.append("Scout: the daily refresh is due. At the first natural pause, say in one "
                               "sentence why, then start /scout:refresh.")

            eligible = _eligible(state)
            last_suggestion = _date(state.get("last_suggestion_date"))
            since = (today - last_suggestion).days if last_suggestion else None
            if eligible and (since is None or since >= min_days.value):
                context.append(
                    f"Scout: a suggestion is due (last one {since if since is not None else 'never'} days "
                    f"ago, minimum {min_days.value} days; {len(eligible)} eligible items). Look for a stage "
                    "match or a lull this session and follow /scout:suggest's timing rules.")

            if eligible:
                record.setdefault("first_eligible", today.isoformat())
                reference = max(d for d in (last_suggestion, _date(record["first_eligible"])) if d)
                active = [d for d in record["active_days"] if _date(d) and _date(d) > reference]
                if len(active) >= max(SILENCE_FLOOR, 2 * min_days.value):
                    notices.append(Notice("silence", RANK_SILENCE, text=(
                        f"Scout warning: {len(eligible)} items eligible, none offered for {len(active)} "
                        "active days. Run /scout:suggest.")))
            else:
                record.pop("first_eligible", None)

            project = resolve_project(payload.get("cwd") or os.getcwd())
            if project:
                source, digest = summary_hash(project)
                if digest:
                    context.append(f"Scout: project {project}; summary source {source}, summary hash {digest}.")
                else:
                    context.append(f"Scout: project {project}; no CLAUDE.md or README.md to summarise.")

        notices.extend(_pending_notices(record))
        message, shown = render(notices, record, today)
        _drop_shown_pending(record, set(shown))
        rec.save()

    output = {}
    if message:
        output["systemMessage"] = message
    if context:
        output["hookSpecificOutput"] = {"hookEventName": "SessionStart",
                                        "additionalContext": "\n".join(context)}
    return output


def main():
    if UNAVAILABLE is not None:
        return 0
    try:
        payload = json.loads(sys.stdin.read() or "{}")
        output = build(payload, os.environ, datetime.date.today())
        if output:
            print(json.dumps(output))
    except Exception as exc:  # a hook must never fail the session
        print(f"scout session_start: {type(exc).__name__}: {exc}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
