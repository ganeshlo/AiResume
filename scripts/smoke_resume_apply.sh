#!/usr/bin/env bash
# Continues from smoke_full.sh — exercises resume upload + apply + recruiter view.
set -euo pipefail
EMAIL_R="frank-$(date +%s)@acme.io"
EMAIL_S="grace-$(date +%s)@uni.edu"
PASS="BigStr0ngPwd!42"

api()    { curl -sS -X "$1" "http://localhost:8000$2" -H 'Content-Type: application/json' "${@:3}"; }
auth()   { echo "-H"; echo "Authorization: Bearer $1"; }
token()  { python3 -c "import sys,json;print(json.load(sys.stdin)['access'])"; }

echo "=== Setup: register recruiter + student ==="
TOK_R=$(curl -sS -X POST http://localhost:8000/api/v1/auth/register/ \
  -H 'Content-Type: application/json' \
  -d "{\"email\":\"$EMAIL_R\",\"password\":\"$PASS\",\"confirm_password\":\"$PASS\",\"role\":\"RECRUITER\",\"first_name\":\"Frank\",\"last_name\":\"R\"}" \
  | token)

curl -sS -X POST http://localhost:8000/api/v1/recruiters/onboarding/ \
  -H "Authorization: Bearer $TOK_R" -H 'Content-Type: application/json' \
  -d '{"first_name":"Frank","last_name":"R","company_name":"Globex"}' >/dev/null

JOB=$(curl -sS -X POST http://localhost:8000/api/v1/jobs/ \
  -H "Authorization: Bearer $TOK_R" -H 'Content-Type: application/json' \
  -d '{"title":"Frontend Engineer","description":"Build great UIs","location":"Remote"}')
JOB_ID=$(echo "$JOB" | python3 -c "import sys,json;print(json.load(sys.stdin)['id'])")
curl -sS -X POST "http://localhost:8000/api/v1/jobs/$JOB_ID/publish/" \
  -H "Authorization: Bearer $TOK_R" >/dev/null
echo "Recruiter posted+published job $JOB_ID"

TOK_S=$(curl -sS -X POST http://localhost:8000/api/v1/auth/register/ \
  -H 'Content-Type: application/json' \
  -d "{\"email\":\"$EMAIL_S\",\"password\":\"$PASS\",\"confirm_password\":\"$PASS\",\"role\":\"STUDENT\",\"first_name\":\"Grace\",\"last_name\":\"S\"}" \
  | token)
echo "Student registered: $EMAIL_S"

echo
echo "=== Student uploads a minimal PDF ==="
# Minimal valid PDF (signature %PDF-...EOF)
PDF=/tmp/sh-resume.pdf
cat > "$PDF" <<'EOF'
%PDF-1.4
1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj
2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj
3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 792]/Contents 4 0 R>>endobj
4 0 obj<</Length 44>>stream
BT /F1 12 Tf 100 700 Td (Grace Resume) Tj ET
endstream endobj
xref
0 5
0000000000 65535 f
0000000010 00000 n
0000000053 00000 n
0000000100 00000 n
0000000170 00000 n
trailer<</Size 5/Root 1 0 R>>
startxref
260
%%EOF
EOF

UPLOAD=$(curl -sS -X POST http://localhost:8000/api/v1/resumes/ \
  -H "Authorization: Bearer $TOK_S" \
  -F "file=@$PDF" \
  -F "is_primary=true")
echo "$UPLOAD" | python3 -m json.tool

echo
echo "=== Student applies (no resume_id supplied — service should auto-pick primary) ==="
APP=$(curl -sS -X POST http://localhost:8000/api/v1/applications/ \
  -H "Authorization: Bearer $TOK_S" -H 'Content-Type: application/json' \
  -d "{\"job_id\":\"$JOB_ID\",\"cover_letter\":\"I would love to join.\"}")
echo "$APP" | python3 -m json.tool

echo
echo "=== Recruiter views applications pipeline ==="
curl -sS http://localhost:8000/api/v1/applications/ \
  -H "Authorization: Bearer $TOK_R" | python3 -c "
import sys, json
data = json.load(sys.stdin)
items = data['results'] if isinstance(data, dict) and 'results' in data else data
print(f'Pipeline has {len(items)} application(s):')
for a in items:
    print(f\"  - {a.get('student',{}).get('full_name','?')} -> {a.get('job',{}).get('title','?')} [{a['status']}] score={a.get('match_score')}\")
"
