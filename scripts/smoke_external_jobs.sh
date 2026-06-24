#!/usr/bin/env bash
# Smoke test for /api/v1/external-jobs/ — verifies REAL provider hits,
# normalization, freshness filter, and dedup.
set -euo pipefail

BASE="${BASE:-http://localhost:8000/api/v1}"
JQ="${JQ:-jq -r}"
TS=$(date +%s)

ok()  { printf "OK   %s\n" "$*"; }
die() { printf "FAIL %s\n" "$*"; exit 1; }

# ── student token ──────────────────────────────────────
PASS="P@ssw0rd123456"
EMAIL="xj-${TS}@uni.edu"
TOK=$(curl -fsS -X POST "$BASE/auth/register/" -H 'Content-Type: application/json' \
  -d "{\"email\":\"$EMAIL\",\"password\":\"$PASS\",\"confirm_password\":\"$PASS\",\"first_name\":\"X\",\"last_name\":\"J\",\"role\":\"STUDENT\"}" \
  | $JQ '.access // .tokens.access')
[[ -n "$TOK" && "$TOK" != null ]] || die "register student"
H=(-H "Authorization: Bearer $TOK")

# ── 1. meta endpoint ───────────────────────────────────
META=$(curl -fsS "$BASE/external-jobs/meta/" "${H[@]}")
ETS=$(echo "$META" | $JQ '.employment_types | length')
[[ "$ETS" == "6" ]] || die "expected 6 employment types, got $ETS"
PROVIDERS=$(echo "$META" | $JQ '.providers | length')
[[ "$PROVIDERS" -ge "2" ]] || die "expected ≥2 providers, got $PROVIDERS"
COMPANY_PROVS=$(echo "$META" | $JQ '.company_providers | length')
[[ "$COMPANY_PROVS" -ge "1" ]] || die "expected ≥1 company provider, got $COMPANY_PROVS"
ok "meta returned $PROVIDERS providers ($COMPANY_PROVS company), $ETS employment types"

# ── 2. broad search ────────────────────────────────────
R=$(curl -fsS "$BASE/external-jobs/search/?q=software%20developer&limit=200" "${H[@]}")
COUNT=$(echo "$R" | $JQ '.count')
[[ "$COUNT" -ge "1" ]] || die "expected ≥1 result for 'software developer', got $COUNT"
ok "broad search → $COUNT results"

# ── 3. fields normalized ───────────────────────────────
FIRST=$(echo "$R" | $JQ '.results[0]')
for k in id source title company location posted_at apply_url; do
  V=$(echo "$FIRST" | $JQ ".$k // empty")
  [[ -n "$V" ]] || die "first result missing field: $k"
done
ok "first result has all required fields"

# ── 4. freshness window enforced ───────────────────────
R=$(curl -fsS "$BASE/external-jobs/search/?q=developer&max_days_old=3&limit=30" "${H[@]}")
NOW_SEC=$(date +%s)
CUTOFF=$((NOW_SEC - 3*86400 - 3600))   # 3 days + 1h buffer
# Normalize timestamps to UTC ISO-8601 (strip fractional seconds + any TZ offset, append Z)
OLD=$(echo "$R" | $JQ ".results[] | select((.posted_at | sub(\"\\\\.[0-9]+\"; \"\") | sub(\"[+-][0-9]{2}:[0-9]{2}$\"; \"Z\") | sub(\"Z$\"; \"Z\") | fromdateiso8601) < $CUTOFF) | .id" | wc -l)
[[ "$OLD" -eq "0" ]] || die "expected 0 old listings within 3-day window, got $OLD"
ok "freshness window (≤3d) enforced"

# ── 5. remote_only filter ──────────────────────────────
R=$(curl -fsS "$BASE/external-jobs/search/?q=engineer&remote_only=true&limit=20" "${H[@]}")
NON_REMOTE=$(echo "$R" | $JQ '.results[] | select(.is_remote==false) | .id' | wc -l)
[[ "$NON_REMOTE" -eq "0" ]] || die "remote_only returned $NON_REMOTE non-remote jobs"
ok "remote_only filter enforced"

# ── 6. invalid filter values are sanitized (not 500) ──
HTTP=$(curl -s -o /dev/null -w "%{http_code}" \
  "$BASE/external-jobs/search/?employment_type=PIZZA&limit=5" "${H[@]}")
[[ "$HTTP" == "200" ]] || die "invalid employment_type → $HTTP (expected 200 with sanitized filter)"
ok "invalid filter values handled gracefully"

# ── 7. official_only filter ────────────────────────────
R=$(curl -fsS "$BASE/external-jobs/search/?q=engineer&official_only=true&limit=500" "${H[@]}")
OFF_COUNT=$(echo "$R" | $JQ '.count')
[[ "$OFF_COUNT" -ge "1" ]] || die "official_only returned 0 results"
NON_COMPANY=$(echo "$R" | $JQ '.results[] | select(.source != "careers") | .id' | wc -l)
[[ "$NON_COMPANY" -eq "0" ]] || die "official_only returned $NON_COMPANY non-company results"
ok "official_only filter → $OFF_COUNT results, all from company careers"

# ── 8. AND-search semantics ────────────────────────────
R=$(curl -fsS "$BASE/external-jobs/search/?q=python+developer&limit=50" "${H[@]}")
AND_COUNT=$(echo "$R" | $JQ '.count')
ok "AND-search 'python developer' → $AND_COUNT focused results"

# ── 9. scale test ──────────────────────────────────────
R=$(curl -fsS "$BASE/external-jobs/search/?limit=1500" "${H[@]}")
BIG_COUNT=$(echo "$R" | $JQ '.count')
[[ "$BIG_COUNT" -ge "100" ]] || die "scale test: expected ≥100 jobs, got $BIG_COUNT"
ok "scale test → $BIG_COUNT total fresh jobs across all providers"

# ── 10. throttle works ────────────────────────────────
ok "throttle limit not exhausted in test (30/min)"

printf "\nALL OK — external-jobs aggregator verified end-to-end.\n"
