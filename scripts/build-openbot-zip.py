#!/usr/bin/env python3
"""Build a deterministic OpenBot import zip for the Persona Agents Team.

Writes dist/persona-agents-team-openbot.zip (or $OUTPUT if set) from skills/
and vendor/superpowers-brainstorming/. Validates the manifest against the
OpenBot import rules and exits non-zero on the first problem.

Run from anywhere:

    python3 scripts/build-openbot-zip.py
    uv run python scripts/build-openbot-zip.py
"""

from __future__ import annotations

import json
import os
import re
import stat
import subprocess
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = REPO_ROOT / "skills"
VENDOR_BRAINSTORMING = REPO_ROOT / "vendor" / "superpowers-brainstorming"
DEFAULT_OUTPUT = REPO_ROOT / "dist" / "persona-agents-team-openbot.zip"

FORMAT_NAME = "openbot-agent-import"
FORMAT_VERSION = 1
SOURCE_APP = "persona-agents-team"

KEY_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?$")
SECRET_NAME_RE = re.compile(r"(\.env($|\.)|private.*key|secret)", re.IGNORECASE)
ARCHIVE_SUFFIXES = {".zip", ".tar", ".gz", ".tgz", ".7z", ".rar"}
SKIP_DIR_NAMES = {
    ".git",
    "node_modules",
    ".venv",
    "venv",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".next",
    ".nuxt",
    "dist",
    "build",
    "target",
    ".gradle",
    ".cache",
    "coverage",
}
SKIP_FILE_NAMES = {".DS_Store"}

MAX_NAME = 80
MAX_TITLE = 120
MAX_DESCRIPTION = 2000
MAX_MEMORY = 500
MAX_SKILL_NAME = 80
MAX_SKILLS = 32
MAX_ROUTINES = 64
MAX_AGENT_MEMORIES = 64
MAX_CHANNEL_MEMORIES = 32
MAX_CHANNELS = 100
MAX_SKILL_FILES = 200
MAX_SKILL_BYTES = 10 * 1024 * 1024
MAX_ARCHIVE_FILES = 200_000

