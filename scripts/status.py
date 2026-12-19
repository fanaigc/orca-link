"""Read-only Orca capacity, assignment recovery and shared spec lookup. No chat bodies."""
import argparse
import hashlib
import json
import math
import os
import re
import secrets
import stat
import subprocess
import sys
import time

LOCAL = ("--environment", "local")
ROLES = ("explore", "architect", "review", "implement")
TIERS = ("default", "deep")
MODES = ("readonly", "spec", "code")
AGENT_SLOTS = (*TIERS, *ROLES)
ID_RE = re.compile(r"[a-zA-Z0-9_][a-zA-Z0-9_-]*")
TASK_RE = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}")
VALUE_RE = re.compile(r"[^\s\x00-\x1f\x7f]+")
CLI = os.getenv("ORCA_CLI_COMMAND") or (
    "orca-dev" if os.getenv("ORCA_DEV_REPO_ROOT") else
    "orca-ide" if sys.platform.startswith("linux") else "orca"
)


class ConfigValidationError(RuntimeError):
    """Structured config validation error without echoing secret values."""

    def __init__(self, code, details=None):
        super().__init__(code)
        self.code = code
        self.details = details or {}


def norm_path(path):
    return os.path.realpath(path)


def read(*args, timeout=20):
    proc = subprocess.run([CLI, *args, "--json"], capture_output=True, timeout=timeout)
    if not proc.stdout.strip():
        raise RuntimeError(f"empty_response_exit_{proc.returncode}")
    data = json.loads(proc.stdout)
    if proc.returncode or not data.get("ok"):
        raise RuntimeError((data.get("error") or {}).get("code", "orca_error"))
    return data["result"]


def quotas(limits, now):
    result = {}
    for provider, info in limits.items():
        if not isinstance(info, dict) or info.get("error"):
            continue
        updated = info.get("updatedAt")
        if type(updated) not in (int, float) or not 0 <= now - updated <= 900_000:
            continue
        windows = info.get("buckets") or [info.get(k) for k in ("session", "weekly", "monthly")]
        for window in windows:
            if not isinstance(window, dict):
                continue
            used, reset = window.get("usedPercent"), window.get("resetsAt")
            if type(used) not in (int, float) or not 0 <= used <= 100:
                continue
            if type(reset) not in (int, float) or not now < reset < math.inf:
                continue
            result.setdefault(provider, []).append({
                "pool": window.get("group") or window.get("name"),
                "minutes": window.get("windowMinutes"),
                "remainingPct": round(100 - used, 2), "resetMs": reset,
                "resetInMin": math.ceil((reset - now) / 60000),
            })
    return result


def snapshot(worktree):
    # account list is host-only; Orca rejects --environment on this command.
    queries = {
        "installed": lambda: [a["id"] for a in read("agent", "installed", *LOCAL)["agents"]],
        "quota": lambda: quotas(read("account", "list")["rateLimits"], time.time() * 1000),
    }
    if worktree:
        def sessions():
            data = read("agent", "list", *LOCAL, "--worktree", worktree)
            fields = ("agent", "kind", "title", "state", "orcaSessionId", "worktreeId", "model", "effort")
            return {"truncated": data.get("truncated"), "items": [
                {k: a.get(k) for k in fields} for a in data["agents"]
            ]}
        queries["sessions"] = sessions
    return collect(queries)


def collect(queries, output=None):
    if output is None:
        output = {}
    for name, query in queries.items():
        try:
            output[name] = query()
        except ConfigValidationError as exc:
            output.setdefault("errors", {})[name] = (
                {"code": exc.code, **exc.details} if exc.details else exc.code
            )
        except (OSError, subprocess.TimeoutExpired, ValueError, KeyError,
                TypeError, AttributeError, RuntimeError) as exc:
            output.setdefault("errors", {})[name] = (
                str(exc) if isinstance(exc, RuntimeError) else type(exc).__name__)
    return output


def in_project(item, path):
    view = item.get("projection") or {}
    host = (view.get("host") or {}).get("kind")
    workspace = ((view.get("workspace") or {}).get("id")
                 or (item.get("resource") or {}).get("worktreeId")
                 or (item.get("worker") or {}).get("worktreeId"))
    if host not in (None, "local") or not isinstance(workspace, str):
        return False
    workspace_path = workspace.partition("::")[2]
    return bool(workspace_path) and norm_path(workspace_path) == norm_path(path)


