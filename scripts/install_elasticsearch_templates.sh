#!/usr/bin/env bash
set -euo pipefail

project_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
es_url="${ELASTICSEARCH_URL:-http://127.0.0.1:19200}"

install_template() {
  local name="$1"
  local file="$2"
  curl --fail-with-body --silent --show-error \
    -X PUT "${es_url}/_index_template/${name}" \
    -H 'Content-Type: application/json' \
    --data-binary "@${project_root}/config/elasticsearch/${file}"
  printf '\n'
}

# These templates affect only indices created after installation.
install_template security-default-template security-default-template.json
install_template security-events-template security-template.json
install_template security-auth-json-template security-auth-json-template.json
