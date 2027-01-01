#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
source ./release-config.sh
valid_domain a.b.example.com
for host in a.b invalid localhost:80 'evil|host' '-bad.org' bad..org a-.org; do
  if valid_domain "$host"; then exit 1; fi
done
testfile=$(mktemp)
trap 'rm -f "$testfile"' EXIT
check() {
  local expected=$1 settings=$2 requested=$3 mode=$4 result=deny
  printf '%s\n' "$settings" > "$testfile"
  if release_config "$testfile" "$requested" "$mode"; then result=allow; fi
  [[ "$expected" == "$result" ]] || { echo 'Unexpected config result'; exit 1; }
}
base=$'SITE_DOMAIN=preview.example.org\nADMIN_PATH=staff-example/'
preview="$base"$'\nSITE_STAGE=preview'
live="$base"$'\nSITE_STAGE=live\nRECOVERY_ROOT=/mnt/backup'
check allow "$preview" '' --sample
check allow "$live" preview.example.org ''
check deny "$live" '' --sample
check deny "$base" '' ''
check deny "$preview" wrong.org ''
check deny "$preview"$'\nSITE_STAGE=live' '' ''
check deny "$preview"$'\nexport SITE_STAGE=live' '' ''
check deny "$base"$'\nSITE_STAGE="live"' '' ''
check deny "$base"$'\nSITE_STAGE=live' '' ''
check deny "$live/../other" '' ''
check deny "${live/preview.example.org/localhost}" '' ''
check allow "${preview/preview.example.org/localhost}" localhost --sample
echo "Release config checks passed"