def workers(path, run):
    args = ("--run", run) if run else ()
    data = read("orchestration", "worker-list", *LOCAL, *args, "--full")
    all_rows = [w for w in data["workers"] if not run or w["runId"] == run]
    rows = [w for w in all_rows if in_project(w, path)]
    in_runs = {w["runId"] for w in rows}
    cross_runs = sorted({
        w["runId"] for w in all_rows
        if w["runId"] in in_runs and not in_project(w, path)
    })
    titles = {}
    if run and rows:
        tasks = read("orchestration", "task-list", *LOCAL, "--run", run)
        titles = {t["id"]: (t.get("title") or t.get("task_title")) for t in tasks["tasks"]}
    items = []
    for row in rows[:10]:
        item = {k: row[k] for k in ("runId", "taskId", "dispatchId", "dispatchStatus")}
        provider = (row.get("projection") or {}).get("provider") or {}
        item.update(title=titles.get(row["taskId"]), agent=provider.get("id"),
                    model=provider.get("model"))
        items.append(item)
    result = {
        "items": items,
        "scope": (data.get("scope") or {}).get("source"),
        "truncated": len(rows) > 10 or bool(data["page"].get("nextCursor")
                                            or data["page"].get("hasMore")),
    }
    if cross_runs:
        result["crossWorktreeRuns"] = cross_runs
    return result


def recover(path, topic):
    """Read-only hints. Never bind a Run or choose between competing heads."""
    page = workers(path, None)
    rows = page["items"]
    cross_runs = set(page.get("crossWorktreeRuns") or ())
    runs = list(dict.fromkeys(row["runId"] for row in rows))
    incomplete = page["truncated"] or page["scope"] != "all" or len(runs) > 4
    candidates = []
    for run in runs[:4]:
        if not valid_token(run, ID_RE):
            raise RuntimeError("invalid_run")
        tasks = read("orchestration", "task-list", *LOCAL, "--run", run)
        incomplete |= bool((tasks.get("page") or {}).get("hasMore")
                           or (tasks.get("page") or {}).get("nextCursor"))
        titles = {t["id"]: t.get("title") or t.get("task_title") or "" for t in tasks["tasks"]}
        for row in rows:
            if row["runId"] != run:
                continue
            title = titles.get(row["taskId"], "")
            incomplete |= not title
            if topic.casefold() in title.casefold():
                candidates.append(dict(row, title=title))
    result = {"candidates": candidates, "incomplete": incomplete, "scope": page["scope"]}
    if incomplete:
        result["hint"] = (
            "Current chat is bound to one Run; check the receipt or use --run RUN."
            if page["scope"] != "all"
            else "Worker or task list is incomplete; check the receipt or use --run RUN."
        )
        return result
    if not candidates or len({r["runId"] for r in candidates}) != 1:
        return result
    run_id = candidates[0]["runId"]
    if run_id in cross_runs:
        result["crossWorktree"] = True
        result["hint"] = "Run has workers in another worktree; inspect candidates or use --run RUN."
        return result
    chain = []
    # Orca follow-ups can change both task ID and title within a Run.
    for row in rows:
        if row["runId"] != run_id:
            continue
        if not valid_token(row["dispatchId"], ID_RE):
            raise RuntimeError("invalid_dispatch")
        item = assignment(path, row["dispatchId"])
        if any(item[k] != row[k] for k in ("runId", "taskId")):
            raise RuntimeError("assignment_changed")
        chain.append(item)
    # Independent assignments can share a Run. Identify a chain by ancestry,
    # not by terminal or the last row. Incomplete or cyclic ancestry is unsafe.
    by_id = {item["dispatchId"]: item for item in chain}
    if len(by_id) != len(chain):
        return result
    roots = {}
    for dispatch in by_id:
        current, seen = dispatch, set()
        while current:
            if current in seen or current not in by_id:
                return result
            seen.add(current)
            roots[dispatch] = current
            current = by_id[current]["followUpOf"]
    matches = {roots[item["dispatchId"]] for item in candidates}
    if len(matches) == 1:
        parents = {item["followUpOf"] for item in chain}
        heads = [item for key, item in by_id.items()
                 if roots[key] in matches and key not in parents]
        if len(heads) == 1:
            if heads[0].get("status") == "failed":
                result["hint"] = "Latest dispatch failed; inspect candidates before retrying."
                return result
            result["head"] = heads[0]
    return result


