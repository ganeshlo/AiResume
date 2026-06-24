#!/usr/bin/env bash
# Verifies the recruiter status-change FSM end-to-end:
#   1. Recruiter + Student onboard
#   2. Recruiter publishes a job
#   3. Student uploads a resume and applies
#   4. Recruiter pipeline list shows the candidate in APPLIED
#   5. Recruiter advances APPLIED -> SCREENING -> SHORTLISTED
#   6. /history shows both transitions
#   7. Student `applications/` list reflects the new status
#   8. Student withdraws -> recruiter sees WITHDRAWN
set -euo pipefail

BASE="${BASE:-http://localhost:8000/api/v1}"
JQ="${JQ:-jq -r}"
TS=$(date +%s)

ok()  { printf "OK   %s\n" "$*"; }
die() { printf "FAIL %s\n" "$*"; exit 1; }

# tiny fake PDF
PDF=$(mktemp -t pipe.XXXXXX).pdf
printf '%%PDF-1.1\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF' > "$PDF"

# ── recruiter ───────────────────────────────────────────────────────
REMAIL="recr-${TS}@co.io"
RPASS="P@ssw0rd123456"
RTOK=$(curl -fsS -X POST "$BASE/auth/register/" -H 'Content-Type: application/json' \
  -d "{\"email\":\"$REMAIL\",\"password\":\"$RPASS\",\"confirm_password\":\"$RPASS\",\"first_name\":\"R\",\"last_name\":\"U\",\"role\":\"RECRUITER\"}" \
  | $JQ '.access // .tokens.access')
[[ -n "$RTOK" && "$RTOK" != null ]] || die "recruiter register"
RH=(-H "Authorization: Bearer $RTOK" -H 'Content-Type: application/json')

# Onboard with new company
curl -fsS -X POST "$BASE/recruiters/onboarding/" "${RH[@]}" \
  -d "{\"first_name\":\"R\",\"last_name\":\"U\",\"designation\":\"HM\",\"company_name\":\"Pipeline Co ${TS}\",\"company_website\":\"https://p.example\",\"company_industry\":\"SaaS\",\"company_size\":\"11-50\",\"company_headquarters\":\"Remote\"}" \
  >/dev/null
ok "recruiter onboarded"

# Publish a job
JOB_ID=$(curl -fsS -X POST "$BASE/jobs/" "${RH[@]}" \
  -d "{\"title\":\"FSM Tester ${TS}\",\"description\":\"Test\",\"location\":\"Remote\",\"employment_type\":\"FULL_TIME\",\"experience_min\":0,\"experience_max\":5}" \
  | $JQ '.id')
[[ -n "$JOB_ID" && "$JOB_ID" != null ]] || die "publish job"
curl -fsS -X POST "$BASE/jobs/$JOB_ID/publish/" "${RH[@]}" >/dev/null
ok "job $JOB_ID published"

# ── student ─────────────────────────────────────────────────────────
SEMAIL="stu-${TS}@uni.edu"
STOK=$(curl -fsS -X POST "$BASE/auth/register/" -H 'Content-Type: application/json' \
  -d "{\"email\":\"$SEMAIL\",\"password\":\"$RPASS\",\"confirm_password\":\"$RPASS\",\"first_name\":\"S\",\"last_name\":\"U\",\"role\":\"STUDENT\"}" \
  | $JQ '.access // .tokens.access')
SH=(-H "Authorization: Bearer $STOK")

# Upload resume (primary)
RESUME_ID=$(curl -fsS -X POST "$BASE/resumes/" \
  -H "Authorization: Bearer $STOK" \
  -F "file=@$PDF;type=application/pdf" \
  -F "is_primary=true" \
  | $JQ '.id')
[[ -n "$RESUME_ID" && "$RESUME_ID" != null ]] || die "upload resume"
ok "student resume uploaded $RESUME_ID"

# Apply
APP_ID=$(curl -fsS -X POST "$BASE/applications/" \
  -H "Authorization: Bearer $STOK" -H 'Content-Type: application/json' \
  -d "{\"job_id\":\"$JOB_ID\"}" | $JQ '.id')
[[ -n "$APP_ID" && "$APP_ID" != null ]] || die "apply"
ok "student applied $APP_ID"

# ── recruiter pipeline ─────────────────────────────────────────────
LIST=$(curl -fsS "$BASE/applications/?recruiter=true" "${RH[@]}")
COUNT=$(echo "$LIST" | $JQ ".results // . | map(select(.id==\"$APP_ID\")) | length")
[[ "$COUNT" == "1" ]] || die "recruiter list should contain new app (got $COUNT)"
STATUS=$(echo "$LIST" | $JQ ".results // . | map(select(.id==\"$APP_ID\")) | .[0].status")
[[ "$STATUS" == "APPLIED" ]] || die "expected APPLIED, got $STATUS"
ok "recruiter sees app in APPLIED"

# Move APPLIED -> SCREENING
NEW=$(curl -fsS -X PATCH "$BASE/applications/$APP_ID/status/" "${RH[@]}" \
  -d '{"to_status":"SCREENING"}' | $JQ '.status')
[[ "$NEW" == "SCREENING" ]] || die "APPLIED->SCREENING failed (got $NEW)"
ok "APPLIED -> SCREENING"

# Move SCREENING -> SHORTLISTED
NEW=$(curl -fsS -X PATCH "$BASE/applications/$APP_ID/status/" "${RH[@]}" \
  -d '{"to_status":"SHORTLISTED","note":"strong"}' | $JQ '.status')
[[ "$NEW" == "SHORTLISTED" ]] || die "SCREENING->SHORTLISTED failed (got $NEW)"
ok "SCREENING -> SHORTLISTED"

# Illegal transition (SHORTLISTED -> HIRED skip) → should 400
HTTP=$(curl -s -o /dev/null -w "%{http_code}" -X PATCH "$BASE/applications/$APP_ID/status/" "${RH[@]}" \
  -d '{"to_status":"HIRED"}')
[[ "$HTTP" == "400" ]] || die "illegal transition should 400, got $HTTP"
ok "illegal transition rejected (400)"

# History shows 2 transitions
HIST_COUNT=$(curl -fsS "$BASE/applications/$APP_ID/history/" "${RH[@]}" | $JQ 'length')
[[ "$HIST_COUNT" -ge "2" ]] || die "expected ≥2 history entries, got $HIST_COUNT"
ok "history has $HIST_COUNT entries"

# Student sees the new status in their own list
STU_STATUS=$(curl -fsS "$BASE/applications/" "${SH[@]}" \
  | $JQ ".results // . | map(select(.id==\"$APP_ID\")) | .[0].status")
[[ "$STU_STATUS" == "SHORTLISTED" ]] || die "student status mismatch ($STU_STATUS)"
ok "student sees SHORTLISTED"

# Student withdraws
NEW=$(curl -fsS -X POST "$BASE/applications/$APP_ID/withdraw/" "${SH[@]}" | $JQ '.status')
[[ "$NEW" == "WITHDRAWN" ]] || die "withdraw failed (got $NEW)"
ok "student withdrew → WITHDRAWN"

# Recruiter now sees WITHDRAWN
REC_STATUS=$(curl -fsS "$BASE/applications/?recruiter=true" "${RH[@]}" \
  | $JQ ".results // . | map(select(.id==\"$APP_ID\")) | .[0].status")
[[ "$REC_STATUS" == "WITHDRAWN" ]] || die "recruiter sees $REC_STATUS, expected WITHDRAWN"
ok "recruiter sees WITHDRAWN"

rm -f "$PDF"
printf "\nALL OK — pipeline FSM end-to-end verified.\n"
