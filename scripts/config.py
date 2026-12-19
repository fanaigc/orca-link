"""Inspect local Orca agents/models and atomically edit validated tier and legacy role profiles."""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile

try:
    from scripts import status as st
except ImportError:
    import status as st

EXAMPLE_PATH = os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "config", "models.example.json")
)
MODELS_TIMEOUT = 45


class ConfigError(RuntimeError):
    """Structured domain error carrying machine-readable details."""

    def __init__(self, code, details=None):
        super().__init__(code)
        self.code = code
        self.details = details or {}


def validate_worktree_selector(selector, parser):
    if selector is not None and (not selector.strip() or selector.startswith("-")):
        parser.error("invalid worktree selector")


def parse_project_worktree(selector, parser):
    validate_worktree_selector(selector, parser)
    path = (selector or "").removeprefix("path:")
    if not os.path.isabs(path) or selector != "path:" + path:
        parser.error("project scope requires --worktree path:/absolute/project")
    return os.path.normpath(path)


def resolve_scope_target(scope, worktree, parser):
    project_path = parse_project_worktree(worktree, parser) if scope == "project" else None
    global_path, project_cfg_path = st.config_paths(project_path)
    return project_cfg_path if scope == "project" else global_path


def read_scope_file(cfg_path, scope):
    if not os.path.exists(cfg_path):
        return {}, {}
    try:
        with open(cfg_path, encoding="utf-8") as fh:
            raw = json.load(fh)
    except (OSError, ValueError):
        raise ConfigError(f"invalid_{scope}_config", {"path": cfg_path})
    try:
        return st.validate_config_data(raw, scope, path=cfg_path)
    except st.ConfigValidationError as exc:
        raise ConfigError(exc.code, exc.details)
    except RuntimeError as exc:
        raise ConfigError(str(exc))


def canonical_payload(defaults, agents, scope):
    payload = {}
    clean_defaults = {role: defaults[role] for role in st.ROLES if role in defaults}
    if clean_defaults:
        payload["defaults"] = clean_defaults
    clean_agents = {}
    for agent_id, slots in agents.items():
        if not slots:
            continue
        clean_slots = {}
        for slot in st.AGENT_SLOTS:
            if slot not in slots:
                continue
            spec = slots[slot]
            entry = {"model": spec["model"]}
            if spec.get("effort") is not None:
                entry["effort"] = spec["effort"]
            clean_slots[slot] = entry
        if clean_slots:
            clean_agents[agent_id] = clean_slots
    if clean_agents:
        payload["agents"] = clean_agents
    try:
        st.validate_config_data(payload, scope)
    except st.ConfigValidationError as exc:
        raise ConfigError(exc.code, exc.details)
    except RuntimeError as exc:
        raise ConfigError(str(exc))
    return payload