def history(path, topic):
    data = read("search", "--query", topic, "--scope", "conversation",
                "--path", path, "--limit", "6", *LOCAL)
    # Provider session IDs and hit snippets are neither mail targets nor instructions.
    target = norm_path(path)
    items = []
    for hit in data["hits"]:
        cwd = hit.get("cwd")
        if not isinstance(cwd, str) or norm_path(cwd) != target:
            continue
        items.append({"agent": hit.get("agent"), "title": hit.get("title"),
                      "updatedAt": hit.get("updatedAt"),
                      "chatId": (hit.get("structuredSession") or {}).get("sessionId")})
    return {"items": items, "truncated": bool(data["page"].get("hasMore")
            or any((data.get("truncated") or {}).values()))}


def assignment(path, dispatch):
    data = read("orchestration", "worker-show", *LOCAL, "--dispatch", dispatch, "--full")
    row = data["dispatch"]
    if row["id"] != dispatch or not in_project(data, path):
        raise RuntimeError("unverified_project_or_dispatch")
    view = data.get("projection") or {}
    provider = view.get("provider") or {}
    opts = (data.get("worker") or {}).get("startOptions") or {}
    effective = (opts.get("launch") or {}).get("effective") or {}
    return {"runId": row["runId"], "taskId": row["taskId"], "dispatchId": dispatch,
            "followUpOf": row.get("followUpOf"), "status": row["status"],
            "liveness": (view.get("liveness") or {}).get("verdict"),
            "agent": provider.get("id") or effective.get("agent"),
            "reportedModel": provider.get("model"), "launchModel": effective.get("model"),
            "launchEffort": effective.get("effort")}


def valid_token(value, pattern=VALUE_RE):
    return (isinstance(value, str) and bool(value)
            and not value.startswith("-") and bool(pattern.fullmatch(value)))


def spec_revision(path):
    """Identify a particular handoff, not its approval. Never return its text."""
    try:
        mode = os.lstat(path).st_mode
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(mode):
        raise RuntimeError("expected_regular_spec_file")
    digest = hashlib.sha256()
    nonblank = False
    with open(path, "rb") as spec:
        for line in spec:
            text = line.decode("utf-8-sig")
            if "\x00" in text:
                raise RuntimeError("invalid_spec_text")
            nonblank |= bool(text.strip())
            digest.update(line)
    if not nonblank:
        raise RuntimeError("empty_spec")
    return digest.hexdigest()[:12]


def shared_arch(path, task=None):
    if task is not None and not TASK_RE.fullmatch(task):
        raise ValueError("invalid task key")
    norm = os.path.realpath(path)
    # Linked checkouts share Git metadata; ignore the caller's repository overrides.
    if os.path.isdir(norm):
        git = subprocess.run(
            ["git", "-C", norm, "rev-parse", "--path-format=absolute", "--git-common-dir"],
            env={k: v for k, v in os.environ.items() if not k.startswith("GIT_")} | {"LC_ALL": "C"},
            capture_output=True, text=True, timeout=5)
        if git.returncode == 0:
            common = os.path.realpath(git.stdout.removesuffix("\n"))
            norm = os.path.dirname(common) if os.path.basename(common) == ".git" else common
        elif "not a git repository" not in git.stderr:
            raise RuntimeError("cannot resolve Git common directory")
    base = os.path.basename(norm) or "project"
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", base).strip("-")[:32] or "project"
    digest = hashlib.sha256(norm.encode("utf-8")).hexdigest()[:12]
    cache_home = ((os.environ.get("XDG_CACHE_HOME") or "").strip()
                  or os.path.join(os.path.expanduser("~"), ".cache"))
    root = os.path.join(cache_home, "orca-link", f"{slug}-{digest}")
    if task is None:
        # Compatibility only: don't read an unrelated legacy design.
        legacy = os.path.join(root, "arch.md")
        return {"task": None, "path": legacy, "exists": os.path.isfile(legacy)}
    arch_path = os.path.join(root, "tasks", task, "arch.md")
    revision = spec_revision(arch_path)
    return {"task": task, "path": arch_path, "exists": revision is not None,
            "revision": revision}


