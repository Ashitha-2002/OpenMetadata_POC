# helper: source this, then call  om GET /path   or   om POST /path '{json}'
OM=http://localhost:8585/api/v1
om_token() { curl -s -X POST $OM/users/login -H 'Content-Type: application/json' -d "{\"email\":\"admin@open-metadata.org\",\"password\":\"$(printf 'admin' | base64)\"}" | python -c "import sys,json;print(json.load(sys.stdin)['accessToken'])"; }
om() { local m=$1 p=$2 b=$3; [ -z "$OM_T" ] && OM_T=$(om_token); if [ -n "$b" ]; then curl -s -X $m "$OM$p" -H "Authorization: Bearer $OM_T" -H 'Content-Type: application/json' -d "$b"; else curl -s -X $m "$OM$p" -H "Authorization: Bearer $OM_T"; fi; }
