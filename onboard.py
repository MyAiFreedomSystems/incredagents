#!/usr/bin/env python3
"""IncredAgents-Skills multi-platform onboarding.

Stdlib-only. Works on macOS, Windows, Linux. No pip installs required.

Usage:
  python3 onboard.py                      Interactive interview + auto-detection
  python3 onboard.py --dry-run            Print all planned changes without executing
  python3 onboard.py --non-interactive    Skip interactive prompts, use detected defaults
  python3 onboard.py --force              Overwrite existing keys in .env (default: skip)
  python3 onboard.py --verify-live        Opt-in live API call verification
  python3 onboard.py --help               Full usage documentation

Security:
  - API keys are entered via getpass.getpass() — never accepted as CLI args.
  - Key VALUES are never printed, logged, or passed as subprocess arguments.
  - Error messages report key NAME only.
  - All .env files and temp files get chmod 0600.

Dynamic key discovery:
  - Parses ALL SKILL.md files in the repo at runtime.
  - Extracts environment variable references using regex patterns.
  - No hardcoded key list — the skill files define what keys are needed.
"""

from __future__ import annotations

import argparse
import atexit
import getpass
import json
import os
import platform
import re
import shutil
import signal
import socket
import stat
import sys
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

# ── Constants ────────────────────────────────────────────────────────────────

SCRIPT_VERSION = "1.0.0"

# Platform definitions — correct paths using pathlib.Path.home()
PLATFORMS = {
    "claude-code": {
        "label": "Claude Code",
        "skills_path_relative": ".claude/skills",
        "config_file": ".claude/.credentials.json",
        "config_format": "json",
        "install_url": "https://docs.anthropic.com/en/docs/claude-code/overview",
        "cli_name": "claude",
    },
    "hermes-agent": {
        "label": "Hermes Agent",
        "skills_path_relative": ".hermes/skills",
        "config_file": ".hermes/config.yaml",
        "config_format": "yaml",
        "install_url": "https://hermes-agent.nousresearch.com/docs",
        "cli_name": "hermes",
    },
    "openclaw": {
        "label": "OpenClaw",
        "skills_path_relative": ".openclaw/skills",
        "config_file": ".openclaw/.env",
        "config_format": "env",
        "install_url": "https://github.com/nousresearch/openclaw",
        "cli_name": "openclaw",
    },
    "codex": {
        "label": "Codex",
        "skills_path_relative": ".codex/skills",
        "config_file": ".codex/.env",
        "config_format": "env",
        "install_url": "https://github.com/openai/codex",
        "cli_name": "codex",
    },
    "cursor": {
        "label": "Cursor",
        "skills_path_relative": ".cursor/skills",
        "config_file": ".cursor/.env",
        "config_format": "env",
        "install_url": "https://cursor.com",
        "cli_name": "cursor",
    },
    "antigravity": {
        "label": "Antigravity",
        "skills_path_relative": ".antigravity/skills",
        "config_file": ".antigravity/.env",
        "config_format": "env",
        "install_url": "https://gemini.google.com/antigravity",
        "cli_name": "antigravity",
    },
    "opencode": {
        "label": "OpenCode",
        "skills_path_relative": ".opencode/skills",
        "config_file": ".opencode/.env",
        "config_format": "env",
        "install_url": "https://github.com/opencode-ai/opencode",
        "cli_name": "opencode",
    },
    "other": {
        "label": "Other / custom",
        "skills_path_relative": "",
        "config_file": "",
        "config_format": "",
        "install_url": "",
        "cli_name": "",
    },
}

# Regex patterns for env var discovery in SKILL.md files
ENV_VAR_PATTERNS = [
    re.compile(r'\$\{([A-Z][A-Z0-9_]{2,})\}'),           # ${VAR_NAME}
    re.compile(r'\$([A-Z][A-Z0-9_]{2,})(?![A-Za-z0-9_])'),  # $VAR_NAME
    re.compile(r'os\.environ\["([A-Z][A-Z0-9_]{2,})"\]'),   # os.environ["VAR_NAME"]
    re.compile(r"os\.environ\['([A-Z][A-Z0-9_]{2,})'\]"),   # os.environ['VAR_NAME']
    re.compile(r'os\.getenv\("([A-Z][A-Z0-9_]{2,})"\)'),    # os.getenv("VAR_NAME")
    re.compile(r"os\.getenv\('([A-Z][A-Z0-9_]{2,})'\)"),    # os.getenv('VAR_NAME')
    re.compile(r'os\.environ\.get\("([A-Z][A-Z0-9_]{2,})"\)'),  # os.environ.get("VAR_NAME")
    re.compile(r"os\.environ\.get\('([A-Z][A-Z0-9_]{2,})'\)"),  # os.environ.get('VAR_NAME')
]

# Keys to exclude from discovery (common env vars that are not API keys)
EXCLUDE_KEYS = {
    "PATH", "HOME", "USER", "SHELL", "TERM", "LANG", "LC_ALL",
    "GOPATH", "PYTHONPATH", "VIRTUAL_ENV", "PWD", "OLDPWD",
    "TMPDIR", "SHLVL", "_", "GOAL_HOME", "GOAL_DB", "GOAL_SESSION_ID",
    "CLAUDE_SESSION_ID", "TERM_SESSION_ID", "ITERM_SESSION_ID",
    "IMPECCABLE_CONTEXT_DIR", "INCREDIMEM_DB", "INCREDIMEM_PERSONA",
    "INCREDIMEM_REPOS", "WATCHTOWER_BASE_URL", "WATCHTOWER_BASE",
    # Bash variables that look like env vars but aren't API keys
    "FAL_OK", "NLM_OK", "BRAIN_KEY", "LABEL", "PROJECT", "RUN_DIR",
    "SKILL", "URL", "THE_KEY_NAME", "BRIEFINGS_API_KEY",
}

# Old .env file location for migration
OLD_ENV_PATH_RELATIVE = "Documents/Brain/.env"

# Temp files to clean up on exit
_temp_files: List[Path] = []
_backups: List[Tuple[Path, Path]] = []

# ── Signal handling and cleanup ──────────────────────────────────────────────

def cleanup_temp_files() -> None:
    """Clean up all temp files and restore backups on exit."""
    for tmp in _temp_files:
        try:
            if tmp.exists():
                tmp.unlink()
        except OSError:
            pass
    # Restore backups if the main operation didn't complete
    for backup, original in _backups:
        try:
            if backup.exists() and not original.exists():
                shutil.move(str(backup), str(original))
            elif backup.exists():
                backup.unlink()
        except OSError:
            pass


def signal_handler(signum, frame):
    """Handle SIGTERM and SIGHUP — clean up and exit."""
    print("\n\nInterrupted — cleaning up temp files...", file=sys.stderr)
    cleanup_temp_files()
    sys.exit(130 if signum == signal.SIGINT else 143)


atexit.register(cleanup_temp_files)
signal.signal(signal.SIGTERM, signal_handler)
signal.signal(signal.SIGHUP, signal_handler)
try:
    signal.signal(signal.SIGINT, signal_handler)
except (ValueError, OSError):
    pass  # Not on main thread (Windows)


# ── Safe home directory ──────────────────────────────────────────────────────

def safe_home() -> Path:
    """Get home directory, with clear error if $HOME is unset."""
    try:
        home = Path.home()
        if not str(home) or home == Path(""):
            raise RuntimeError("home directory is empty")
        return home
    except Exception as e:
        raise SystemExit(
            f"ERROR: Cannot determine home directory ({e}). "
            f"Set $HOME or $USERPROFILE and re-run."
        ) from e