def work_rules(role, spec):
    """A worker can receive these instructions without installing the skill."""
    root = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
    folder = "modes" if role in MODES else "roles"
    with open(os.path.join(root, "references", folder, role + ".md"), encoding="utf-8") as guide:
        rules = guide.read().strip()
    if not spec or not spec["task"]:
        return rules
    reference = spec["task"]
    if spec["exists"]:
        reference += "@" + spec["revision"]
        access = "revise only as assigned" if role in ("architect", "spec") else "spec read only"
        access += "; check SHA-256 prefix first, ask on mismatch"
    else:
        access = "create file and parent dirs as needed; never overwrite"
    path = json.dumps(spec["path"], ensure_ascii=False)
    if role in ("architect", "spec"):
        access += "; after saving report KEY@REV using the first 12 SHA-256 hex digits"
    return f"{rules}\nSpec: {reference} {path} ({access})."


def validate_config_data(raw, scope, path=None):
    base = {"path": path} if path else {}
    if not isinstance(raw, dict):
        raise ConfigValidationError(f"invalid_{scope}_config", base)
    defaults = {}
    if "defaults" in raw and raw["defaults"] is not None:
        if not isinstance(raw["defaults"], dict):
            raise ConfigValidationError(f"invalid_{scope}_config_defaults", base)
        for role, agent_id in raw["defaults"].items():
            if role not in ROLES:
                raise ConfigValidationError(
                    f"invalid_{scope}_config_defaults",
                    {
                        **base,
                        "role": role if valid_token(role) else "<invalid>",
                        "allowedRoles": list(ROLES),
                    },
                )
            if not valid_token(agent_id, ID_RE):
                raise ConfigValidationError(
                    f"invalid_{scope}_config_defaults",
                    {**base, "role": role, "reason": "invalid_agent_id"},
                )
            defaults[role] = agent_id
    agents = {}
    if "agents" in raw and raw["agents"] is not None:
        if not isinstance(raw["agents"], dict):
            raise ConfigValidationError(f"invalid_{scope}_config_agents", base)
        for agent_id, slots in raw["agents"].items():
            if not valid_token(agent_id, ID_RE) or not isinstance(slots, dict):
                raise ConfigValidationError(
                    f"invalid_{scope}_config_agents",
                    {**base, **({"agent": agent_id} if valid_token(agent_id, ID_RE) else {})},
                )
            for slot, spec in slots.items():
                if slot not in AGENT_SLOTS:
                    raise ConfigValidationError(
                        f"invalid_{scope}_config_slot",
                        {
                            **base,
                            "agent": agent_id,
                            "slot": slot if valid_token(slot) else "<invalid>",
                            "allowedSlots": list(AGENT_SLOTS),
                        },
                    )
                if not isinstance(spec, dict):
                    raise ConfigValidationError(
                        f"invalid_{scope}_config_slot",
                        {**base, "agent": agent_id, "slot": slot, "reason": "invalid_spec"},
                    )
                model, effort = spec.get("model"), spec.get("effort")
                if not valid_token(model) or (effort is not None and not valid_token(effort)):
                    raise ConfigValidationError(
                        f"invalid_{scope}_config_slot",
                        {**base, "agent": agent_id, "slot": slot, "reason": "invalid_model_or_effort"},
                    )
                agents.setdefault(agent_id, {})[slot] = {"model": model, "effort": effort}
    return defaults, agents


def config_paths(project_path=None):
    cfg_home = ((os.environ.get("XDG_CONFIG_HOME") or "").strip()
                or os.path.join(os.path.expanduser("~"), ".config"))
    global_path = os.path.join(cfg_home, "orca-link", "models.json")
    project_cfg_path = (os.path.join(os.path.normpath(project_path), ".orca-link.json")
                        if project_path else None)
    return global_path, project_cfg_path


def load_profile_config(project_path=None):
    global_path, project_cfg_path = config_paths(project_path)
    merged_defaults = {}
    merged_agents = {}
    for scope, cfg_path in (("global", global_path), ("project", project_cfg_path)):
        if not cfg_path or not os.path.exists(cfg_path):
            continue
        try:
            with open(cfg_path, encoding="utf-8") as fh:
                raw = json.load(fh)
        except (OSError, ValueError):
            raise ConfigValidationError(f"invalid_{scope}_config", {"path": cfg_path})
        defaults, agents = validate_config_data(raw, scope, path=cfg_path)
        for role, agent_id in defaults.items():
            merged_defaults[role] = (agent_id, scope)
        for agent_id, slots in agents.items():
            bucket = merged_agents.setdefault(agent_id, {})
            for slot, spec in slots.items():
                bucket[slot] = (spec, scope)
    return merged_defaults, merged_agents


