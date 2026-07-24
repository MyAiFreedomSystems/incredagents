#!/usr/bin/env python3
"""Validate a routing-matrix.yaml against the expected schema.

Usage:
    python3 routing-matrix/scripts/validate.py path/to/routing-matrix.yaml

Reports:
    - Missing required top-level keys
    - Duplicate role assignments
    - Malformed fallback chains
    - Banned models inadvertently assigned to roles
    - Missing required role fields (primary, provider, fallback_chain)
"""

import sys
import yaml
from pathlib import Path

REQUIRED_TOP_KEYS = ["version", "policy", "roles", "validation", "banned"]
REQUIRED_ROLES = [
    "orchestrator", "advisor1", "advisor2", "advisor3",
    "builder", "qa", "linter", "kaizen1", "kaizen2", "logger"
]
OPTIONAL_ROLES = ["researcher", "council_deliberator", "council_chairman"]
REQUIRED_ROLE_FIELDS = ["primary", "provider", "fallback_chain", "lens", "strength"]


def load_yaml(path: str) -> dict:
    try:
        with open(path) as f:
            return yaml.safe_load(f)
    except FileNotFoundError:
        print(f"ERROR: File not found: {path}")
        sys.exit(1)
    except yaml.YAMLError as e:
        print(f"ERROR: Invalid YAML: {e}")
        sys.exit(1)


def format_fallback(fb) -> str:
    """Format a fallback entry for display."""
    if isinstance(fb, str):
        return fb
    if isinstance(fb, dict):
        return f"{fb.get('provider', '?')}/{fb.get('model', '?')}"
    return str(fb)


def validate(matrix: dict, path: str) -> int:
    errors = 0

    # Top-level keys
    for key in REQUIRED_TOP_KEYS:
        if key not in matrix:
            print(f"MISSING top-level key: '{key}'")
            errors += 1

    if "policy" in matrix:
        policy = matrix["policy"]
        if not isinstance(policy, dict):
            print("ERROR: 'policy' must be a mapping")
            errors += 1

    if "banned" in matrix:
        banned = matrix["banned"] or []
        banned_ids = set()
        for b in banned:
            if isinstance(b, dict) and "id" in b:
                banned_ids.add(b["id"])
    else:
        banned_ids = set()

    if "roles" not in matrix or not isinstance(matrix["roles"], dict):
        print("ERROR: 'roles' must be a mapping with role entries")
        return errors + 1

    roles = matrix["roles"]
    assigned_models = {}  # model_id -> [role_names]

    for role_name in REQUIRED_ROLES:
        if role_name not in roles:
            print(f"MISSING required role: '{role_name}'")
            errors += 1
            continue

        role = roles[role_name]
        if not isinstance(role, dict):
            print(f"ERROR: role '{role_name}' is not a mapping")
            errors += 1
            continue

        for field in REQUIRED_ROLE_FIELDS:
            if field not in role:
                print(f"MISSING field '{field}' in role '{role_name}'")
                errors += 1

        model_id = role.get("primary", "")
        if model_id and not model_id.startswith("<"):
            assigned_models.setdefault(model_id, []).append(role_name)

        # Check banned model in role
        if model_id in banned_ids:
            print(f"BANNED MODEL in role: '{model_id}' assigned to '{role_name}'")
            errors += 1

        # Validate fallback chain entries
        fallback = role.get("fallback_chain", [])
        if isinstance(fallback, list):
            for entry in fallback:
                fb_id = format_fallback(entry)
                if fb_id in banned_ids:
                    print(f"BANNED MODEL in fallback chain: '{fb_id}' in role '{role_name}'")
                    errors += 1
        elif fallback:
            print(f"ERROR: 'fallback_chain' in role '{role_name}' must be a list")
            errors += 1

    # Check for duplicate model assignments in adjacent roles
    sequence = [(rn, roles[rn].get("sequence_order")) for rn in REQUIRED_ROLES if rn in roles]
    sequence.sort(key=lambda x: x[1] if x[1] is not None else 999)
    if matrix.get("policy", {}).get("no_repeat_model_in_sequence", True):
        for i in range(len(sequence) - 1):
            curr_role = sequence[i][0]
            next_role = sequence[i + 1][0]
            curr_model = roles[curr_role].get("primary", "")
            next_model = roles[next_role].get("primary", "")
            if curr_model and next_model and curr_model == next_model:
                if not curr_model.startswith("<"):
                    print(f"REPEAT MODEL in sequence: '{curr_model}' in '{curr_role}' and '{next_role}'")
                    errors += 1

    # Check optional roles
    for role_name in OPTIONAL_ROLES:
        if role_name in roles:
            role = roles[role_name]
            if isinstance(role, dict):
                for field in REQUIRED_ROLE_FIELDS:
                    if field not in role:
                        print(f"MISSING field '{field}' in optional role '{role_name}'")
                        errors += 1

    # Warn on unlisted roles
    all_known = set(REQUIRED_ROLES + OPTIONAL_ROLES)
    for role_name in roles:
        if role_name not in all_known and matrix.get("validation", {}).get("warn_on_unlisted_role", True):
            print(f"WARNING: Unlisted role '{role_name}' (not in required or optional set)")

    return errors


def main():
    if len(sys.argv) != 2:
        print(f"Usage: {sys.argv[0]} <path-to-routing-matrix.yaml>")
        sys.exit(1)

    path = sys.argv[1]
    matrix = load_yaml(path)
    errors = validate(matrix, path)

    if errors == 0:
        print(f"VALID: {path} — all checks passed")
        sys.exit(0)
    else:
        print(f"\n{errors} error(s) found in {path}")
        sys.exit(1)


if __name__ == "__main__":
    main()