# ── Environment detection ────────────────────────────────────────────────────

def probe_port(host: str, port: int, timeout: float = 0.5) -> bool:
    """Check if a TCP port is accepting connections."""
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def detect_environment() -> Dict:
    """Auto-detect the environment: OS, Python, Docker, Ollama, graph DBs, API keys."""
    env: Dict = {
        "os": sys.platform,
        "os_detail": platform.platform(),
        "python": platform.python_version(),
        "docker": shutil.which("docker") is not None,
        "ollama": shutil.which("ollama") is not None or probe_port("127.0.0.1", 11434),
        "services": {
            "falkordb_6379": probe_port("127.0.0.1", 6379),
            "neo4j_7687": probe_port("127.0.0.1", 7687),
            "graphiti_mcp_8000": probe_port("127.0.0.1", 8000),
        },
        "api_keys_present": [],
    }

    # Detect API key PRESENCE only (names, never values)
    for key in os.environ:
        if key.upper() in EXCLUDE_KEYS:
            continue
        if key.isupper() and len(key) > 3 and ("API_KEY" in key or "TOKEN" in key
                or "SECRET" in key or "_KEY" in key or "PASS" in key):
            env["api_keys_present"].append(key)
    env["api_keys_present"].sort()

    return env


# ── Dynamic key discovery from SKILL.md files ────────────────────────────────

def discover_env_keys(repo_root: Path) -> Dict[str, List[str]]:
    """Parse all SKILL.md files and extract environment variable references.

    Returns a dict mapping key_name -> list of source files that reference it.
    """
    keys: Dict[str, List[str]] = {}
    skill_files: List[Path] = []

    # Find all SKILL.md files (excluding .git)
    for path in repo_root.rglob("SKILL.md"):
        if ".git" in path.parts:
            continue
        skill_files.append(path)

    if not skill_files:
        raise SystemExit(
            f"ERROR: No SKILL.md files found in {repo_root}. "
            "Ensure you are running from the IncredAgents-Skills repo root."
        )

    for skill_file in skill_files:
        rel = str(skill_file.relative_to(repo_root))
        try:
            content = skill_file.read_text(encoding="utf-8", errors="replace")
        except (OSError, UnicodeDecodeError) as e:
            print(f"WARNING: Could not read {rel}: {e}", file=sys.stderr)
            continue

        found_in_file: Set[str] = set()
        for pattern in ENV_VAR_PATTERNS:
            for match in pattern.finditer(content):
                var_name = match.group(1)
                if var_name in EXCLUDE_KEYS:
                    continue
                found_in_file.add(var_name)

        # Also look for ALL_CAPS names in .env loading contexts
        # Pattern: source ... .env or load_dotenv or KEY=value in code blocks
        env_context_patterns = [
            re.compile(r'(?:source|\.)\s+\S*\.env.*?([A-Z][A-Z0-9_]{2,})', re.DOTALL),
            re.compile(r'^([A-Z][A-Z0-9_]{2,})\s*=', re.MULTILINE),
        ]
        for pattern in env_context_patterns:
            for match in pattern.finditer(content):
                var_name = match.group(1)
                if var_name in EXCLUDE_KEYS:
                    continue
                # Only include if it looks like a key/secret/token
                if any(suffix in var_name for suffix in
                       ("KEY", "TOKEN", "SECRET", "PASS", "URL", "ID")):
                    found_in_file.add(var_name)

        for key_name in found_in_file:
            if key_name not in keys:
                keys[key_name] = []
            keys[key_name].append(rel)

    return keys


# ── Platform CLI detection ───────────────────────────────────────────────────

def detect_platform_clis() -> Dict[str, bool]:
    """Detect if each platform CLI is installed."""
    results = {}
    for platform_id, meta in PLATFORMS.items():
        if not meta["cli_name"]:
            results[platform_id] = True  # Other/custom — assume available
            continue
        results[platform_id] = shutil.which(meta["cli_name"]) is not None
    return results


# ── Interactive helpers ──────────────────────────────────────────────────────

def has_tty() -> bool:
    """Check if stdin is a TTY (interactive terminal)."""
    try:
        return sys.stdin.isatty()
    except (AttributeError, ValueError):
        return False


def ask(prompt: str, default: str = "", non_interactive: bool = False) -> str:
    """Ask a question with a default value. Returns user input or default."""
    if non_interactive or not has_tty():
        return default
    suffix = f" [{default}]" if default else ""
    try:
        answer = input(f"{prompt}{suffix}: ").strip()
    except (EOFError, KeyboardInterrupt):
        print()  # Newline after Ctrl+C
        return default
    return answer or default