def launch_args(profile):
    """Render a new Orca launch without changing the requested profile."""
    model, effort = profile["model"], profile["effort"]
    if not model:
        return []
    # Orca 1.4.313 rejects separate AGY --effort xhigh but accepts this exact ID.
    if (profile["agent"], model, effort) == ("antigravity", "gemini-4-neon", "xhigh"):
        return ["--model", "gemini-4-neon-xhigh"]
    return ["--model", model] + (["--effort", effort] if effort else [])


def resolve_role(path, role, agent=None):
    merged_defaults, merged_agents = load_profile_config(path)
    if agent:
        selected_agent, agent_source = agent, "explicit"
    elif role in merged_defaults:
        selected_agent, scope = merged_defaults[role]
        agent_source = f"{scope}:defaults.{role}"
    else:
        selected_agent, agent_source = None, "unspecified"

    model, effort, model_source = None, None, "agent_default"
    if selected_agent and selected_agent in merged_agents:
        agent_cfg = merged_agents[selected_agent]
        if role in agent_cfg:
            spec, scope = agent_cfg[role]
            model, effort = spec["model"], spec["effort"]
            model_source = f"{scope}:agents.{selected_agent}.{role}"
        elif "default" in agent_cfg:
            spec, scope = agent_cfg["default"]
            model, effort = spec["model"], spec["effort"]
            model_source = f"{scope}:agents.{selected_agent}.default"

    return {
        "role": role,
        "roleGuide": f"references/roles/{role}.md",
        "agent": selected_agent,
        "agentSource": agent_source,
        "model": model,
        "effort": effort,
        "modelSource": model_source,
    }


