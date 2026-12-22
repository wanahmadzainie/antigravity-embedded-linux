#!/usr/bin/env bash
# Register or remove this repository's plugins/ directory in
# ~/.gemini/config/plugins.json and validate plugins with `agy` if installed.

set -euo pipefail

SCRIPT_NAME="$(basename -- "$0")"
readonly SCRIPT_NAME
SCRIPT_SOURCE="${BASH_SOURCE[0]}"
while [ -L "${SCRIPT_SOURCE}" ]; do
    SCRIPT_LINK_DIR="$(cd -P -- "$(dirname -- "${SCRIPT_SOURCE}")" && pwd -P)"
    SCRIPT_SOURCE="$(readlink -- "${SCRIPT_SOURCE}")"
    case "${SCRIPT_SOURCE}" in
        /*) ;;
        *) SCRIPT_SOURCE="${SCRIPT_LINK_DIR}/${SCRIPT_SOURCE}" ;;
    esac
done
SCRIPT_DIR="$(cd -P -- "$(dirname -- "${SCRIPT_SOURCE}")" && pwd -P)"
REPO_ROOT="$(cd -P -- "${SCRIPT_DIR}/.." && pwd -P)"
readonly PLUGINS_DIR="${REPO_ROOT}/plugins"

usage() {
    cat <<EOF
Usage: ${SCRIPT_NAME} [--dry-run] [--uninstall] [--help]

Registers (or removes) '${PLUGINS_DIR}' in '\${HOME}/.gemini/config/plugins.json'
so Antigravity CLI (agy) loads all bundled plugins globally across workspaces.

Options:
  -n, --dry-run     Show planned changes without modifying files
  -u, --uninstall   Remove this repository's plugins/ entry from plugins.json
  -h, --help        Show this help message
EOF
}

DRY_RUN=0
UNINSTALL=0

while [ $# -gt 0 ]; do
    case "$1" in
        -n|--dry-run)
            DRY_RUN=1
            shift
            ;;
        -u|--uninstall)
            UNINSTALL=1
            shift
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            printf '%s: ERROR: unknown option: %s\n' "${SCRIPT_NAME}" "$1" >&2
            usage >&2
            exit 1
            ;;
    esac
done

if [ -z "${HOME:-}" ] || [ ! -d "${HOME}" ]; then
    printf '%s: ERROR: HOME is unset or not a valid directory\n' "${SCRIPT_NAME}" >&2
    exit 1
fi

readonly CONFIG_DIR="${HOME}/.gemini/config"
readonly PLUGINS_JSON="${CONFIG_DIR}/plugins.json"

if ! command -v python3 >/dev/null 2>&1; then
    printf '%s: ERROR: python3 is required to safely update %s\n' "${SCRIPT_NAME}" "${PLUGINS_JSON}" >&2
    exit 1
fi

if [ "${UNINSTALL}" -eq 0 ]; then
    if [ ! -d "${PLUGINS_DIR}" ]; then
        printf '%s: ERROR: plugins directory not found: %s\n' "${SCRIPT_NAME}" "${PLUGINS_DIR}" >&2
        exit 1
    fi

    PLUGIN_COUNT=0
    shopt -s nullglob
    for plugin_dir in "${PLUGINS_DIR}"/*/; do
        [ -f "${plugin_dir}plugin.json" ] || continue
        PLUGIN_COUNT=$((PLUGIN_COUNT + 1))
        if command -v agy >/dev/null 2>&1; then
            printf 'Validating plugin: %s\n' "${plugin_dir%/}"
            agy plugin validate --strict "${plugin_dir%/}"
        fi
    done
    shopt -u nullglob

    if [ "${PLUGIN_COUNT}" -eq 0 ]; then
        printf '%s: ERROR: no valid plugins (plugin.json) found under %s\n' "${SCRIPT_NAME}" "${PLUGINS_DIR}" >&2
        exit 1
    fi

    if ! command -v agy >/dev/null 2>&1; then
        printf '%s: WARNING: agy CLI not found on PATH; skipped plugin validation.\n' "${SCRIPT_NAME}" >&2
    fi