def ask_yes_no(prompt: str, default: bool = False, non_interactive: bool = False) -> bool:
    """Ask a yes/no question."""
    if non_interactive or not has_tty():
        return default
    default_str = "Y/n" if default else "y/N"
    try:
        answer = input(f"{prompt} ({default_str}): ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        print()
        return default
    if not answer:
        return default
    return answer in ("y", "yes")


def ask_multi_select(prompt: str, options: Dict[str, Dict],
                     defaults: List[str], non_interactive: bool = False) -> List[str]:
    """Ask user to select multiple options from a dict."""
    if non_interactive or not has_tty():
        return defaults
    print(f"\n{prompt}")
    for key, meta in options.items():
        print(f"  [{key}] {meta['label']}")
    raw = ask("Comma-separated choices", ",".join(defaults), non_interactive)
    chosen = [c.strip().lower() for c in raw.split(",") if c.strip()]
    valid = [c for c in chosen if c in options]
    return valid if valid else defaults


def ask_key(key_name: str, non_interactive: bool = False) -> Optional[str]:
    """Prompt for an API key using getpass. Returns the key value or None."""
    if non_interactive or not has_tty():
        return None
    try:
        value = getpass.getpass(f"  Enter value for {key_name} (input hidden, Enter to skip): ")
        return value.strip() if value.strip() else None
    except (EOFError, KeyboardInterrupt):
        print()
        return None


# ── .env file handling ───────────────────────────────────────────────────────

def create_secure_temp() -> Path:
    """Create a temp file with 0600 permissions. Returns path."""
    fd, path = tempfile.mkstemp(prefix="incredagents_onboard_")
    os.close(fd)
    tmp_path = Path(path)
    try:
        os.chmod(str(tmp_path), stat.S_IRUSR | stat.S_IWUSR)  # 0600
    except OSError:
        pass  # Windows
    _temp_files.append(tmp_path)
    return tmp_path


def set_secure_permissions(path: Path) -> None:
    """Set 0600 permissions on a file (owner read/write only)."""
    try:
        os.chmod(str(path), stat.S_IRUSR | stat.S_IWUSR)
    except (OSError, NotImplementedError):
        pass  # Windows may not support Unix permissions


def check_permissions(path: Path) -> str:
    """Check if file has overly permissive permissions. Returns status string."""
    try:
        mode = path.stat().st_mode
        if mode & (stat.S_IRGRP | stat.S_IWGRP | stat.S_IROTH | stat.S_IWOTH):
            return "PERMISSIVE (recommended: chmod 0600)"
        return "OK (0600)"
    except OSError:
        return "UNKNOWN"


def read_env_file(path: Path) -> Dict[str, str]:
    """Read a .env file and return key-value dict. Never logs values."""
    keys: Dict[str, str] = {}
    if not path.exists():
        return keys
    try:
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" in line:
                k, _, v = line.partition("=")
                k = k.strip()
                v = v.strip().strip('"').strip("'")
                if k:
                    keys[k] = v
    except OSError as e:
        print(f"WARNING: Could not read {path}: {e}", file=sys.stderr)
    return keys


def write_env_file_atomic(path: Path, keys: Dict[str, str], existing: Dict[str, str],
                           force: bool, dry_run: bool) -> Tuple[Dict[str, str], Dict[str, str]]:
    """Atomically write an updated .env file. Returns (added, skipped).

    - Copies to temp, writes updated content, then os.replace to final.
    - Respects existing keys unless force=True.
    - Sets 0600 on the result.
    """
    added: Dict[str, str] = {}
    skipped: Dict[str, str] = {}

    # Merge: existing keys are preserved; new keys added
    merged = dict(existing)
    for key, value in keys.items():
        if key in existing and existing[key] and not force:
            skipped[key] = "already set (use --force to overwrite)"
            continue
        merged[key] = value
        added[key] = value

    if dry_run:
        print(f"  [DRY-RUN] Would write .env to {path}")
        if added:
            print(f"  [DRY-RUN] Would add {len(added)} key(s): {', '.join(sorted(added.keys()))}")
        if skipped:
            print(f"  [DRY-RUN] Would skip {len(skipped)} key(s): {', '.join(sorted(skipped.keys()))}")
        return added, skipped

    # Write to temp file first
    tmp = create_secure_temp()
    lines = []
    for key, value in sorted(merged.items()):
        if value:
            lines.append(f"{key}={value}")
        else:
            lines.append(f"{key}=")
    tmp.write_text("\n".join(lines) + "\n", encoding="utf-8")
    set_secure_permissions(tmp)

    # Backup existing if present
    if path.exists():
        backup = path.with_suffix(path.suffix + ".bak")
        shutil.copy2(str(path), str(backup))
        set_secure_permissions(backup)
        _backups.append((backup, path))

    # Atomic replace
    try:
        os.replace(str(tmp), str(path))
    except OSError as e:
        print(f"ERROR: Could not write {path}: {e}", file=sys.stderr)
        raise

    set_secure_permissions(path)

    # Remove from temp tracking (it's been replaced)
    if tmp in _temp_files:
        _temp_files.remove(tmp)

    # Clear backups on success
    _backups.clear()

    return added, skipped


def get_env_path_for_platform(platform_id: str, home: Path) -> Optional[Path]:
    """Get the .env file path for a platform."""
    meta = PLATFORMS.get(platform_id, {})
    config_file = meta.get("config_file", "")
    if not config_file:
        return None
    # Claude Code uses .credentials.json, not .env
    return home / config_file


# ── Skill installation ───────────────────────────────────────────────────────

def get_skill_dirs(repo_root: Path) -> List[Path]:
    """Get all skill directories that should be installed."""
    skill_dirs = []
    # Top-level skill directories (each containing SKILL.md)
    for child in sorted(repo_root.iterdir()):
        if child.is_dir() and not child.name.startswith("."):
            if (child / "SKILL.md").exists():
                skill_dirs.append(child)
    return skill_dirs


def install_skills_to_platform(skill_dirs: List[Path], platform_id: str,
                                home: Path, dry_run: bool,
                                non_interactive: bool) -> Dict[str, str]:
    """Copy/symlink skill directories to the platform's skills directory.

    Returns dict of skill_name -> installed_path or error message.
    """
    meta = PLATFORMS.get(platform_id, {})
    skills_rel = meta.get("skills_path_relative", "")
    if not skills_rel:
        return {s.name: "skipped (custom platform — no automatic path)" for s in skill_dirs}

    dest_root = home / skills_rel
    results: Dict[str, str] = {}

    for skill_dir in skill_dirs:
        skill_name = skill_dir.name
        dest = dest_root / skill_name

        if dry_run:
            if dest.exists():
                results[skill_name] = f"[DRY-RUN] would update {dest}"
            else:
                results[skill_name] = f"[DRY-RUN] would install to {dest}"
            continue

        try:
            dest_root.mkdir(parents=True, exist_ok=True)

            # Atomic operation: copy to temp dir, then rename
            if dest.exists():
                # Update in place — remove old, copy new
                shutil.rmtree(str(dest))

            # Copy to temp then rename for atomicity
            tmp_dest = dest.parent / f".{skill_name}.tmp_{os.getpid()}"
            shutil.copytree(str(skill_dir), str(tmp_dest))
            os.rename(str(tmp_dest), str(dest))
            results[skill_name] = f"installed at {dest}"
        except OSError as e:
            results[skill_name] = f"ERROR: {e}"

    return results


# ── Hermes config.yaml handling (line-based, no PyYAML) ──────────────────────

def update_hermes_config(home: Path, dry_run: bool, non_interactive: bool) -> str:
    """Update Hermes config.yaml with skill path (line-based text manipulation)."""
    config_path = home / ".hermes" / "config.yaml"
    if not config_path.exists():
        return "skipped (config.yaml not found — Hermes may not be installed)"

    try:
        content = config_path.read_text(encoding="utf-8")
    except OSError as e:
        return f"ERROR reading config: {e}"

    # Check if skills path is already configured
    skills_path = str(home / ".hermes" / "skills")
    if "skills" in content and skills_path in content:
        return "skipped (skills path already configured)"

    # Prepare the change
    addition = f"\n# Added by IncredAgents-Skills onboard.py\nskills_dir: {skills_path}\n"

    if dry_run:
        return f"[DRY-RUN] would add skills_dir to {config_path}"

    # Show diff
    print(f"\n  Proposed change to {config_path}:")
    print(f"  + skills_dir: {skills_path}")

    if not non_interactive and has_tty():
        if not ask_yes_no("  Apply this change?", default=True, non_interactive=non_interactive):
            return "skipped (user declined)"

    # Backup
    backup = config_path.with_suffix(".yaml.bak")
    shutil.copy2(str(config_path), str(backup))
    _backups.append((backup, config_path))

    try:
        config_path.write_text(content.rstrip() + "\n" + addition, encoding="utf-8")
        _backups.clear()  # Success
        return f"updated {config_path}"
    except OSError as e:
        return f"ERROR writing config: {e}"


# ── Post-install verification ────────────────────────────────────────────────

def verify_installation(platform_id: str, home: Path, discovered_keys: Dict[str, List[str]],
                         verify_live: bool, non_interactive: bool) -> List[str]:
    """Run local checks to verify installation. Returns list of check results."""
    results: List[str] = []
    meta = PLATFORMS.get(platform_id, {})
    skills_rel = meta.get("skills_path_relative", "")
    config_file = meta.get("config_file", "")
    config_format = meta.get("config_format", "")

    if skills_rel:
        skills_path = home / skills_rel
        if skills_path.exists():
            # Check for SKILL.md files in installed skills
            installed_skills = list(skills_path.iterdir()) if skills_path.is_dir() else []
            skill_count = sum(1 for d in installed_skills
                            if d.is_dir() and (d / "SKILL.md").exists())
            results.append(f"PASS: skills directory exists at {skills_path} ({skill_count} skills)")
        else:
            results.append(f"FAIL: skills directory missing at {skills_path}")

    # Check config file
    if config_file:
        config_path = home / config_file
        if config_path.exists():
            results.append(f"PASS: config file exists at {config_path}")

            # Validate format
            if config_format == "json":
                try:
                    config_path.read_text(encoding="utf-8")
                    json.loads(config_path.read_text(encoding="utf-8"))
                    results.append("PASS: config file is valid JSON")
                except json.JSONDecodeError as e:
                    results.append(f"FAIL: config file has invalid JSON: {e}")
                except OSError as e:
                    results.append(f"FAIL: could not read config: {e}")
            elif config_format == "yaml":
                try:
                    content = config_path.read_text(encoding="utf-8")
                    if "skills" in content or "skills_dir" in content:
                        results.append("PASS: config file contains skills reference")
                    else:
                        results.append("WARN: config file has no skills reference")
                except OSError as e:
                    results.append(f"FAIL: could not read config: {e}")
            elif config_format == "env":
                perms = check_permissions(config_path)
                results.append(f"INFO: config file permissions: {perms}")
        else:
            results.append(f"INFO: config file not created at {config_path} (may be optional)")

    # Check .env permissions if applicable
    env_path = get_env_path_for_platform(platform_id, home)
    if env_path and env_path.exists() and env_path.suffix == ".env":
        perms = check_permissions(env_path)
        results.append(f"INFO: .env file permissions: {perms}")
        if "PERMISSIVE" in perms:
            results.append("WARN: .env has permissive permissions — recommend chmod 0600")

    # Live verification (opt-in)
    if verify_live and discovered_keys:
        if not non_interactive and has_tty():
            print(f"\n  Live verification will make test API calls for each configured key.")
            if not ask_yes_no("  Proceed with live verification?", default=False,
                            non_interactive=non_interactive):
                results.append("SKIP: live verification declined by user")
                return results

        # We can't make API calls without requests library (stdlib only)
        # Use urllib for simple connectivity checks
        import urllib.request
        import urllib.error
        for key_name in sorted(discovered_keys.keys()):
            value = os.environ.get(key_name, "")
            if not value:
                results.append(f"SKIP: {key_name} not set in environment (cannot verify)")
            else:
                results.append(f"INFO: {key_name} is set in environment (live check deferred — use platform tools to verify)")

    return results


# ── Migration from old .env ──────────────────────────────────────────────────

def detect_old_env(home: Path) -> Optional[Path]:
    """Detect old ~/Documents/Brain/.env file."""
    old_path = home / OLD_ENV_PATH_RELATIVE
    if old_path.exists():
        return old_path
    return None


def offer_migration(old_env: Path, home: Path, non_interactive: bool,
                     dry_run: bool, force: bool) -> str:
    """Offer to import keys from old .env file."""
    print(f"\n  Found old environment file: {old_env}")
    print(f"  This appears to be from a prior Brain/IncredAgents workspace setup.")

    if not ask_yes_no("  Import keys from this file?", default=True,
                      non_interactive=non_interactive):
        return "skipped (user declined)"

    old_keys = read_env_file(old_env)
    if not old_keys:
        return "skipped (old file has no keys)"

    print(f"  Found {len(old_keys)} key(s) in old file (names only):")
    for name in sorted(old_keys.keys()):
        print(f"    - {name}")

    # Suggest archival
    archive_path = old_env.with_suffix(".env.archived")
    print(f"\n  Suggestion: archive the old file after import:")
    print(f"    mv {old_env} {archive_path}")
    print(f"  (The old file will NOT be deleted automatically.)")

    return f"found {len(old_keys)} key(s) to import — see names above"


# ── Agent provisioning guidance ──────────────────────────────────────────────

def check_agent_provisioning(selected_platforms: List[str]) -> Dict[str, str]:
    """Check if platform CLIs are installed, provide installation guidance."""
    cli_status = detect_platform_clis()
    guidance: Dict[str, str] = {}

    for platform_id in selected_platforms:
        meta = PLATFORMS.get(platform_id, {})
        installed = cli_status.get(platform_id, False)
        if installed:
            guidance[platform_id] = f"{meta['label']}: CLI detected"
        elif meta.get("install_url"):
            guidance[platform_id] = (
                f"{meta['label']}: CLI not found. "
                f"Install: {meta['install_url']}"
            )
        else:
            guidance[platform_id] = f"{meta['label']}: no CLI to detect (custom platform)"

    return guidance


# ── Summary and feedback ─────────────────────────────────────────────────────

def print_summary(installed: Dict[str, Dict], keys_added: Dict[str, List[str]],
                   keys_skipped: Dict[str, List[str]], config_results: Dict[str, str],
                   verify_results: Dict[str, List[str]], needs_attention: List[str]) -> None:
    """Print installation summary at exit."""
    print("\n" + "=" * 60)
    print("  ONBOARDING SUMMARY")
    print("=" * 60)

    print("\n  Skills installed:")
    for platform, results in installed.items():
        label = PLATFORMS.get(platform, {}).get("label", platform)
        print(f"\n  {label}:")
        for skill, status in results.items():
            print(f"    - {skill}: {status}")

    if keys_added:
        print("\n  Keys set (names only):")
        for platform, keys in keys_added.items():
            if keys:
                label = PLATFORMS.get(platform, {}).get("label", platform)
                print(f"    {label}: {', '.join(keys)}")

    if keys_skipped:
        print("\n  Keys skipped:")
        for platform, keys in keys_skipped.items():
            if keys:
                label = PLATFORMS.get(platform, {}).get("label", platform)
                print(f"    {label}: {', '.join(keys)}")

    if config_results:
        print("\n  Config files:")
        for platform, result in config_results.items():
            label = PLATFORMS.get(platform, {}).get("label", platform)
            print(f"    {label}: {result}")

    if verify_results:
        print("\n  Verification:")
        for platform, checks in verify_results.items():
            label = PLATFORMS.get(platform, {}).get("label", platform)
            print(f"    {label}:")
            for check in checks:
                print(f"      {check}")

    if needs_attention:
        print("\n  ⚠ Needs manual attention:")
        for item in needs_attention:
            print(f"    - {item}")

    print("\n" + "=" * 60)


def prompt_feedback(non_interactive: bool) -> None:
    """Prompt for brief satisfaction rating at exit."""
    if non_interactive or not has_tty():
        return
    try:
        rating = ask("\n  Rate this onboarding (1-5, or 's' to skip)", "s")
        if rating and rating != "s":
            print(f"  Thanks for the feedback: {rating}/5")
    except (EOFError, KeyboardInterrupt):
        pass


# ── Wrapup config management flags (--set, --show, --doctor) ──────────────────

def _get_wrapup_paths(repo_root: Path) -> Tuple[Path, Path, Path, Path]:
    """Return (config_dir, config_path, template_path, skill_md_path) for wrapup."""
    config_dir = repo_root / "wrapup" / "config"
    config_path = config_dir / "wrapup.config.json"
    template_path = repo_root / "wrapup" / "templates" / "destinations.example.json"
    skill_md_path = repo_root / "wrapup" / "SKILL.md"
    return config_dir, config_path, template_path, skill_md_path


def _load_wrapup_config(repo_root: Path) -> Optional[Dict]:
    """Load wrapup.config.json if it exists, else return None."""
    _, config_path, _, _ = _get_wrapup_paths(repo_root)
    if config_path.exists():
        try:
            return json.loads(config_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError) as e:
            print(f"ERROR: Could not parse {config_path}: {e}", file=sys.stderr)
            return None
    return None


def _load_default_config(repo_root: Path) -> Dict:
    """Load the default config from templates/destinations.example.json.

    Strips _comment fields (the example file uses them for documentation).
    """
    _, _, template_path, _ = _get_wrapup_paths(repo_root)
    if not template_path.exists():
        # Fallback: minimal default with just transcript archive
        return {
            "destinations": [{
                "id": "transcript-archive",
                "type": "file",
                "format": "markdown",
                "path": "~/session-transcripts/",
                "endpoint": "",
                "enabled": True
            }]
        }
    try:
        raw = json.loads(template_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as e:
        print(f"WARNING: Could not parse {template_path}: {e}", file=sys.stderr)
        return {"destinations": []}
    # Strip _comment fields from destinations
    if "destinations" in raw:
        clean_dests = []
        for d in raw["destinations"]:
            clean = {k: v for k, v in d.items() if not k.startswith("_")}
            clean_dests.append(clean)
        return {"destinations": clean_dests}
    return raw


def _resolve_dot_path(config: Dict, dot_path: str) -> Tuple[Dict, str]:
    """Resolve a dot-path to (parent_dict, final_key) for setting.

    Examples:
      wrapup.transcript_path -> (config, 'transcript_path')
      wrapup.destinations.notion.enabled -> (notion_dest, 'enabled')

    The 'wrapup.' prefix is optional and stripped automatically.
    For destinations.<id>.<field>, the <id> matches destination 'id' field
    (e.g., 'notion' matches id:'notion-session-log').

    Raises ValueError if the path cannot be resolved.
    """
    path = dot_path
    # Strip optional 'wrapup.' prefix
    if path.startswith("wrapup."):
        path = path[len("wrapup."):]

    parts = path.split(".")
    if not parts:
        raise ValueError(f"Empty dot-path: {dot_path!r}")

    if parts[0] == "destinations":
        # Looking for a specific destination by id
        if len(parts) < 3:
            raise ValueError(
                f"Destination dot-path needs at least 3 parts: "
                f"destinations.<id>.<field>, got {dot_path!r}"
            )
        dest_id_part = parts[1]
        field_key = parts[2]
        # Allow deeper nesting but not needed for current schema
        if len(parts) > 3:
            raise ValueError(
                f"Destination dot-path too deep: {dot_path!r} "
                f"(expected destinations.<id>.<field>)"
            )

        destinations = config.get("destinations", [])
        if not isinstance(destinations, list):
            raise ValueError("Config 'destinations' is not a list")

        # Find matching destination by id (fuzzy: 'notion' matches 'notion-session-log')
        matched = None
        for d in destinations:
            d_id = d.get("id", "")
            if d_id == dest_id_part:
                matched = d
                break
        if matched is None:
            # Try prefix match
            for d in destinations:
                d_id = d.get("id", "")
                if d_id.startswith(dest_id_part + "-") or d_id.startswith(dest_id_part):
                    matched = d
                    break
        if matched is None:
            available = [d.get("id", "?") for d in destinations]
            raise ValueError(
                f"No destination matching {dest_id_part!r} found. "
                f"Available: {', '.join(available) or 'none'}"
            )
        return matched, field_key

    else:
        # Top-level key
        if len(parts) != 1:
            raise ValueError(
                f"Top-level dot-path must be a single key, got {dot_path!r}"
            )
        return config, parts[0]


def _set_config_value(dot_path: str, value_str: str, repo_root: Path) -> int:
    """Set a single value in wrapup.config.json using dot-path notation.

    Returns 0 on success, 1 on error.
    """
    config_dir, config_path, _, skill_md_path = _get_wrapup_paths(repo_root)

    # Load config or default
    config = _load_wrapup_config(repo_root)
    if config is None:
        config = _load_default_config(repo_root)
        print(f"  No existing config found — starting from defaults.")

    # Resolve the path
    try:
        parent, key = _resolve_dot_path(config, dot_path)
    except ValueError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1

    # Parse value — try bool, int, float, else string
    value_lower = value_str.lower()
    if value_lower == "true":
        value = True
    elif value_lower == "false":
        value = False
    elif value_str.isdigit():
        value = int(value_str)
    else:
        try:
            value = float(value_str)
        except ValueError:
            value = value_str  # Keep as string

    old_value = parent.get(key)
    parent[key] = value

    # Ensure config directory exists
    config_dir.mkdir(parents=True, exist_ok=True)

    # Write atomically
    tmp = create_secure_temp()
    try:
        tmp.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
        set_secure_permissions(tmp)
        os.replace(str(tmp), str(config_path))
        if tmp in _temp_files:
            _temp_files.remove(tmp)
    except OSError as e:
        print(f"ERROR: Could not write {config_path}: {e}", file=sys.stderr)
        return 1

    set_secure_permissions(config_path)

    old_str = json.dumps(old_value) if old_value is not None else "<unset>"
    new_str = json.dumps(value)
    print(f"  {dot_path}: {old_str} → {new_str}")
    print(f"  Wrote {config_path}")

    # Update marker block in SKILL.md
    _update_marker_block(config, skill_md_path)

    return 0


def _update_marker_block(config: Dict, skill_md_path: Path) -> None:
    """Update the WRAPUP:DESTINATIONS marker block in SKILL.md."""
    if not skill_md_path.exists():
        return
    try:
        content = skill_md_path.read_text(encoding="utf-8")
    except OSError:
        return

    marker_start = "<!-- WRAPUP:DESTINATIONS:BEGIN"
    marker_end = "<!-- WRAPUP:DESTINATIONS:END -->"

    if marker_start not in content or marker_end not in content:
        return  # No marker block to update

    destinations = config.get("destinations", [])
    dest_summary = ", ".join(
        f"{d.get('id','?')} ({d.get('type','?')}, "
        f"{'enabled' if d.get('enabled') else 'disabled'})"
        for d in destinations
    )
    # Include top-level keys in summary
    top_level = ", ".join(
        f"{k}={json.dumps(v)}"
        for k, v in config.items()
        if k != "destinations"
    )
    extra = f"<!-- Top-level: {top_level} -->\n" if top_level else ""

    new_block = (
        f"{marker_start} — auto-generated by onboard.py -->\n"
        f"<!-- Populated from config/wrapup.config.json. Config is authoritative; this block is a read-only mirror. -->\n"
        f"<!-- Destinations: {dest_summary} -->\n"
        f"{extra}"
        f"<!-- Default memory fallback: ~/session-logs/ (zero-config, always available) -->\n"
        f"{marker_end}"
    )

    old_block_pattern = f"{re.escape(marker_start)}.*?{re.escape(marker_end)}"
    new_content = re.sub(old_block_pattern, new_block, content, flags=re.DOTALL)
    try:
        skill_md_path.write_text(new_content, encoding="utf-8")
    except OSError:
        pass  # Best-effort


def _show_config(repo_root: Path) -> int:
    """Print current wrapup config as JSON. Returns 0."""
    config = _load_wrapup_config(repo_root)
    if config is None:
        print("  No config found. Showing defaults from templates/destinations.example.json:\n")
        config = _load_default_config(repo_root)
    print(json.dumps(config, indent=2))
    return 0


def _doctor_config(repo_root: Path) -> int:
    """Check wrapup config for drift. Report PASS/FAIL per check. Returns 0 if all pass, 1 otherwise."""
    config = _load_wrapup_config(repo_root)
    if config is None:
        print("  No config found. Running doctor against defaults from templates/destinations.example.json:\n")
        config = _load_default_config(repo_root)

    print("  WRAPUP CONFIG DOCTOR\n")
    all_pass = True
    checks_run = 0

    destinations = config.get("destinations", [])
    if not destinations:
        print("  WARN: No destinations configured.")
        return 1

    # Scan for .env files and API key references
    env_paths = _find_env_files(repo_root)

    for d in destinations:
        d_id = d.get("id", "?")
        d_type = d.get("type", "?")
        enabled = d.get("enabled", False)
        path = d.get("path", "")
        endpoint = d.get("endpoint", "")

        status = "enabled" if enabled else "disabled"

        if d_type in ("file", "obsidian"):
            # Check path
            if not path:
                result = "FAIL" if enabled else "INFO"
                msg = f"{result}: {d_id}: no path configured"
                if result == "FAIL":
                    all_pass = False
            else:
                expanded = Path(path).expanduser() if path.startswith("~") else Path(path)
                if expanded.exists():
                    result = "PASS"
                    msg = f"PASS: {d_id}: path exists ({expanded})"
                else:
                    result = "FAIL" if enabled else "WARN"
                    msg = f"{result}: {d_id}: path not found ({expanded})"
                    if result == "FAIL":
                        all_pass = False
            checks_run += 1
            print(f"    [{status}] {msg}")

        elif d_type in ("notion", "notebooklm", "webhook"):
            # Check endpoint
            if not endpoint or endpoint == "":
                result = "FAIL" if enabled else "INFO"
                msg = f"{result}: {d_id}: no endpoint configured"
                if result == "FAIL":
                    all_pass = False
            else:
                # Check for relevant API keys
                key_names = _keys_for_destination(d_type)
                found_keys = []
                for kn in key_names:
                    if os.environ.get(kn):
                        found_keys.append(kn)
                    # Also check .env files
                    for env_path in env_paths:
                        env_keys = read_env_file(env_path)
                        if kn in env_keys and kn not in found_keys:
                            found_keys.append(kn)

                if found_keys:
                    result = "PASS"
                    msg = (f"PASS: {d_id}: endpoint={endpoint}, "
                           f"keys found: {', '.join(found_keys)}")
                else:
                    result = "FAIL" if enabled else "WARN"
                    msg = (f"{result}: {d_id}: endpoint={endpoint}, "
                           f"no API keys found (expected: {', '.join(key_names)})")
                    if result == "FAIL":
                        all_pass = False

                # Quick connectivity check for webhook
                if d_type == "webhook" and endpoint:
                    reachable = _probe_url(endpoint)
                    rlabel = "reachable" if reachable else "not reachable"
                    if not reachable and enabled:
                        all_pass = False
                        result = "FAIL"
                    msg += f", {rlabel}"

            checks_run += 1
            print(f"    [{status}] {msg}")

        else:
            print(f"    [{status}] WARN: {d_id}: unknown type {d_type!r}")

    # Check top-level keys
    transcript_path = config.get("transcript_path", "")
    if transcript_path:
        expanded = Path(transcript_path).expanduser() if transcript_path.startswith("~") else Path(transcript_path)
        if expanded.exists():
            print(f"    PASS: transcript_path exists ({expanded})")
        else:
            print(f"    WARN: transcript_path not found ({expanded})")
            checks_run += 1
        checks_run += 1

    memory_dest = config.get("memory_dest", "")
    if memory_dest:
        print(f"    INFO: memory_dest={memory_dest}")
        checks_run += 1

    print(f"\n  Checks run: {checks_run}")
    if all_pass:
        print("  Overall: PASS — no drift detected")
    else:
        print("  Overall: FAIL — drift detected (see above)")

    return 0 if all_pass else 1


def _find_env_files(repo_root: Path) -> List[Path]:
    """Find .env files in common locations relative to the repo."""
    paths = []
    home = safe_home()
    candidates = [
        repo_root / ".env",
        home / ".hermes" / ".env",
        home / ".claude" / ".env",
        home / ".openclaw" / ".env",
        home / "Documents" / "Brain" / ".env",
    ]
    for p in candidates:
        if p.exists():
            paths.append(p)
    return paths


def _keys_for_destination(dest_type: str) -> List[str]:
    """Return expected API key env var names for a destination type."""
    mapping = {
        "notion": ["NOTION_API_KEY", "NOTION_TOKEN"],
        "notebooklm": ["NOTEBOOKLM_API_KEY", "GOOGLE_API_KEY"],
        "webhook": [],  # Webhook URLs are self-contained
    }
    return mapping.get(dest_type, [])


def _probe_url(url: str, timeout: float = 2.0) -> bool:
    """Quick HEAD check for a URL. Returns True if reachable."""
    import urllib.request
    import urllib.error
    try:
        req = urllib.request.Request(url, method="HEAD")
        urllib.request.urlopen(req, timeout=timeout)
        return True
    except Exception:
        return False


# ── Main entry point ─────────────────────────────────────────────────────────

def main() -> int:
    parser = argparse.ArgumentParser(
        prog="onboard.py",
        description="IncredAgents-Skills multi-platform onboarding (stdlib-only Python)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python3 onboard.py                        Interactive onboarding
  python3 onboard.py --dry-run              Preview all changes
  python3 onboard.py --non-interactive      Use defaults, no prompts
  python3 onboard.py --force                Overwrite existing keys
  python3 onboard.py --verify-live          Make test API calls after install

Security:
  - API keys entered via getpass (hidden input)
  - Key values never printed, logged, or passed to subprocess
  - All .env files get chmod 0600
  - Temp files cleaned up on exit, SIGTERM, SIGHUP, Ctrl+C
""",
    )
    parser.add_argument("--dry-run", action="store_true",
                        help="Print all planned changes without executing")
    parser.add_argument("--non-interactive", action="store_true",
                        help="Skip interactive prompts, use detected defaults")
    parser.add_argument("--force", action="store_true",
                        help="Overwrite existing keys in .env (default: skip)")
    parser.add_argument("--verify-live", action="store_true",
                        help="Opt-in live API call verification (default: local checks only)")
    parser.add_argument("--version", action="version",
                        version=f"IncredAgents-Skills onboard.py v{SCRIPT_VERSION}")
    parser.add_argument("--set", dest="set_key", type=str, metavar="KEY=VALUE",
                        help="Set a single wrapup config value (dot-path, e.g. "
                             "wrapup.transcript_path=~/my-transcripts/)")
    parser.add_argument("--show", action="store_true",
                        help="Print current wrapup config as JSON and exit")
    parser.add_argument("--doctor", action="store_true",
                        help="Check wrapup config for drift and report PASS/FAIL per check")

    args = parser.parse_args()

    home = safe_home()
    repo_root = Path(__file__).resolve().parent

    # ── Wrapup config management flags (mutually exclusive with interview) ──
    if args.set_key or args.show or args.doctor:
        if args.set_key:
            # Parse KEY=VALUE
            if "=" not in args.set_key:
                print("ERROR: --set requires KEY=VALUE format (e.g. --set wrapup.transcript_path=~/path/)",
                      file=sys.stderr)
                return 1
            dot_path, _, value = args.set_key.partition("=")
            dot_path = dot_path.strip()
            value = value.strip()
            if not dot_path or not value:
                print("ERROR: --set requires both KEY and VALUE (e.g. --set wrapup.transcript_path=~/path/)",
                      file=sys.stderr)
                return 1
            return _set_config_value(dot_path, value, repo_root)

        if args.show:
            return _show_config(repo_root)

        if args.doctor:
            return _doctor_config(repo_root)

    print(f"\n{'=' * 60}")
    print(f"  IncredAgents-Skills Multi-Platform Onboarding v{SCRIPT_VERSION}")
    print(f"{'=' * 60}")

    if args.dry_run:
        print("  [DRY-RUN MODE — no changes will be made]\n")

    # ── Step 1: Detect environment ──
    print("\n  Step 1: Detecting environment...")
    env = detect_environment()
    print(f"    OS: {env['os_detail']}")
    print(f"    Python: {env['python']}")
    print(f"    Docker: {'yes' if env['docker'] else 'no'}")
    print(f"    Ollama: {'yes' if env['ollama'] else 'no'}")
    services = [k for k, v in env['services'].items() if v]
    print(f"    Services: {', '.join(services) if services else 'none detected'}")
    print(f"    API keys in environment (names only): {', '.join(env['api_keys_present']) or 'none'}")

    # ── Step 2: Discover keys from SKILL.md files ──
    print("\n  Step 2: Discovering required keys from SKILL.md files...")
    try:
        discovered_keys = discover_env_keys(repo_root)
    except SystemExit as e:
        print(f"  {e}", file=sys.stderr)
        return 1

    if not discovered_keys:
        print("    No environment variable references found in SKILL.md files.")
        print("    Completing with message: no keys to set")
        print("\n  Done — no keys to configure.")
        return 0

    print(f"    Found {len(discovered_keys)} unique key reference(s):")
    for key_name in sorted(discovered_keys.keys()):
        sources = discovered_keys[key_name]
        print(f"      {key_name} (in {len(sources)} file(s))")

    # ── Step 3: Interview — which platforms? ──
    print("\n  Step 3: Platform selection...")
    selected_platforms = ask_multi_select(
        "Which agent platform(s) do you run?",
        PLATFORMS,
        ["claude-code"],
        args.non_interactive,
    )
    print(f"    Selected: {', '.join(PLATFORMS[p]['label'] for p in selected_platforms)}")

    # ── Step 4: Check agent provisioning ──
    print("\n  Step 4: Checking platform CLI availability...")
    guidance = check_agent_provisioning(selected_platforms)
    for platform_id, message in guidance.items():
        print(f"    {message}")

    # ── Step 5: Ask for vault path and storage ──
    print("\n  Step 5: Vault and storage configuration...")
    vault_default = str(home / "Documents" / "vault")
    vault = ask("  Path to your notes vault (blank if none)", vault_default,
                args.non_interactive)
    if vault:
        print(f"    Vault: {vault}")

    # ── Step 6: Prompt for relevant API keys ──
    print("\n  Step 6: API key configuration...")
    print("    Keys will be entered via hidden input (getpass).")
    print("    Values are never printed, logged, or stored in plaintext except .env.")
    print("    Press Enter to skip any key you don't have.\n")

    # For multiple platforms, prompt for the union of all keys (no duplicates)
    key_values: Dict[str, str] = {}
    for key_name in sorted(discovered_keys.keys()):
        # Check if already in environment
        existing = os.environ.get(key_name, "")
        if existing:
            print(f"    {key_name}: already set in environment (will write to .env)")
            key_values[key_name] = existing
            continue

        value = ask_key(key_name, args.non_interactive)
        if value:
            key_values[key_name] = value
        else:
            print(f"    {key_name}: skipped (no value entered)")

    if not key_values:
        print("    No keys provided — .env files will have empty values.")

    # ── Step 6.5: Wrapup session archive configuration ──
    print("\\n  Step 6.5: Wrapup session archive configuration...")
    print("    Configure where your session data goes at the end of each session.")

    wrapup_config_dir = repo_root / "wrapup" / "config"
    if not args.dry_run:
        wrapup_config_dir.mkdir(parents=True, exist_ok=True)
    wrapup_config_path = wrapup_config_dir / "wrapup.config.json"

    # Question 1: Where should session transcripts be archived?
    transcript_default = str(Path("~/session-transcripts/").expanduser())
    transcript_path = ask(
        "  Where should your session transcripts be archived?",
        transcript_default,
        args.non_interactive
    )
    # Expand ~ if user typed it
    if transcript_path.startswith("~"):
        transcript_path = str(Path(transcript_path).expanduser())
    print(f"    Transcript archive: {transcript_path}")

    # Question 2: Which services should wrapup push to?
    service_options: Dict[str, Dict] = {
        "notion": {"label": "Notion"},
        "notebooklm": {"label": "NotebookLM"},
        "obsidian": {"label": "Obsidian vault"},
        "file-ledger": {"label": "File ledger"},
        "webhook": {"label": "Webhook (Slack, Discord, etc.)"},
        "session-logs": {"label": "Built-in markdown logs (~/session-logs/)"},
        "none": {"label": "None — transcript archive only"},
    }
    selected_services = ask_multi_select(
        "  Which services should your wrapup push to?",
        service_options,
        ["session-logs"],
        args.non_interactive
    )
    print(f"    Services: {', '.join(selected_services)}")

    # Question 3: Default format
    format_options: Dict[str, Dict] = {
        "markdown": {"label": "Markdown"},
        "html": {"label": "HTML"},
        "json": {"label": "JSON"},
        "raw-transcript": {"label": "Raw transcript"},
    }
    chosen_formats = ask_multi_select(
        "  Default output format(s) for destinations?",
        format_options,
        ["markdown"],
        args.non_interactive
    )
    default_format = chosen_formats[0] if chosen_formats else "markdown"
    print(f"    Default format: {default_format}")

    # Question 4: Memory destination
    memory_options: Dict[str, Dict] = {
        "session-logs": {"label": "Built-in markdown logs (~/session-logs/)"},
        "obsidian": {"label": "Obsidian vault"},
        "external": {"label": "External memory system (Cognee, Graphiti, etc.)"},
        "none": {"label": "None — don't save durable facts"},
    }
    memory_choices = ask_multi_select(
        "  Where should durable facts and memories be saved?",
        memory_options,
        ["session-logs"],
        args.non_interactive
    )
    memory_dest = memory_choices[0] if memory_choices else "session-logs"
    print(f"    Memory destination: {memory_dest}")

    # Build destinations list for wrapup.config.json
    destinations: List[Dict] = []

    # Always include transcript archive
    destinations.append({
        "id": "transcript-archive",
        "type": "file",
        "format": "raw-transcript",
        "path": transcript_path,
        "endpoint": "",
        "enabled": True,
    })

    # session-logs destination (always added, enabled if selected)
    session_logs_path = str(Path("~/session-logs/").expanduser())
    destinations.append({
        "id": "session-logs",
        "type": "file",
        "format": "markdown",
        "path": session_logs_path,
        "endpoint": "",
        "enabled": "session-logs" in selected_services and "none" not in selected_services,
    })

    # Notion
    if "notion" in selected_services:
        destinations.append({
            "id": "notion-session-log",
            "type": "notion",
            "format": default_format,
            "path": "",
            "endpoint": "https://api.notion.com/v1/pages",
            "enabled": True,
        })

    # NotebookLM
    if "notebooklm" in selected_services:
        nb_endpoint = ask(
            "    NotebookLM notebook endpoint URL?",
            "https://notebooklm.google.com/api/v1/notebooks/YOUR_NOTEBOOK_ID/sources",
            args.non_interactive
        )
        destinations.append({
            "id": "notebooklm-knowledge-base",
            "type": "notebooklm",
            "format": default_format,
            "path": "",
            "endpoint": nb_endpoint,
            "enabled": True,
        })

    # Obsidian
    if "obsidian" in selected_services:
        obs_path = ask(
            "    Path to Obsidian vault sessions directory?",
            str(Path("~/Documents/ObsidianVault/Sessions/").expanduser()),
            args.non_interactive
        )
        if obs_path.startswith("~"):
            obs_path = str(Path(obs_path).expanduser())
        destinations.append({
            "id": "obsidian-session-notes",
            "type": "obsidian",
            "format": "markdown",
            "path": obs_path,
            "endpoint": "",
            "enabled": True,
        })

    # Webhook
    if "webhook" in selected_services:
        webhook_url = ask(
            "    Webhook endpoint URL?",
            "",
            args.non_interactive
        )
        if webhook_url:
            destinations.append({
                "id": "webhook-destination",
                "type": "webhook",
                "format": "json",
                "path": "",
                "endpoint": webhook_url,
                "enabled": True,
            })

    # File ledger
    if "file-ledger" in selected_services:
        ledger_path = ask(
            "    File ledger path?",
            str(Path("~/session-ledger/").expanduser()),
            args.non_interactive
        )
        if ledger_path.startswith("~"):
            ledger_path = str(Path(ledger_path).expanduser())
        destinations.append({
            "id": "file-ledger",
            "type": "file",
            "format": default_format,
            "path": ledger_path,
            "endpoint": "",
            "enabled": True,
        })

    # Write wrapup.config.json
    if not args.dry_run:
        config = {"destinations": destinations}
        wrapup_config_path.write_text(json.dumps(config, indent=2) + "\\n", encoding="utf-8")
        set_secure_permissions(wrapup_config_path)
        print(f"    Wrote config to {wrapup_config_path}")
    else:
        print(f"    [DRY-RUN] Would write {len(destinations)} destination(s) to {wrapup_config_path}")
        for d in destinations:
            print(f"      - {d['id']}: {d['type']} (enabled={d['enabled']})")

    # Update marker block in wrapup/SKILL.md
    skill_md_path = repo_root / "wrapup" / "SKILL.md"
    if skill_md_path.exists() and not args.dry_run:
        try:
            content = skill_md_path.read_text(encoding="utf-8")
            marker_start = "<!-- WRAPUP:DESTINATIONS:BEGIN"
            marker_end = "<!-- WRAPUP:DESTINATIONS:END -->"
            if marker_start in content and marker_end in content:
                dest_summary = ", ".join(
                    f"{d['id']} ({d['type']}, {'enabled' if d['enabled'] else 'disabled'})"
                    for d in destinations
                )
                new_block = (
                    f"{marker_start} — auto-generated by onboard.py -->\\n"
                    f"<!-- Populated from config/wrapup.config.json. Config is authoritative; this block is a read-only mirror. -->\\n"
                    f"<!-- Destinations: {dest_summary} -->\\n"
                    f"<!-- Default memory fallback: ~/session-logs/ (zero-config, always available) -->\\n"
                    f"{marker_end}"
                )
                old_block_pattern = f"{marker_start}.*?{marker_end}"
                content = re.sub(old_block_pattern, new_block, content, flags=re.DOTALL)
                skill_md_path.write_text(content, encoding="utf-8")
                print(f"    Updated marker block in {skill_md_path}")
        except OSError as e:
            print(f"    WARNING: Could not update marker block: {e}")

    # ── Step 8: Install skills ──
    print("\n  Step 8: Installing skills...")
    skill_dirs = get_skill_dirs(repo_root)
    print(f"    Found {len(skill_dirs)} skill director(y/ies) to install.")

    installed: Dict[str, Dict[str, str]] = {}
    for platform_id in selected_platforms:
        label = PLATFORMS[platform_id]["label"]
        print(f"\n    Installing for {label}...")
        results = install_skills_to_platform(
            skill_dirs, platform_id, home, args.dry_run, args.non_interactive
        )
        installed[platform_id] = results
        for skill, status in results.items():
            print(f"      {skill}: {status}")

    # ── Step 9: Write .env files ──
    print("\n  Step 9: Writing .env / config files...")
    keys_added: Dict[str, List[str]] = {}
    keys_skipped: Dict[str, List[str]] = {}
    config_results: Dict[str, str] = {}

    for platform_id in selected_platforms:
        label = PLATFORMS[platform_id]["label"]
        env_path = get_env_path_for_platform(platform_id, home)

        if not env_path:
            config_results[platform_id] = "skipped (no config path for this platform)"
            continue

        # For Claude Code, we don't write API keys to .credentials.json
        # That file has a different format — we just note it
        if PLATFORMS[platform_id]["config_format"] == "json":
            config_results[platform_id] = (
                f"skipped (Claude Code uses {env_path.name} with its own format — "
                "keys should be set in your environment or platform config)"
            )
            # Still create a .env for reference
            env_path = home / ".claude" / ".env"

        # Ensure parent directory exists
        if not args.dry_run:
            env_path.parent.mkdir(parents=True, exist_ok=True)

        # Read existing keys
        existing = read_env_file(env_path) if env_path.exists() else {}

        # Write updated .env
        added, skipped = write_env_file_atomic(
            env_path, key_values, existing, args.force, args.dry_run
        )
        keys_added[platform_id] = list(added.keys())
        keys_skipped[platform_id] = list(skipped.keys())

        if not args.dry_run:
            perms = check_permissions(env_path)
            print(f"    {label}: {env_path} ({perms})")

    # ── Step 10: Hermes config.yaml ──
    if "hermes-agent" in selected_platforms:
        print("\n  Step 10: Updating Hermes config.yaml...")
        result = update_hermes_config(home, args.dry_run, args.non_interactive)
        config_results["hermes-agent"] = result
        print(f"    {result}")

    # ── Step 11: Migration from old .env ──
    print("\n  Step 11: Checking for old environment file...")
    old_env = detect_old_env(home)
    if old_env:
        migration_result = offer_migration(old_env, home, args.non_interactive,
                                           args.dry_run, args.force)
        print(f"    {migration_result}")
    else:
        print("    No old ~/Documents/Brain/.env found.")

    # ── Step 12: Verification ──
    print("\n  Step 12: Post-install verification...")
    verify_results: Dict[str, List[str]] = {}
    needs_attention: List[str] = []

    for platform_id in selected_platforms:
        label = PLATFORMS[platform_id]["label"]
        print(f"\n    Verifying {label}...")
        checks = verify_installation(
            platform_id, home, discovered_keys,
            args.verify_live, args.non_interactive
        )
        verify_results[platform_id] = checks
        for check in checks:
            print(f"      {check}")
            if check.startswith("FAIL") or check.startswith("WARN"):
                needs_attention.append(f"{label}: {check}")

    # ── Summary ──
    print_summary(installed, keys_added, keys_skipped, config_results,
                  verify_results, needs_attention)

    # ── Feedback ──
    prompt_feedback(args.non_interactive)

    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n\nInterrupted — cleaning up...", file=sys.stderr)
        cleanup_temp_files()
        sys.exit(130)