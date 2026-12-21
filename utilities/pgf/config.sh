#!/bin/bash
# config.sh — pgf's layered settings (#257; doc/pgf.md). Source-only.
# Later wins: default, user env.conf, checkout .pgf.conf, environment, CLI.
# Files are parsed, never sourced, and only PGF_CONF_KEYS are accepted.

PGF_CONF_KEYS=(PGF_FOAM_BASHRC YADE_TRUNK YADE_BIN YADE_PYTHONPATH
  PGF_BUILD_ROOT PGF_RUN_ROOT PGF_CASE_ROOT PGF_YADE PGF_MPI PGF_BUILD PGF_PARAVIEW)
# What each key means, for pgf setup and pgf help config.
declare -gA PGF_CONF_DESC=(
  [PGF_FOAM_BASHRC]="OpenFOAM etc/bashrc sourced before every build and run"
  [YADE_TRUNK]="Yade source tree (PgfCoupling, mpy.py), for the pin checks; default: the submodule"
  [YADE_BIN]="yade binary for DEM (--yade) runs"
  [YADE_PYTHONPATH]="yade's Python modules; default: found beside YADE_BIN"
  [PGF_BUILD_ROOT]="the build store; default: \$WM_PROJECT_USER_DIR/pgf-builds"
  [PGF_RUN_ROOT]="scratch: test runs and temporary files; default: \$TMPDIR/pgf-runs-\$USER"
  [PGF_CASE_ROOT]="where pgf copy puts cases, as <branch>/<case>; default: \$WM_PROJECT_USER_DIR/run"
  [PGF_YADE]="1: use the DEM (--yade) variant by default"
  [PGF_MPI]="Open MPI networking: auto, loopback (lo only) or default"
  [PGF_BUILD]="the build to use (pgf use); default auto: the build of the checkout pgf runs from"
  [PGF_PARAVIEW]="ParaView install whose bin/ pgf view runs, e.g. a Kitware binary; default: the one on PATH"
)

# Resolved value and its layer per key: PGF_CONF_VAL[k], PGF_CONF_SRC[k].
declare -gA PGF_CONF_VAL=() PGF_CONF_SRC=() PGF_CONF_CLI=()

pgf_conf_user_file() {
  printf '%s/pgf/env.conf' "${XDG_CONFIG_HOME:-${HOME:-}/.config}"
}

# pgf_checkout_name — the checkout pgf runs from, by its directory name.
pgf_checkout_name() {
  printf '%s' "${PGF_ROOT##*/}"
}

pgf_conf_checkout_file() {
  printf '%s/.pgf.conf' "$PGF_ROOT"
}

# pgf_conf_checkout_read_file — the checkout file to read: .pgf.conf, else the
#   old name .pgf-env.conf (#274), for a deprecation period.
pgf_conf_checkout_read_file() {
  local new old="$PGF_ROOT/.pgf-env.conf"
  new="$(pgf_conf_checkout_file)"
  if [ ! -e "$new" ] && [ -e "$old" ]; then
    printf '%s' "$old"
  else
    printf '%s' "$new"
  fi
}

# pgf_records_dir — small run records (pgf run log, pgf test results).
pgf_records_dir() {
  printf '%s/pgf/runs' "${XDG_STATE_HOME:-${HOME:-}/.local/state}"
}

pgf_conf_known_key() {
  local k
  for k in "${PGF_CONF_KEYS[@]}"; do [ "$k" = "$1" ] && return 0; done
  return 1
}

# pgf_conf_check_value KEY VALUE — enumerated keys only take their values.
pgf_conf_check_value() {
  case "$1" in
  PGF_YADE) [[ "$2" =~ ^[01]$ ]] || { echo "PGF_YADE must be 0 or 1, not '$2'"; return 1; } ;;
  PGF_MPI) [[ "$2" =~ ^(auto|loopback|default)$ ]] ||
    { echo "PGF_MPI must be auto, loopback or default, not '$2'"; return 1; } ;;
  esac
  return 0
}

