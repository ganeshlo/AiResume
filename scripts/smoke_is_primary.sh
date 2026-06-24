#!/usr/bin/env bash
# Verifies the is_primary / is_default dual-key bug fix on /resumes/.
set -euo pipefail
API=http://localhost:8000/api/v1
TS=$(date +%s)
EMAIL="primary-${TS}@example.com"
PASS="PassW0rd!1234"   # >= 12 chars
PDF=/tmp/sh-is-primary.pdf

# Minimal valid PDF
printf '%%PDF-1.4\n%%EOF\n' > "$PDF"

say()       { printf "\n\033[1;36m== %s ==\033[0m\n" "$*"; }
get()       { python3 -c "import sys,json;print(json.load(sys.stdin)$1)"; }
assert_eq() { # $1=expected $2=actual $3=label
  if [ "$1" != "$2" ]; then echo "❌ $3: expected '$1' got '$2'"; exit 1; fi
  echo "✅ $3 -> $2"
}

say "1. Register student"
REG=$(curl -sS -X POST "$API/auth/register/" \
  -H "Content-Type: application/json" \
  -d "{\"email\":\"$EMAIL\",\"password\":\"$PASS\",\"confirm_password\":\"$PASS\",\"first_name\":\"Iz\",\"last_name\":\"Primary\",\"role\":\"STUDENT\"}")
ACCESS=$(echo "$REG" | get "['access']")
H_AUTH="Authorization: Bearer $ACCESS"
echo "  token: ${ACCESS:0:24}..."

say "2. Upload #1 with is_primary=true  (should persist true)"
R1=$(curl -sS -X POST "$API/resumes/" -H "$H_AUTH" -F "file=@$PDF" -F "is_primary=true")
echo "$R1" | python3 -m json.tool
P1=$(echo "$R1" | get "['is_primary']")
D1=$(echo "$R1" | get "['is_default']")
assert_eq "True" "$P1" "is_primary on response #1"
assert_eq "True" "$D1" "is_default on response #1"

say "3. Upload #2 with is_default=true (SPA alias, should persist true and demote #1)"
R2=$(curl -sS -X POST "$API/resumes/" -H "$H_AUTH" -F "file=@$PDF" -F "is_default=true")
echo "$R2" | python3 -m json.tool
P2=$(echo "$R2" | get "['is_primary']")
assert_eq "True" "$P2" "is_primary on response #2 (from is_default alias)"

say "4. Upload #3 with no flag (should be false)"
R3=$(curl -sS -X POST "$API/resumes/" -H "$H_AUTH" -F "file=@$PDF")
P3=$(echo "$R3" | get "['is_primary']")
assert_eq "False" "$P3" "is_primary on response #3 (default false)"

say "5. List — confirm exactly one is_primary=true and it is #2"
LIST=$(curl -sS "$API/resumes/" -H "$H_AUTH")
COUNT=$(echo "$LIST" | python3 -c "import sys,json;d=json.load(sys.stdin);xs=d.get('results',d);print(sum(1 for x in xs if x['is_primary']))")
assert_eq "1" "$COUNT" "exactly one primary in list"

ID2=$(echo "$R2" | get "['id']")
PRIM_ID=$(echo "$LIST" | python3 -c "import sys,json;d=json.load(sys.stdin);xs=d.get('results',d);print(next(x['id'] for x in xs if x['is_primary']))")
assert_eq "$ID2" "$PRIM_ID" "the primary IS resume #2"

printf "\n\033[1;32m🎉 is_primary persistence verified.\033[0m\n"