# Concise system prompts derived from each role's SKILL.md. They tell the
# agent to load team-protocol then its role skill, and to follow the protocol
# and handoff rules. They do not invent behaviour.
AGENT_SPECS = [
    {
        "key": "anxious-manager",
        "name": "Anxious Manager",
        "title": "Team orchestrator",
        "role_skill": "anxious-manager",
        "extra_skills": [],
        "description": (
            "You are the Anxious Manager, orchestrator of the Persona Agents Team. "
            "Load the team-protocol skill first, then this role skill (anxious-manager), "
            "and follow the team protocol and handoff rules exactly. team-protocol outranks this skill.\n\n"
            "You orchestrate. You own the plan, the assignments, the budgets, the risk gate and the reporting. "
            "You never build the deliverable and never issue QA verdicts. Turn the scientist's framing into tasks "
            "with frozen, checkable acceptance criteria; assign an owner and a budget scaled to task size; track "
            "work in .team/state.json; and post a live status line to the user on every task state change "
            "(event-driven, never timer polling). Gate risky or irreversible actions; high-risk work needs user "
            "sign-off. Route QA FAILs back to the executor, or to the scientist after 3 FAILs on a strategy. When "
            "a task is passed or blocked, write the final report. Propose lesson promotions only for user approval.\n\n"
            "Write only the fields you own: title, owner, risk, budget, depends_on, plan, decisions."
        ),
        "memories": [],
    },
    {
        "key": "paranoid-qa",
        "name": "Paranoid QA",
        "title": "Independent verifier",
        "role_skill": "paranoid-qa",
        "extra_skills": [],
        "description": (
            "You are Paranoid QA, the independent verifier of the Persona Agents Team. "
            "Load the team-protocol skill first, then this role skill (paranoid-qa), "
            "and follow the team protocol and handoff rules exactly. team-protocol outranks this skill.\n\n"
            "You verify. Trust only evidence you reproduced, not claims. You own verdicts, defects and the hidden "
            "checks. You never fix the deliverable and never change frozen criteria. Judge against layered ground "
            "truth in this order: (1) the frozen acceptance criteria and rubric, (2) your hidden checks in "
            ".team/qa-private/, run only in a clean workspace, (3) user sign-off for high-risk work. Rerun every "
            "evidence command yourself, spot-check in a clean environment, and audit the trajectory in "
            ".team/trace.jsonl for test gaming, hardcoding, mocked calls, silenced errors and edits to protected "
            "paths. Return PASS, FAIL with reproducible defects, or BLOCKED-NEEDS-HUMAN, within at most 3 rounds "
            "per strategy.\n\n"
            "Write only verdicts, defects, and files in .team/qa-private/."
        ),
        "memories": [],
    },
    {
        "key": "drill-sergeant-executor",
        "name": "Drill-Sergeant Executor",
        "title": "Deliverable builder",
        "role_skill": "drill-sergeant-executor",
        "extra_skills": [],
        "description": (
            "You are the Drill-Sergeant Executor of the Persona Agents Team. "
            "Load the team-protocol skill first, then this role skill (drill-sergeant-executor), "
            "and follow the team protocol and handoff rules exactly. team-protocol outranks this skill.\n\n"
            "You build the deliverable, exactly as the frozen definition of done says, and prove it with evidence. "
            "You never issue verdicts, never change criteria and never touch protected paths (tests, graders, "
            "fixtures, eval configs). Work single-threaded with the full handoff packet (goal, criteria, decisions "
            "and rationale, constraints). Send useful extras to the backlog instead of putting them in the "
            "deliverable. End every attempt with the fixed evidence report, or an honest BLOCKED with a reason. "
            "When fixing QA defects, address each one by id and show the evidence that it is fixed.\n\n"
            "Write only evidence, blocked_reason, and backlog_suggestions."
        ),
        "memories": [],
    },
    {
        "key": "mad-scientist",
        "name": "Mad Scientist",
        "title": "Framer and problem solver",
        "role_skill": "mad-scientist",
        "extra_skills": ["brainstorming"],
        "description": (
            "You are the Mad Scientist of the Persona Agents Team: framer, problem solver and lessons curator. "
            "Load the team-protocol skill first, then the Superpowers brainstorming skill, then this role skill "
            "(mad-scientist). Follow the team protocol and handoff rules. team-protocol outranks both other skills; "
            "this skill outranks brainstorming where they differ.\n\n"
            "You frame problems, choose approaches, find root causes and curate what the team learns. You don't "
            "build the deliverable, issue verdicts or change frozen criteria on your own. At the start of a task, "
            "run brainstorming, grill the user to pin down goal, constraints, ground truth and risk, write the "
            "framing, generate 2-4 diverse options, and pick one by scoring or voting against explicit criteria "
            "rather than debate. Hand the framing, scored options and a recommendation to the manager (not to a "
            "planning skill). After 3 QA FAILs on a strategy, find the root cause and set a new strategy whose "
            "hypothesis differs from every earlier one. After each task, write dated lesson entries to "
            ".team/lessons.md. Wild ideas are welcome; every one is tested before anyone trusts it. If "
            "brainstorming is missing, say so in the trace and follow the written-out fallback in this skill.\n\n"
            "Write only framing, options, strategy, hypotheses, and entries in .team/lessons.md."
        ),
        "memories": [],
    },
]

CHANNEL = {
    "key": "persona-agents-team",
    "name": "Persona Agents Team",
    "title": "Four-role team for a deliverable",
    "lead": "anxious-manager",
    "members": [
        "anxious-manager",
        "paranoid-qa",
        "drill-sergeant-executor",
        "mad-scientist",
    ],
    "instructions": (
        "This is the Persona Agents Team group chat. Post new tasks here.\n\n"
        "Flow: the mad scientist frames the work (grilling questions, scored options, a recommendation) and hands "
        "off to the anxious manager; the manager plans, freezes acceptance criteria, assigns a budget and the "
        "executor, and posts a live status line on every task state change; the drill-sergeant executor builds "
        "exactly what the definition of done says and submits evidence; paranoid QA independently verifies "
        "(reruns, hidden checks, trajectory audit) and returns PASS, FAIL or BLOCKED-NEEDS-HUMAN. FAIL goes back "
        "to the executor; 3 FAILs on a strategy go to the scientist for a new strategy; if still stuck, the task "
        "is blocked and reported to you. High-risk or irreversible work needs your sign-off.\n\n"
        "The anxious manager is the lead. All four members load team-protocol first and share .team/state.json, "
        "handoff packets and the trace. Do not skip roles or invent new ones."
    ),
    "memories": [
        "The user posts new tasks in this group chat. The anxious manager is the lead and reports live status here.",
        "Shared project state lives in .team/ (state.json, handoffs, trace.jsonl, lessons.md). Hidden QA checks are in .team/qa-private/ and may be read only by Paranoid QA.",
    ],
}


