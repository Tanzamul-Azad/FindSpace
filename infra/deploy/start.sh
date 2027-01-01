#!/usr/bin/env bash
# Builds and starts the whole site on this machine, the first time and every time after.
#   infra/deploy/start.sh findspace.duckdns.org            the site, with an empty database
#   infra/deploy/start.sh findspace.duckdns.org --sample   and the example places, for a preview
# The first run writes infra/deploy/.env with new random secrets; later runs keep it.
set -euo pipefail
cd "$(dirname "$0")"

source ./release-config.sh
domain=${1:-}
[[ $# -le 2 && ( -z "${2:-}" || "${2:-}" == --sample ) ]] || exit 1
if [[ -n "$domain" ]] && ! valid_domain "$domain"; then
  echo 'Use a DNS hostname without a scheme, port or path.' >&2
  exit 1
fi
if [ ! -f .env ]; then
  [ -n "$domain" ] || { echo "Give the site's address: start.sh name.duckdns.org" >&2; exit 1; }
  (
    umask 077
    # A failed substitution inside sed would otherwise leave a blank credential.
    django_key=$(openssl rand -hex 40)
    database_password=$(openssl rand -hex 24)
    staff_suffix=$(openssl rand -hex 6)
    [[ "$django_key" =~ ^[a-f0-9]{80}$ && "$database_password" =~ ^[a-f0-9]{48}$ && "$staff_suffix" =~ ^[a-f0-9]{12}$ ]]
    generated=$(mktemp .env.XXXXXXXX)
    trap 'rm -f "$generated"' EXIT
    sed -e "s|^SITE_DOMAIN=.*|SITE_DOMAIN=$domain|" \
      -e "s|^DJANGO_SECRET_KEY=.*|DJANGO_SECRET_KEY=$django_key|" \
      -e "s|^POSTGRES_PASSWORD=.*|POSTGRES_PASSWORD=$database_password|" \
      -e "s|^ADMIN_PATH=.*|ADMIN_PATH=staff-$staff_suffix/|" \
      .env.example > "$generated"
    # Publish complete credentials once, never clobber a concurrent first run.
    mv -n "$generated" .env
  )
fi

release_config .env "$domain" "${2:-}" || {
  echo 'Invalid or conflicting domain, stage, admin path, recovery root or sample option.' >&2
  exit 1
}
files=(-f compose.prod.yaml)
if [[ "$SITE_STAGE" == live ]]; then
  files+=(-f compose.recovery.yaml)
  recovery=$RECOVERY_ROOT
  mountpoint -q "$recovery" && test -f "$recovery/.remote-ready" && test -d "$recovery/wal" || {
    echo 'Mount the protected recovery target before a live release.' >&2
    exit 1
  }
fi
compose() { docker compose "${files[@]}" --env-file .env "$@"; }
compose config --quiet

compose up -d --build --remove-orphans
echo "Waiting for the API..."
healthy="fetch('http://api:8000/v1/health').then((r) => process.exit(r.ok ? 0 : 1), () => process.exit(1))"
for attempt in $(seq 60); do
  compose exec -T web node -e "$healthy" && break
  [ "$attempt" -lt 60 ] || { compose logs --tail 60 api; exit 1; }
  sleep 3
done

if [ "${2:-}" = --sample ]; then
  compose exec -T api python manage.py seed_sample --allow-production
  compose exec -T api python manage.py rebuild_search
fi
for attempt in $(seq 60); do
  if compose exec -T web node -e "fetch('http://web:3000/en').then(r=>process.exit(r.ok?0:1))" &&
     compose exec -T worker celery -A config inspect ping --timeout 4 | grep pong >/dev/null &&
     compose exec -T api python manage.py release_health &&
     compose exec -T backup sh -ec 'test -s /backups/latest && test "$(($(date +%s) - $(cat /backups/latest)))" -lt 900'; then
    break
  fi
  [ "$attempt" -lt 60 ] || { echo 'Release readiness failed' >&2; exit 1; }
  sleep 3
done
echo "Running at https://$(sed -n 's/^SITE_DOMAIN=//p' .env)"
