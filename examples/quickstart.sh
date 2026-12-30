#!/usr/bin/env bash
# Short Link REST API with plain cURL (curl 7.76 or newer).
#
#   export SHORTLINK_URL='https://go.example.com'     # address of your Short Link site
#   export SHORTLINK_API_KEY='sl_...'                 # Developer API > Create key
#   bash quickstart.sh
#
# Creates one link, reads it back, shows its clicks and saves its QR code.
# API reference: https://shortlink.abisektamang.com/docs/api

set -euo pipefail

: "${SHORTLINK_URL:?Set SHORTLINK_URL to the address of your Short Link site}"
: "${SHORTLINK_API_KEY:?Set SHORTLINK_API_KEY to a key from Developer API}"

case "$SHORTLINK_URL" in
  https://*|http://localhost|http://localhost[:/]*|http://127.0.0.1|http://127.0.0.1[:/]*) ;;
  *) echo "Use an https address, so the key is never sent unencrypted." >&2; exit 1 ;;
esac

API="${SHORTLINK_URL%/}/api/v1"

# The key is passed in a header that curl reads from a pipe (--header @file), not as a
# command argument. Command arguments are visible to other users in the process list.
# No --location: a redirect is never followed, so the key cannot travel elsewhere.
api() {
  local method="$1" path="$2"
  shift 2
  curl --silent --show-error --fail-with-body --max-time 20 \
    --request "$method" \
    --header @<(printf 'X-API-Key: %s\n' "$SHORTLINK_API_KEY") \
    --header 'Accept: application/json' \
    "$@" "$API$path"
}

echo "== Your account =="
api GET /me
echo

echo "== Create a link (only url is required) =="
CREATED="$(api POST /links \
  --header 'Content-Type: application/json' \
  --data '{"url":"https://example.com/spring-sale","title":"Spring sale"}')"
echo "$CREATED"

# Pull the id out of the answer without needing jq.
LINK_ID="$(printf '%s' "$CREATED" | sed -n 's/.*"id":[[:space:]]*\([0-9][0-9]*\).*/\1/p' | head -n 1)"
if [ -z "$LINK_ID" ]; then
  echo "Could not read the id of the new link." >&2
  exit 1
fi

echo "== Read it back =="
api GET "/links/$LINK_ID"
echo

echo "== Clicks in the last 30 days =="
api GET "/links/$LINK_ID/stats"
echo

echo "== Save its QR code as PNG =="
api GET "/links/$LINK_ID/qr?format=png&size=800" --output "shortlink-$LINK_ID.png"
echo "Saved shortlink-$LINK_ID.png"

echo "== Newest links =="
api GET "/links?per_page=5&sort=newest"
echo