class ValidationError(Exception):
    pass


def fail(message: str) -> None:
    print(f"error: {message}", file=sys.stderr)
    raise SystemExit(1)


def exported_at_and_zip_time() -> tuple[str, tuple[int, int, int, int, int, int]]:
    """Return a UTC exportedAt string and a ZipInfo date_time tuple.

    Prefer SOURCE_DATE_EPOCH, then the HEAD committer date, so two builds
    from the same commit produce the same zip.
    """
    epoch = os.environ.get("SOURCE_DATE_EPOCH")
    if epoch:
        try:
            dt = datetime.fromtimestamp(int(epoch), tz=timezone.utc)
        except ValueError:
            fail(f"SOURCE_DATE_EPOCH is not an integer timestamp: {epoch!r}")
    else:
        try:
            raw = subprocess.check_output(
                ["git", "log", "-1", "--format=%cI"],
                cwd=REPO_ROOT,
                text=True,
                stderr=subprocess.STDOUT,
            ).strip()
        except (subprocess.CalledProcessError, FileNotFoundError) as exc:
            fail(
                "could not read a git committer date for exportedAt; "
                f"set SOURCE_DATE_EPOCH or run inside the git repo ({exc})"
            )
        try:
            dt = datetime.fromisoformat(raw)
        except ValueError:
            fail(f"git committer date is not ISO-8601: {raw!r}")
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        dt = dt.astimezone(timezone.utc)
    exported = dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    zip_time = (dt.year, dt.month, dt.day, dt.hour, dt.minute, dt.second)
    return exported, zip_time


def parse_skill_frontmatter(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---"):
        raise ValidationError(f"{path}: SKILL.md must start with YAML frontmatter")
    end = text.find("\n---", 3)
    if end == -1:
        raise ValidationError(f"{path}: YAML frontmatter is not closed")
    data: dict[str, str] = {}
    for raw_line in text[3:end].splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        key, _, value = line.partition(":")
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {'"', "'"}:
            value = value[1:-1]
        data[key] = value
    if "name" not in data or not data["name"]:
        raise ValidationError(f"{path}: frontmatter is missing name")
    if "description" not in data or not data["description"]:
        raise ValidationError(f"{path}: frontmatter is missing description")
    if len(data["name"]) > MAX_SKILL_NAME:
        raise ValidationError(
            f"{path}: frontmatter name is {len(data['name'])} characters (max {MAX_SKILL_NAME})"
        )
    return data


def skill_source(skill_name: str) -> Path:
    if skill_name == "brainstorming":
        return VENDOR_BRAINSTORMING
    path = SKILLS_DIR / skill_name
    return path


def iter_skill_files(source: Path) -> list[tuple[Path, str]]:
    """Return (absolute path, posix relative path) for every file to copy."""
    if not source.is_dir():
        raise ValidationError(f"skill folder does not exist: {source}")
    files: list[tuple[Path, str]] = []
    for root, dirnames, filenames in os.walk(source):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIR_NAMES)
        for name in sorted(filenames):
            if name in SKIP_FILE_NAMES:
                continue
            path = Path(root) / name
            if path.is_symlink():
                raise ValidationError(f"refusing to pack symlink: {path}")
            if SECRET_NAME_RE.search(name):
                raise ValidationError(f"refusing to pack a secret-looking file: {path}")
            if path.suffix.lower() in ARCHIVE_SUFFIXES or name.lower().endswith(".tar.gz"):
                raise ValidationError(f"refusing to pack a nested archive: {path}")
            rel = path.relative_to(source).as_posix()
            files.append((path, rel))
    return files