def atomic_write_json(cfg_path, payload):
    parent = os.path.dirname(os.path.abspath(cfg_path))
    os.makedirs(parent, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=parent, prefix=".orca-link-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as tmp:
            json.dump(payload, tmp, indent=2, ensure_ascii=False)
            tmp.write("\n")
            tmp.flush()
            os.fsync(tmp.fileno())
        os.replace(tmp_name, cfg_path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def fetch_installed():
    return [a["id"] for a in st.read("agent", "installed", *st.LOCAL)["agents"]]


def fetch_models(agent_id, worktree=None):
    args = ["agent", "models", *st.LOCAL, "--agent", agent_id]
    if worktree:
        args.extend(["--worktree", worktree])
    data = st.read(*args, timeout=MODELS_TIMEOUT)
    projected = []
    for model in data.get("models") or []:
        efforts = [
            e["value"]
            for e in (model.get("efforts") or [])
            if isinstance(e, dict) and isinstance(e.get("value"), str)
        ]
        item = {
            "id": model.get("id"),
            "label": model.get("label"),
            "default": bool(model.get("isDefault")),
            "efforts": efforts,
        }
        if model.get("defaultEffort") is not None:
            item["defaultEffort"] = model.get("defaultEffort")
        desc = (model.get("description") or "").strip()
        if desc:
            item["description"] = desc[:77] + "..." if len(desc) > 80 else desc
        projected.append(item)
    return {
        "agent": data.get("agent") or agent_id,
        "origin": data.get("origin"),
        "models": projected,
    }


def suggest_models(catalog_models, needle, limit=5):
    low = needle.lower()
    tokens = [tok for tok in re.split(r"[-_/.\s]+", low) if tok]
    scored = []
    for model in catalog_models:
        mid = str(model.get("id") or "")
        lbl = str(model.get("label") or "")
        hay = f"{mid} {lbl}".lower()
        if low in hay:
            score = 2
        elif tokens and any(tok in hay for tok in tokens):
            score = 1
        else:
            continue
        if mid:
            scored.append((score, mid))
    scored.sort(key=lambda pair: (-pair[0], pair[1]))
    seen = []
    for _, mid in scored:
        if mid not in seen:
            seen.append(mid)
            if len(seen) >= limit:
                break
    return seen


def cmd_show(args, parser):
    validate_worktree_selector(args.worktree, parser)
    project_path = None
    if args.worktree is not None:
        raw_path = args.worktree.removeprefix("path:")
        if args.worktree == "path:" + raw_path and os.path.isabs(raw_path):
            project_path = os.path.normpath(raw_path)
        else:
            parser.error("show with --worktree requires path:/absolute/project")
    global_path, project_cfg_path = st.config_paths(project_path)
    files = {"global": {"path": global_path, "exists": os.path.isfile(global_path)}}
    if project_cfg_path:
        files["project"] = {"path": project_cfg_path, "exists": os.path.isfile(project_cfg_path)}

    def read_config():
        merged_defaults, merged_agents = st.load_profile_config(project_path)
        defaults_view = {
            role: {"agent": agent_id, "source": scope}
            for role, (agent_id, scope) in merged_defaults.items()
        }
        agents_view = {}
        for agent_id, slots in merged_agents.items():
            agents_view[agent_id] = {
                slot: {"model": spec["model"], "effort": spec["effort"], "source": scope}
                for slot, (spec, scope) in slots.items()
            }
        return {"defaults": defaults_view, "agents": agents_view}

    report = st.collect({
        "files": lambda: files,
        "installed": fetch_installed,
        "config": read_config,
    })
    if "installed" in report and "config" in report:
        installed_set = set(report["installed"])
        configured_agents = set(report["config"]["agents"].keys())
        default_agents = {entry["agent"] for entry in report["config"]["defaults"].values()}
        report["unconfiguredInstalled"] = [a for a in report["installed"] if a not in configured_agents]
        report["missingConfiguredAgents"] = sorted((configured_agents | default_agents) - installed_set)
    return {"ok": "errors" not in report, **report}


def cmd_models(args, parser):
    validate_worktree_selector(args.worktree, parser)
    if not st.valid_token(args.agent, st.ID_RE):
        parser.error("invalid agent ID")
    catalog = fetch_models(args.agent, args.worktree)
    all_models = catalog["models"]
    filtered = all_models
    if args.query:
        q = args.query.strip().lower()
        if q:
            filtered = [
                m for m in all_models
                if q in str(m.get("id") or "").lower()
                or q in str(m.get("label") or "").lower()
                or q in str(m.get("description") or "").lower()
            ]
    return {
        "ok": True,
        "agent": catalog["agent"],
        "origin": catalog["origin"],
        "total": len(all_models),
        "count": len(filtered),
        "models": filtered,
    }


def cmd_set(args, parser):
    validate_worktree_selector(args.worktree, parser)
    if not st.valid_token(args.agent, st.ID_RE):
        parser.error("invalid agent ID")
    if args.slot is None and args.default_role is None:
        parser.error("specify --slot and/or --default-role")
    if args.slot is None and (args.model is not None or args.effort is not None or args.clear_effort):
        parser.error("--model, --effort and --clear-effort require --slot")
    if args.slot is not None and args.model is None and args.effort is None and not args.clear_effort:
        parser.error("--slot requires --model, --effort, or --clear-effort")
    if args.model is not None and not st.valid_token(args.model):
        parser.error("invalid model ID")
    if args.effort is not None and not st.valid_token(args.effort):
        parser.error("invalid effort value")

    target_path = resolve_scope_target(args.scope, args.worktree, parser)
    defaults, agents = read_scope_file(target_path, args.scope)
    updated = {}

    if args.slot is not None:
        existing_slot = agents.get(args.agent, {}).get(args.slot)
        if args.model is not None:
            target_model = args.model
            target_effort = args.effort if args.effort is not None else None
        else:
            if not existing_slot:
                raise ConfigError("model_required", {"agent": args.agent, "slot": args.slot})
            target_model = existing_slot["model"]
            target_effort = None if args.clear_effort else args.effort

        if not args.no_verify:
            catalog = fetch_models(args.agent, args.worktree)
            match = next((m for m in catalog["models"] if m["id"] == target_model), None)
            if match is None:
                raise ConfigError(
                    "unknown_model",
                    {
                        "agent": args.agent,
                        "model": target_model,
                        "suggestions": suggest_models(catalog["models"], target_model),
                    },
                )
            if target_effort is not None:
                allowed = match["efforts"]
                if not allowed:
                    raise ConfigError(
                        "effort_not_supported_for_model",
                        {"agent": args.agent, "model": target_model, "allowedEfforts": []},
                    )
                if target_effort not in allowed:
                    raise ConfigError(
                        "unsupported_effort",
                        {
                            "agent": args.agent,
                            "model": target_model,
                            "effort": target_effort,
                            "allowedEfforts": allowed,
                        },
                    )

        agents.setdefault(args.agent, {})[args.slot] = {"model": target_model, "effort": target_effort}
        updated["slot"] = {
            "agent": args.agent,
            "slot": args.slot,
            "model": target_model,
            "effort": target_effort,
        }

    if args.default_role is not None:
        if not args.no_verify:
            installed = fetch_installed()
            if args.agent not in installed:
                raise ConfigError("agent_not_installed", {"agent": args.agent, "installed": installed})
        defaults[args.default_role] = args.agent
        updated["defaultRole"] = {"role": args.default_role, "agent": args.agent}

    payload = canonical_payload(defaults, agents, args.scope)
    atomic_write_json(target_path, payload)
    return {
        "ok": True,
        "scope": args.scope,
        "path": target_path,
        "verified": not args.no_verify,
        "updated": updated,
        "config": payload,
    }


def cmd_unset(args, parser):
    validate_worktree_selector(args.worktree, parser)
    if args.slot is not None and args.agent is None:
        parser.error("--slot requires --agent")
    if args.agent is not None and args.slot is None:
        parser.error("--agent requires --slot")
    if args.slot is None and args.default_role is None:
        parser.error("specify --agent + --slot and/or --default-role")
    if args.agent is not None and not st.valid_token(args.agent, st.ID_RE):
        parser.error("invalid agent ID")

    target_path = resolve_scope_target(args.scope, args.worktree, parser)
    if not os.path.exists(target_path):
        return {"ok": True, "scope": args.scope, "path": target_path, "removed": False, "config": {}}

    defaults, agents = read_scope_file(target_path, args.scope)
    removed = False
    if args.slot is not None and args.agent in agents and args.slot in agents[args.agent]:
        del agents[args.agent][args.slot]
        if not agents[args.agent]:
            del agents[args.agent]
        removed = True
    if args.default_role is not None and args.default_role in defaults:
        del defaults[args.default_role]
        removed = True

    payload = canonical_payload(defaults, agents, args.scope)
    if removed:
        atomic_write_json(target_path, payload)
    return {"ok": True, "scope": args.scope, "path": target_path, "removed": removed, "config": payload}


def cmd_init(args, parser):
    validate_worktree_selector(args.worktree, parser)
    target_path = resolve_scope_target(args.scope, args.worktree, parser)
    if os.path.exists(target_path) and not args.force:
        raise ConfigError("config_already_exists", {"path": target_path})
    if args.empty:
        payload = {}
    else:
        defaults, agents = read_scope_file(EXAMPLE_PATH, "example")
        payload = canonical_payload(defaults, agents, args.scope)
    atomic_write_json(target_path, payload)
    return {
        "ok": True,
        "scope": args.scope,
        "path": target_path,
        "source": "empty" if args.empty else "example",
        "config": payload,
    }


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    sub = parser.add_subparsers(dest="command", required=True)

    p_show = sub.add_parser("show", help="Show installed agents and merged model config (read-only)")
    p_show.add_argument("--worktree", help="Optional project selector path:/absolute/project")

    p_models = sub.add_parser("models", help="List live models and supported efforts for one agent")
    p_models.add_argument("--agent", required=True, help="Agent ID from orca agent installed")
    p_models.add_argument("--worktree", help="Optional worktree selector passed to orca agent models")
    p_models.add_argument("--query", help="Case-insensitive filter on model ID, label, or description")

    p_set = sub.add_parser("set", help="Validate and set an agent slot or default role")
    p_set.add_argument("--scope", choices=("global", "project"), default="global")
    p_set.add_argument("--worktree", help="Required path:/absolute/project for --scope project")
    p_set.add_argument("--agent", required=True, help="Target Orca agent ID")
    p_set.add_argument("--slot", choices=st.AGENT_SLOTS, help="Agent slot (default, deep or legacy role)")
    p_set.add_argument("--model", help="Provider model ID")
    effort_group = p_set.add_mutually_exclusive_group()
    effort_group.add_argument("--effort", help="Effort/thinking level")
    effort_group.add_argument("--clear-effort", action="store_true", help="Remove effort from an existing slot")
    p_set.add_argument("--default-role", choices=st.ROLES, help="Set defaults.<role> = agent")
    p_set.add_argument("--no-verify", action="store_true", help="Skip live orca agent checks")

    p_unset = sub.add_parser("unset", help="Remove a slot or default role from local config")
    p_unset.add_argument("--scope", choices=("global", "project"), default="global")
    p_unset.add_argument("--worktree", help="Required path:/absolute/project for --scope project")
    p_unset.add_argument("--agent", help="Target Orca agent ID (with --slot)")
    p_unset.add_argument("--slot", choices=st.AGENT_SLOTS, help="Slot to remove")
    p_unset.add_argument("--default-role", choices=st.ROLES, help="Remove defaults.<role>")

    p_init = sub.add_parser("init", help="Create a local config from models.example.json or empty {}")
    p_init.add_argument("--scope", choices=("global", "project"), default="global")
    p_init.add_argument("--worktree", help="Required path:/absolute/project for --scope project")
    p_init.add_argument("--empty", action="store_true", help="Initialize with an empty {} file")
    p_init.add_argument("--force", action="store_true", help="Overwrite an existing config file")
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    handlers = {
        "show": cmd_show,
        "models": cmd_models,
        "set": cmd_set,
        "unset": cmd_unset,
        "init": cmd_init,
    }
    try:
        return handlers[args.command](args, parser)
    except ConfigError as exc:
        return {"ok": False, "error": exc.code, **exc.details}
    except (OSError, subprocess.TimeoutExpired, ValueError, KeyError,
            TypeError, AttributeError, RuntimeError) as exc:
        code = str(exc) if isinstance(exc, RuntimeError) else type(exc).__name__
        return {"ok": False, "error": code}


if __name__ == "__main__":
    result = main()
    print(json.dumps(result, ensure_ascii=False))
    sys.exit(0 if result.get("ok") else 1)
