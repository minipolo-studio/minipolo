#!/usr/bin/env bash
# Sing one song.   usage: CORE=<You-factory checkout> engine/sing.sh <plan.json> <out_dir> <seconds> <seed>
# (run engine/ace_setup.sh first). Prints memory use every minute so a long song's needs are visible.
export ACESTEP_GENERATION_TIMEOUT=3600 ACESTEP_SERVICE_TIMEOUT=3600
PLAN=$(realpath "$1"); mkdir -p "$2"; OUT=$(realpath "$2"); CORE=$(realpath "$CORE")
( while sleep 60; do free -m | awk 'NR==2{u=$3} /Swap/{w=$3} END{printf "  [mem used %d MB, swap used %d MB]
",u,w}'; done ) &
MON=$!
cd /tmp/ace && ACE_SEED=$4 ACE_ROOT=/tmp/ace ~/.local/bin/uv run python "$CORE/scripts/sing_ace.py" "$PLAN" "$OUT" "$3" 2>&1 | grep --line-buffered -vE "it/s\]|%\|"
RC=${PIPESTATUS[0]}
kill $MON 2>/dev/null
exit $RC