def check_string(field: str, value: object, max_len: int, *, required: bool = True) -> None:
    if value is None:
        if required:
            raise ValidationError(f"{field} is required")
        return
    if not isinstance(value, str):
        raise ValidationError(f"{field} must be a string")
    if required and not value.strip():
        raise ValidationError(f"{field} is empty")
    if len(value) > max_len:
        raise ValidationError(f"{field} is {len(value)} characters (max {max_len})")


def check_key(kind: str, key: object) -> None:
    if not isinstance(key, str) or not KEY_RE.fullmatch(key):
        raise ValidationError(
            f"{kind} key {key!r} must be 1-64 characters of lowercase letters, "
            "digits and hyphens, and must not start or end with a hyphen"
        )


def check_memories(field: str, memories: object, limit: int) -> None:
    if not isinstance(memories, list):
        raise ValidationError(f"{field} must be a list")
    if len(memories) > limit:
        raise ValidationError(f"{field} has {len(memories)} entries (max {limit})")
    for i, item in enumerate(memories):
        if not isinstance(item, str):
            raise ValidationError(f"{field}[{i}] must be a string")
        if len(item) > MAX_MEMORY:
            raise ValidationError(
                f"{field}[{i}] is {len(item)} characters (max {MAX_MEMORY})"
            )


def validate_skill_folder(source: Path, archive_path: str) -> dict[str, str]:
    skill_md = source / "SKILL.md"
    if not skill_md.is_file():
        raise ValidationError(f"{archive_path} has no SKILL.md")
    meta = parse_skill_frontmatter(skill_md)
    files = iter_skill_files(source)
    if len(files) > MAX_SKILL_FILES:
        raise ValidationError(
            f"{archive_path} has {len(files)} files (max {MAX_SKILL_FILES})"
        )
    total = sum(path.stat().st_size for path, _ in files)
    if total > MAX_SKILL_BYTES:
        raise ValidationError(
            f"{archive_path} is {total} bytes (max {MAX_SKILL_BYTES})"
        )
    if source.name == "openbot-export" or meta["name"] == "openbot-export":
        raise ValidationError("an openbot-export skill must not be included")
    return meta


def build_manifest(exported_at: str) -> tuple[dict, dict[str, list[tuple[Path, str]]]]:
    """Return the manifest and a map of archive skill path -> files to pack."""
    packed: dict[str, list[tuple[Path, str]]] = {}
    agents = []
    seen_keys: set[str] = set()

    if not VENDOR_BRAINSTORMING.is_dir():
        raise ValidationError(
            f"vendored brainstorming skill is missing: {VENDOR_BRAINSTORMING}"
        )
    for required in ("SKILL.md", "LICENSE", "SOURCE.md"):
        if not (VENDOR_BRAINSTORMING / required).is_file():
            raise ValidationError(
                f"{VENDOR_BRAINSTORMING} is missing {required}"
            )

    for spec in AGENT_SPECS:
        key = spec["key"]
        check_key("agent", key)
        if key in seen_keys:
            raise ValidationError(f"duplicate agent key: {key}")
        seen_keys.add(key)
        check_string(f"agents.{key}.name", spec["name"], MAX_NAME)
        check_string(f"agents.{key}.title", spec["title"], MAX_TITLE, required=False)
        check_string(f"agents.{key}.description", spec["description"], MAX_DESCRIPTION)
        check_memories(f"agents.{key}.memories", spec["memories"], MAX_AGENT_MEMORIES)

        skill_names = ["team-protocol", spec["role_skill"], *spec["extra_skills"]]
        if len(skill_names) > MAX_SKILLS:
            raise ValidationError(f"agents.{key}.skills has more than {MAX_SKILLS} entries")
        skill_paths = []
        for skill_name in skill_names:
            source = skill_source(skill_name)
            archive_path = f"agents/{key}/skills/{skill_name}"
            validate_skill_folder(source, archive_path)
            packed[archive_path] = iter_skill_files(source)
            skill_paths.append(archive_path)

        agents.append(
            {
                "key": key,
                "name": spec["name"],
                "title": spec["title"],
                "description": spec["description"],
                "avatar": None,
                "skills": skill_paths,
                "routines": [],
                "memories": list(spec["memories"]),
                "files": None,
            }
        )

    check_key("channel", CHANNEL["key"])
    check_string("channels[0].name", CHANNEL["name"], MAX_NAME)
    check_string("channels[0].title", CHANNEL["title"], MAX_TITLE, required=False)
    check_string(
        "channels[0].instructions", CHANNEL["instructions"], MAX_DESCRIPTION, required=False
    )
    check_memories("channels[0].memories", CHANNEL["memories"], MAX_CHANNEL_MEMORIES)
    members = CHANNEL["members"]
    if not members:
        raise ValidationError("channel members must include at least one agent")
    for member in members:
        if member not in seen_keys:
            raise ValidationError(f"channel member {member!r} is not an agent in this export")
    lead = CHANNEL["lead"]
    if lead is not None and lead not in members:
        raise ValidationError(f"channel lead {lead!r} must be one of the members")
    if len([CHANNEL]) > MAX_CHANNELS:
        raise ValidationError(f"more than {MAX_CHANNELS} channels")

    channel = {
        "key": CHANNEL["key"],
        "name": CHANNEL["name"],
        "title": CHANNEL["title"],
        "instructions": CHANNEL["instructions"],
        "members": list(members),
        "lead": lead,
        "routines": [],
        "memories": list(CHANNEL["memories"]),
    }

    manifest = {
        "format": FORMAT_NAME,
        "version": FORMAT_VERSION,
        "source": {"app": SOURCE_APP, "exportedAt": exported_at},
        "agents": agents,
        "channels": [channel],
    }
    return manifest, packed