def resolve_tier(path, agent, tier):
    """New launches only. Never substitute another agent or a weaker tier."""
    _, agents = load_profile_config(path)
    slots = agents.get(agent, {})
    entry = slots.get(tier)
    source = "agent_default"
    if entry:
        profile, scope = entry
        source = f"{scope}:agents.{agent}.{tier}"
    elif tier == "deep":
        design, review = slots.get("architect"), slots.get("review")
        if not design or not review:
            raise RuntimeError("deep_not_configured")
        if design[0] != review[0]:
            raise RuntimeError("ambiguous_legacy_deep")
        profile = design[0]
        source = "legacy:architect+review"
    else:
        profile = {"model": None, "effort": None}
    return {"agent": agent, "tier": tier, "modelSource": source, **profile}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--worktree", help="Local selector; recovery needs path:/absolute/project")
    parser.add_argument("--agent", help="Target Orca agent ID")
    parser.add_argument("--direct", action="store_true", help="Named local launch: include role rules, skip account lookup")
    tasks = parser.add_mutually_exclusive_group()
    tasks.add_argument("--task", metavar="KEY[@REV]", help="Look up a spec or require a specific revision; offline without a launch")
    tasks.add_argument("--new-task", action="store_true", help="Plan an isolated spec path without creating files")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--recover", help="Match a task title and verify its dispatch chain without binding")
    mode.add_argument("--find", help="Find old chats and recent project workers; not a routing decision")
    mode.add_argument("--run", help="Match task titles to dispatches in one Run")
    mode.add_argument("--dispatch", help="Check a known assignment and its model evidence")
    mode.add_argument("--role", choices=ROLES, help="Resolve role profile, shared spec path, and capacity")
    mode.add_argument("--mode", choices=MODES, help="Work boundary, independent of model choice")
    parser.add_argument("--tier", choices=TIERS, help="New worker profile (default: default)")
    parser.add_argument("--model", help="Explicit model for one new worker instead of a tier")
    parser.add_argument("--effort", help="Explicit effort with --model")
    parser.add_argument("--followup", action="store_true", help="Offline rules only; preserve worker settings")
    args = parser.parse_args(argv)
    work = args.mode or args.role
    if args.model is not None:
        if not args.mode or args.tier or args.followup or not valid_token(args.model):
            parser.error("use a valid --model with --mode instead of --tier for a new worker")
    if args.effort is not None and (not args.model or not valid_token(args.effort)):
        parser.error("a valid --effort requires --model")
    if args.followup and (not args.mode or args.agent or args.direct or args.tier):
        parser.error("--followup requires --mode without launch options")
    if args.tier and not args.mode:
        parser.error("--tier requires --mode")
    if args.mode and not (args.followup or args.agent):
        parser.error("choose --agent or --followup")
    if args.direct and not (work and args.agent):
        parser.error("--direct requires a mode or role and --agent")
    if args.worktree is not None and (not args.worktree.strip() or args.worktree.startswith("-")):
        parser.error("invalid worktree selector")
    lookup_spec = args.task is not None or args.new_task
    recovery = any(v is not None for v in (args.recover, args.find, args.run, args.dispatch))
    if lookup_spec and recovery:
        parser.error("spec selection cannot be combined with recovery")
    if args.new_task and work not in (None, "architect", "spec"):
        parser.error("--new-task is for design handoffs; use --task KEY for an existing spec")
    key, separator, revision = (args.task or "").partition("@")
    if args.task is not None:
        if not TASK_RE.fullmatch(key):
            parser.error("invalid task key")
        if separator and not re.fullmatch(r"[0-9a-f]{12}", revision):
            parser.error("invalid spec revision")
    if args.mode and args.task and not revision:
        parser.error("pin the spec with --task KEY@REV; inspect --task KEY separately")
    if args.agent is not None and not work:
        parser.error("--agent requires --mode or --role")
    if args.agent is not None and not valid_token(args.agent, ID_RE):
        parser.error("invalid agent ID")
    if not (recovery or work or lookup_spec):
        return snapshot(args.worktree)
    path = (args.worktree or "").removeprefix("path:")
    if not os.path.isabs(path) or args.worktree != "path:" + path:
        parser.error("provide --worktree path:/absolute/project")
    path = norm_path(path)
    for value in (args.run, args.dispatch):
        if value is not None and not ID_RE.fullmatch(value):
            parser.error("invalid Orca ID")
    if args.recover is not None:
        if not args.recover.strip():
            parser.error("provide a task title fragment")
        return collect({"recovery": lambda: recover(path, args.recover.strip())})
    if args.dispatch:
        return collect({"assignment": lambda: assignment(path, args.dispatch)})
    if work or lookup_spec:
        task = secrets.token_hex(12) if args.new_task else key or None
        report = {}
        if lookup_spec or args.role:
            collect({"sharedArch": lambda: shared_arch(path, task)}, report)
        spec = report.get("sharedArch")
        if spec and args.new_task and spec["exists"]:
            report["errors"] = {"sharedArch": "spec_key_in_use"}
        elif spec and args.task and not spec["exists"]:
            report["errors"] = {"sharedArch": "missing_spec"}
        elif spec and revision and revision != spec["revision"]:
            report["errors"] = {"sharedArch": "spec_revision_changed"}
        if not work or (lookup_spec and "errors" in report):
            return report

        if args.mode:
            report["mode"] = args.mode
            if args.model:
                report["resolved"] = {"agent": args.agent, "model": args.model,
                                      "effort": args.effort, "modelSource": "explicit"}
            elif not args.followup:
                collect({"resolved": lambda: resolve_tier(path, args.agent, args.tier or "default")}, report)
                if "errors" in report:
                    return report
            collect({"rules": lambda: work_rules(work, spec)}, report)
            if "errors" in report:
                return report
            if args.followup:
                report["rules"] = "This scope replaces all prior write permissions.\n" + report["rules"]
                return report
            queries = {}
        else:
            queries = {
                "resolved": lambda: resolve_role(path, args.role, args.agent),
                "rules": lambda: work_rules(work, spec),
            }

        def installed():
            return [a["id"] for a in read("agent", "installed", *LOCAL)["agents"]]

        if args.direct or args.mode:
            queries["available"] = lambda: args.agent in installed()
        else:
            queries.update(installed=installed, quota=lambda: quotas(
                read("account", "list")["rateLimits"], time.time() * 1000))
        collect(queries, report)
        if "resolved" in report:
            report["launchArgs"] = launch_args(report["resolved"])
        return report
    queries = {"workers": lambda: workers(path, args.run)}
    if args.find is not None:
        if not args.find.strip() or args.find.startswith("-"):
            parser.error("provide a nonempty search phrase, not a flag")
        queries["history"] = lambda: history(path, args.find)
    return collect(queries)


if __name__ == "__main__":
    report = main()
    print(json.dumps(report, ensure_ascii=False))
    sys.exit(int("errors" in report))
