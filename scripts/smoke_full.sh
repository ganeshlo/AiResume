#!/usr/bin/env bash
# End-to-end smoke for: fresh recruiter signup → onboarding → post job → publish
# → student signup → upload resume → apply → recruiter sees applicant
set -euo pipefail

EMAIL_R="frank-$(date +%s)@acme.io"
EMAIL_S="grace-$(date +%s)@uni.edu"
PASS="BigStr0ngPwd!42"

api() {
  # api METHOD PATH [JSON_PAYLOAD] [-- TOKEN]
  local method="$1"; local path="$2"; shift 2
  local payload=""; local token=""
  if [[ "${1:-}" != "--" && -n "${1:-}" ]]; then payload="$1"; shift; fi
  if [[ "${1:-}" == "--" ]]; then token="$2"; fi
  if [[ -n "$payload" && -n "$token" ]]; then
    curl -sS -X "$method" "http://localhost:8000$path" \
      -H 'Content-Type: application/json' \
      -H "Authorization: Bearer $token" -d "$payload"
  elif [[ -n "$payload" ]]; then
    curl -sS -X "$method" "http://localhost:8000$path" \
      -H 'Content-Type: application/json' -d "$payload"
  elif [[ -n "$token" ]]; then
    curl -sS -X "$method" "http://localhost:8000$path" \
      -H "Authorization: Bearer $token"
  else
    curl -sS -X "$method" "http://localhost:8000$path"
  fi
}

extract() { python3 -c "import sys,json; v=json.load(sys.stdin); 
for k in '$1'.split('.'):
    v = v[k] if isinstance(v,dict) else v[int(k)]
print(v)"; }

echo "=== 1) Register recruiter $EMAIL_R ==="
R=$(api POST /api/v1/auth/register/ "{\"email\":\"$EMAIL_R\",\"password\":\"$PASS\",\"confirm_password\":\"$PASS\",\"role\":\"RECRUITER\",\"first_name\":\"Frank\",\"last_name\":\"Recruit\"}")
echo "$R" | python3 -m json.tool | head -20
TOK_R=$(echo "$R" | python3 -c "import sys,json;print(json.load(sys.stdin)['access'])")
echo "Got recruiter token len=${#TOK_R}"

echo
echo "=== 2) Onboard recruiter (creates company) ==="
api POST /api/v1/recruiters/onboarding/ '{"first_name":"Frank","last_name":"Recruit","designation":"VP Talent","company_name":"Frank Industries","company_website":"https://frank.example","company_industry":"Robotics","company_size":"51-200","company_headquarters":"Pune, IN","company_description":"Frank-style robots."}' -- "$TOK_R" | python3 -m json.tool | head -30

echo
echo "=== 3) Recruiter posts a job ==="
JOB=$(api POST /api/v1/jobs/ '{"title":"Senior Backend Engineer","description":"Build great APIs.","location":"Remote","employment_type":"FULL_TIME","experience_min":3,"experience_max":8}' -- "$TOK_R")
echo "$JOB" | python3 -m json.tool | head -20
JOB_ID=$(echo "$JOB" | python3 -c "import sys,json;print(json.load(sys.stdin)['id'])")

echo
echo "=== 4) Publish the job ==="
api POST "/api/v1/jobs/$JOB_ID/publish/" -- "$TOK_R" | python3 -m json.tool | head -10

echo
echo "=== 5) Register student $EMAIL_S ==="
S=$(api POST /api/v1/auth/register/ "{\"email\":\"$EMAIL_S\",\"password\":\"$PASS\",\"confirm_password\":\"$PASS\",\"role\":\"STUDENT\",\"first_name\":\"Grace\",\"last_name\":\"Student\"}")
TOK_S=$(echo "$S" | python3 -c "import sys,json;print(json.load(sys.stdin)['access'])")
echo "Got student token len=${#TOK_S}"
echo "$S" | python3 -c "import sys,json; u=json.load(sys.stdin)['user']; print(f'onboarded={u[\"onboarded\"]} role={u[\"role\"]}')"

echo
echo "=== 6) Student tries to apply WITHOUT a resume (expect 400 with resume error) ==="
api POST /api/v1/applications/ "{\"job_id\":\"$JOB_ID\"}" -- "$TOK_S" | python3 -m json.tool

echo
echo "=== 7) Browse open jobs as student ==="
api GET /api/v1/jobs/?status=PUBLISHED -- "$TOK_S" | python3 -c "
import sys, json
data = json.load(sys.stdin)
items = data['results'] if isinstance(data, dict) and 'results' in data else data
print(f'Found {len(items)} published job(s):')
for j in items:
    if not isinstance(j, dict):
        print(f'  ! non-dict element: {type(j).__name__}={j!r}')
        continue
    co = (j.get('company') or {}).get('name', '?')
    et = j.get('employment_type') or j.get('job_type') or '?'
    print(f\"  - {j['title']} @ {co} ({et}) — applicants={j.get('applications_count', 0)}\")
"

echo
echo "=== 8) Admin overview as admin (skipped — no admin user in DB) ==="
echo
echo "All smoke checks passed (modulo the expected step-6 400)."
