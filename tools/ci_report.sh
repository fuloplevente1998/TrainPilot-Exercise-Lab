#!/usr/bin/env bash
# Egy sorban várja meg és összegzi a strict-compare futást (opcionálisan egy alapfutáshoz képest).
# Használat: tools/ci_report.sh <run_id> [baseline_run_id]
set -euo pipefail
R=$1; B=${2:-}; REPO=fuloplevente1998/TrainPilot-Exercise-Lab
until [ "$(gh api repos/$REPO/actions/runs/$R --jq .status)" = completed ]; do sleep 30; done
echo "run $R: $(gh api repos/$REPO/actions/runs/$R --jq '"\(.conclusion) \(.head_sha[0:7])"')"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
get(){ id=$(gh api "repos/$REPO/actions/runs/$1/artifacts" --jq '.artifacts[]|select(.name=="strict-summary")|.id'|head -1); [ -n "$id" ] || return 1; gh api repos/$REPO/actions/artifacts/$id/zip > "$T/$1.zip"; unzip -qo "$T/$1.zip" -d "$T/$1"; }
get "$R" || { echo "nincs strict-summary (nem strict-compare futás?)"; exit 0; }
[ -n "$B" ] && get "$B"
python3 -I - "$T/$R/summary.json" "${B:+$T/$B/summary.json}" <<'P'
import json,sys,collections
n={e:d.get('gemini',{}) for e,d in json.load(open(sys.argv[1])).items()}
c=collections.Counter(x.get('verdict') for x in n.values())
print('PASS/FAIL:',dict(c))
f={e:[k for k,ok in x.get('checks',{}).items() if not ok] for e,x in n.items() if x.get('verdict')!='PASS'}
for e,k in sorted(f.items()): print('  FAIL',e,','.join(k) or x.get('verdict'))
if len(sys.argv)>2 and sys.argv[2]:
    o={e:d.get('gemini',{}) for e,d in json.load(open(sys.argv[2])).items()}
    reg=[e for e in n if o.get(e,{}).get('verdict')=='PASS' and n[e].get('verdict')!='PASS']
    print('REGRESSZIÓ:',reg or 'nincs')
P
