#!/usr/bin/env bash
set -euo pipefail
TOKEN=$(curl -s -X POST http://localhost:8000/api/v1/auth/login/ \
  -H 'Content-Type: application/json' \
  -d '{"email":"erin@acme.com","password":"BigStr0ngPwd!42"}' \
  | python3 -c "import sys,json;print(json.load(sys.stdin)['access'])")

echo "=========== onboarding =========="
curl -s -X POST http://localhost:8000/api/v1/recruiters/onboarding/ \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"first_name":"Erin","last_name":"Recruit","designation":"Hiring Manager","company_name":"Acme Robotics","company_website":"https://acme.example","company_industry":"Robotics","company_size":"51-200","company_headquarters":"Bengaluru, IN","company_description":"We build robots."}' \
  | python3 -m json.tool

echo "=========== /me/ after onboarding =========="
curl -s http://localhost:8000/api/v1/auth/me/ -H "Authorization: Bearer $TOKEN" | python3 -m json.tool

echo "=========== /analytics/recruiter/ =========="
curl -s http://localhost:8000/api/v1/analytics/recruiter/ -H "Authorization: Bearer $TOKEN" | python3 -m json.tool

echo "=========== second onboarding (expect 409) =========="
curl -s -o /dev/null -w "HTTP %{http_code}\n" \
  -X POST http://localhost:8000/api/v1/recruiters/onboarding/ \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"first_name":"Erin","last_name":"Recruit","company_name":"Other"}'

echo "=========== POST /api/v1/ai/jd/generate/ (expect fake-mode JD JSON) =========="
curl -s -X POST http://localhost:8000/api/v1/ai/jd/generate/ \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"title":"Senior Backend Engineer","seniority":"Senior","location":"Remote","must_have":["Python","Django","Postgres"],"nice_to_have":["pgvector","Celery"]}' \
  | python3 -m json.tool