fi

if [ "${DRY_RUN}" -eq 0 ] && [ "${UNINSTALL}" -eq 0 ]; then
    if [ ! -d "${CONFIG_DIR}" ]; then
        mkdir -p -- "${CONFIG_DIR}"
        chmod 0700 -- "${CONFIG_DIR}"
    fi
fi

python3 - "${PLUGINS_JSON}" "${PLUGINS_DIR}" "${UNINSTALL}" "${DRY_RUN}" <<'EOF'
import json
import os
import pathlib
import stat
import sys
import tempfile

config_path = pathlib.Path(sys.argv[1])
plugins_dir = os.path.realpath(sys.argv[2])
uninstall = sys.argv[3] == "1"
dry_run = sys.argv[4] == "1"


def canonical_entry_path(value):
    if not isinstance(value, str) or not value:
        return None
    if value.startswith("~"):
        value = os.path.expanduser(value)
    if os.path.isabs(value):
        return os.path.realpath(value)
    return None


def matches_plugins_dir(entry):
    if not isinstance(entry, dict):
        return False
    raw = entry.get("path")
    return raw == plugins_dir or canonical_entry_path(raw) == plugins_dir


for parent in (config_path.parent.parent, config_path.parent):
    if os.path.lexists(parent) and not parent.is_dir():
        sys.exit(f"ERROR: {parent} is not a directory")

if config_path.is_dir():
    sys.exit(f"ERROR: {config_path} is a directory, expected a JSON file")

target_path = config_path
if config_path.is_symlink():
    resolved = pathlib.Path(os.path.realpath(config_path))
    if resolved.is_symlink():
        sys.exit(f"ERROR: {config_path} is a circular symlink")
    if resolved.is_dir():
        sys.exit(f"ERROR: {config_path} points to a directory: {resolved}")
    if not uninstall and not resolved.parent.is_dir():
        sys.exit(f"ERROR: symlink {config_path} points to missing directory: {resolved.parent}")
    target_path = resolved

existing_mode = 0o600
if target_path.exists():
    st = target_path.stat()
    existing_mode = stat.S_IMODE(st.st_mode)
    raw_text = target_path.read_text(encoding="utf-8")
    if raw_text.strip():
        try:
            data = json.loads(raw_text)
        except json.JSONDecodeError as exc:
            sys.exit(f"ERROR: {config_path} contains invalid JSON: {exc}")
    else:
        data = {}
elif uninstall:
    print(f"Not present: {config_path} does not exist")
    sys.exit(0)
else:
    data = {}

if not isinstance(data, dict):
    sys.exit(f"ERROR: {config_path} does not contain a JSON object")

entries = data.setdefault("entries", [])
if not isinstance(entries, list):
    sys.exit(f"ERROR: 'entries' in {config_path} must be a JSON array")

if uninstall:
    new_entries = [e for e in entries if not matches_plugins_dir(e)]
    if len(new_entries) == len(entries):
        print(f"Not present: {plugins_dir} in {config_path}")
        sys.exit(0)
    if dry_run:
        print(f"[DRY-RUN] Would remove entry path {plugins_dir} from {config_path}")
        sys.exit(0)
    data["entries"] = new_entries
    status = "Removed"
else:
    if any(matches_plugins_dir(e) for e in entries):
        print(f"Already present: {plugins_dir} -> {config_path}")
        sys.exit(0)
    if dry_run:
        print(f"[DRY-RUN] Would add entry path {plugins_dir} to {config_path}")
        sys.exit(0)
    entries.append({"path": plugins_dir})
    status = "Added"

fd, tmp_path = tempfile.mkstemp(prefix=".plugins.json.", dir=str(target_path.parent))
try:
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        os.fchmod(f.fileno(), existing_mode)
        json.dump(data, f, indent=2)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp_path, target_path)
except Exception:
    try:
        os.unlink(tmp_path)
    except OSError:
        pass
    raise

print(f"{status}: {plugins_dir} -> {config_path}")
EOF
