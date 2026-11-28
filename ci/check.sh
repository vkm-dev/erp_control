#!/usr/bin/env bash
# Install erp_control on a fresh CI admin site and run its tests (T-070 step 2).
set -euo pipefail
site="${1:?Provide a fresh ci-admin.localhost test site}"
case "$site" in
  ci-admin.localhost) ;;
  *) echo "Refusing a non-CI site." >&2; exit 2 ;;
esac
bench_dir="${CI_BENCH_DIR:?Set the CI bench path}"
cd "$bench_dir"
test -f "sites/$site/site_config.json"
bench --site "$site" install-app erp_control
bench --site "$site" set-config allow_tests true
bench --site "$site" run-tests --app erp_control
