#!/usr/bin/env bash
# Sourced by start.sh. Keep the release safety checks and Compose on the same values.
valid_domain() {
  [[ "$1" == localhost ]] && return 0
  [[ ${#1} -le 253 && "$1" =~ ^([a-zA-Z0-9]([a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,63}$ ]]
}

literal_setting() {
  local key=$1 file=$2 line value='' count=0
  while IFS= read -r line || [[ -n "$line" ]]; do
    if [[ "$line" =~ ^[[:space:]]*(export[[:space:]]+)?${key}([[:space:]=:]|$) ]]; then
      [[ "$line" == "$key="* ]] || return 1
      value=${line#*=}
      count=$((count + 1))
    fi
  done < "$file"
  [[ "$count" == 1 && -n "$value" ]] || return 1
  printf '%s' "$value"
}

release_config() {
  local file=$1 requested=$2 mode=$3
  export SITE_STAGE SITE_DOMAIN ADMIN_PATH
  SITE_STAGE=$(literal_setting SITE_STAGE "$file") || return 1
  SITE_DOMAIN=$(literal_setting SITE_DOMAIN "$file") || return 1
  ADMIN_PATH=$(literal_setting ADMIN_PATH "$file") || return 1
  valid_domain "$SITE_DOMAIN" || return 1
  [[ -z "$requested" || "$requested" == "$SITE_DOMAIN" ]] || return 1
  [[ "$ADMIN_PATH" =~ ^[a-zA-Z0-9_-]+/$ && "$ADMIN_PATH" != staff-change-me/ ]] || return 1
  [[ -z "$mode" || "$mode" == --sample ]] || return 1
  if [[ "$SITE_STAGE" == live ]]; then
    [[ -z "$mode" && "$SITE_DOMAIN" != localhost ]] || return 1
    export RECOVERY_ROOT
    RECOVERY_ROOT=$(literal_setting RECOVERY_ROOT "$file") || return 1
    [[ "$RECOVERY_ROOT" =~ ^(/[a-zA-Z0-9_-]+)+$ ]] || return 1
  else
    [[ "$SITE_STAGE" == preview ]]
  fi
}