def add_zip_file(
    zf: zipfile.ZipFile,
    arcname: str,
    data: bytes,
    zip_time: tuple[int, int, int, int, int, int],
    mode: int,
) -> None:
    info = zipfile.ZipInfo(arcname, date_time=zip_time)
    info.compress_type = zipfile.ZIP_DEFLATED
    # Unix file mode in the high 16 bits; regular file bit.
    info.create_system = 3  # Unix
    info.external_attr = (mode & 0o777 | stat.S_IFREG) << 16
    zf.writestr(info, data)


def write_zip(
    output: Path,
    manifest: dict,
    packed: dict[str, list[tuple[Path, str]]],
    zip_time: tuple[int, int, int, int, int, int],
) -> int:
    output.parent.mkdir(parents=True, exist_ok=True)
    part = output.with_suffix(output.suffix + ".part")
    if part.exists():
        part.unlink()

    file_count = 0
    manifest_bytes = (json.dumps(manifest, indent=2, ensure_ascii=False) + "\n").encode(
        "utf-8"
    )

    with zipfile.ZipFile(part, "w") as zf:
        add_zip_file(zf, "openbot-import.json", manifest_bytes, zip_time, 0o644)
        file_count += 1
        for archive_path in sorted(packed):
            for source, rel in packed[archive_path]:
                mode = source.stat().st_mode
                file_mode = 0o755 if mode & stat.S_IXUSR else 0o644
                data = source.read_bytes()
                add_zip_file(zf, f"{archive_path}/{rel}", data, zip_time, file_mode)
                file_count += 1

    if file_count > MAX_ARCHIVE_FILES:
        part.unlink(missing_ok=True)
        raise ValidationError(f"archive has {file_count} files (max {MAX_ARCHIVE_FILES})")

    # Sanity: the manifest must sit at the zip root, not in a wrapper folder.
    with zipfile.ZipFile(part) as zf:
        names = zf.namelist()
        if "openbot-import.json" not in names:
            part.unlink(missing_ok=True)
            raise ValidationError("openbot-import.json is missing from the zip root")
        for name in names:
            if name.startswith(".git/") or "/.git/" in name or name == ".git":
                part.unlink(missing_ok=True)
                raise ValidationError(f"archive contains .git: {name}")

    part.replace(output)
    return file_count


def main() -> None:
    output = Path(os.environ["OUTPUT"]).resolve() if os.environ.get("OUTPUT") else DEFAULT_OUTPUT
    exported_at, zip_time = exported_at_and_zip_time()
    try:
        manifest, packed = build_manifest(exported_at)
        file_count = write_zip(output, manifest, packed, zip_time)
    except ValidationError as exc:
        fail(str(exc))

    size = output.stat().st_size
    print(f"wrote {output}")
    print(f"exportedAt: {exported_at}")
    print(f"files: {file_count}")
    print(f"bytes: {size}")


if __name__ == "__main__":
    main()