# pgf_conf_parse FILE LAYER — fold FILE into PGF_CONF_VAL; on a bad line set
#   PGF_CONF_ERR to "FILE:LINE: reason" and return 1.
pgf_conf_parse() {
  local file="$1" layer="$2" line n=0 key val why
  [ -e "$file" ] || return 0
  [ -r "$file" ] || { PGF_CONF_ERR="$file: not readable"; return 1; }
  while IFS= read -r line || [ -n "$line" ]; do
    n=$((n + 1))
    line="${line%$'\r'}"
    [[ "$line" =~ ^[[:space:]]*(#.*)?$ ]] && continue
    [[ "$line" =~ ^([A-Za-z_][A-Za-z0-9_]*)=(.*)$ ]] ||
      { PGF_CONF_ERR="$file:$n: expected KEY=value, got '$line'"; return 1; }
    key="${BASH_REMATCH[1]}" val="${BASH_REMATCH[2]}"
    pgf_conf_known_key "$key" || { PGF_CONF_ERR="$file:$n: unknown key '$key'"; return 1; }
    [ "$key" != PGF_BUILD ] || [ "$layer" != user ] ||
      { PGF_CONF_ERR="$file:$n: PGF_BUILD selects a build per worktree or terminal, not per user"; return 1; }
    if [[ "$val" =~ ^\"(.*)\"$ ]] || [[ "$val" =~ ^\'(.*)\'$ ]]; then val="${BASH_REMATCH[1]}"; fi
    [[ "$val" == "~/"* ]] && val="$HOME/${val:2}"
    why="$(pgf_conf_check_value "$key" "$val")" || { PGF_CONF_ERR="$file:$n: $why"; return 1; }
    PGF_CONF_VAL[$key]="$val"
    PGF_CONF_SRC[$key]="$layer $file:$n"
  done <"$file"
}

# pgf_conf_resolve — run all layers and export every key that ends up set; on
#   error set PGF_CONF_ERR and return 1. Runs after env -i, so "env" means the
#   allowlisted caller variables.
pgf_conf_resolve() {
  local k msg f
  PGF_CONF_VAL=() PGF_CONF_SRC=()
  PGF_CONF_VAL[PGF_YADE]=0 PGF_CONF_SRC[PGF_YADE]="default"
  PGF_CONF_VAL[PGF_MPI]=auto PGF_CONF_SRC[PGF_MPI]="default"
  pgf_conf_parse "$(pgf_conf_user_file)" user || return 1
  f="$(pgf_conf_checkout_read_file)"
  if [ "${f##*/}" = .pgf-env.conf ] && [ -z "${PGF_NOTED_OLD_CONF:-}" ]; then
    echo "pgf: note: reading $f (old name); rename it to .pgf.conf" >&2
    export PGF_NOTED_OLD_CONF=1
  fi
  pgf_conf_parse "$f" checkout || return 1
  for k in "${PGF_CONF_KEYS[@]}"; do
    if [ -n "${PGF_CONF_CLI[$k]+x}" ]; then
      PGF_CONF_VAL[$k]="${PGF_CONF_CLI[$k]}" PGF_CONF_SRC[$k]="cli"
    elif [ -n "${!k+x}" ]; then
      msg="$(pgf_conf_check_value "$k" "${!k}")" || { PGF_CONF_ERR="environment: $msg"; return 1; }
      PGF_CONF_VAL[$k]="${!k}" PGF_CONF_SRC[$k]="env"
    fi
    if [ -n "${PGF_CONF_VAL[$k]+x}" ]; then
      export "$k=${PGF_CONF_VAL[$k]}"
    fi
  done
}

# pgf_conf_set_cli KEY=VALUE — the CLI layer (pgf --set).
pgf_conf_set_cli() {
  local key="${1%%=*}" val="${1#*=}" why
  [ "$key" != "$1" ] || { echo "--set needs KEY=VALUE, got '$1'"; return 1; }
  pgf_conf_known_key "$key" || { echo "--set: unknown key '$key' (known: ${PGF_CONF_KEYS[*]})"; return 1; }
  why="$(pgf_conf_check_value "$key" "$val")" || { echo "--set: $why"; return 1; }
  PGF_CONF_CLI[$key]="$val"
}

# pgf_conf_defaults ASSOC — the default directories into the named array; the
#   build store and case root need OpenFOAM's user dir (pgf_build_info).
pgf_conf_defaults() {
  local -n _d="$1"
  _d[PGF_RUN_ROOT]="${TMPDIR:-/tmp}/pgf-runs-$(id -un)"
  [ -n "${PGF_CONF_VAL[PGF_BUILD_ROOT]+x}" ] && [ -n "${PGF_CONF_VAL[PGF_CASE_ROOT]+x}" ] && return 0
  declare -F pgf_build_info >/dev/null || return 0
  pgf_build_info
  _d[PGF_BUILD_ROOT]="${PGF_INFO_ROOT:-}" _d[PGF_CASE_ROOT]="${PGF_INFO_CASES:-}"
}

# pgf_conf_print — the effective values and where each came from, the layer
#   column aligned after the longest value; unset directories show their default.
pgf_conf_print() {
  local k cf w=1 v src
  local -A shown=() def=()
  pgf_conf_defaults def
  cf="$(pgf_conf_checkout_read_file)"
  printf 'config files:\n  user:     %s%s\n  checkout: %s%s\n' \
    "$(pgf_tilde "$(pgf_conf_user_file)")" "$([ -e "$(pgf_conf_user_file)" ] || echo ' (absent)')" \
    "$(pgf_tilde "$cf")" "$([ -e "$cf" ] || echo ' (absent)')"
  for k in "${PGF_CONF_KEYS[@]}"; do
    shown[$k]="-"
    [ -n "${PGF_CONF_VAL[$k]+x}" ] && shown[$k]="$(pgf_tilde "${PGF_CONF_VAL[$k]}")"
    [ -z "${PGF_CONF_VAL[$k]+x}" ] && [ -n "${def[$k]:-}" ] && shown[$k]="$(pgf_tilde "${def[$k]}")"
    [ ${#shown[$k]} -gt "$w" ] && w=${#shown[$k]}
  done
  echo "settings:"
  for k in "${PGF_CONF_KEYS[@]}"; do
    src="${PGF_CONF_SRC[$k]:-unset}"
    [ "$src" = unset ] && [ -n "${def[$k]:-}" ] && src=default
    [ "$src" = "${src#* }" ] || src="${src%% *} $(pgf_tilde "${src#* }")"
    printf "  %-16s %-${w}s  [%s]\n" "$k" "${shown[$k]}" "$src"
  done
}

# pgf_conf_write FILE LAYER ASSOC — write the keys of the named associative
#   array to FILE, in PGF_CONF_KEYS order, atomically.
pgf_conf_write() {
  local file="$1" layer="$2" k tmp
  local -n _vals="$3"
  mkdir -p "${file%/*}" || return 1
  tmp="$file.tmp.$$"
  {
    echo "# pgf settings ($layer layer); see doc/pgf.md or pgf help config. KEY=value, parsed not sourced."
    for k in "${PGF_CONF_KEYS[@]}"; do
      if [ -n "${_vals[$k]+x}" ]; then printf '%s=%s\n' "$k" "${_vals[$k]}"; fi
    done
  } >"$tmp" && mv -f "$tmp" "$file" || { rm -f "$tmp"; return 1; }
  [ "$layer" != checkout ] || [ ! -e "$PGF_ROOT/.pgf-env.conf" ] ||
    echo "pgf: note: $PGF_ROOT/.pgf-env.conf (old name) is no longer read; delete it" >&2
}

# pgf_conf_json — the effective values and layers as one JSON object.
pgf_conf_json() {
  local k args=()
  for k in "${PGF_CONF_KEYS[@]}"; do
    if [ -n "${PGF_CONF_VAL[$k]+x}" ]; then
      args+=("$k" 1 "${PGF_CONF_VAL[$k]}" "${PGF_CONF_SRC[$k]}")
    else
      args+=("$k" 0 "" unset)
    fi
  done
  python3 - "$(pgf_conf_user_file)" "$(pgf_conf_checkout_read_file)" "${args[@]}" <<'PY'
import json, os, sys
user, checkout, rest = sys.argv[1], sys.argv[2], sys.argv[3:]
settings = {}
for i in range(0, len(rest), 4):
    k, isset, val, src = rest[i:i + 4]
    settings[k] = {"value": val if isset == "1" else None, "layer": src.split(" ")[0], "source": src}
files = {n: {"path": p, "exists": os.path.exists(p)} for n, p in (("user", user), ("checkout", checkout))}
print(json.dumps({"files": files, "settings": settings}, indent=2))
PY
}
