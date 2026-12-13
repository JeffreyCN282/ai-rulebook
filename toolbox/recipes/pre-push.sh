#!/bin/sh
# pre-push: before a push, scan what the branch adds for secrets, private words and invisible
# characters. Read-only, unless --then-push: then it pushes, and only when the scan was clean.
#
#   recipes/pre-push.sh                                 what HEAD adds over origin/main
#   recipes/pre-push.sh --base upstream/develop --fetch fetch the base first, then scan
#   recipes/pre-push.sh origin/main...HEAD              an explicit git range
#   WORDS=~/private-words.txt recipes/pre-push.sh       your private words list too
#   recipes/pre-push.sh --then-push origin my-branch    scan, then `git push origin my-branch` if clean
#   recipes/pre-push.sh --first-push                    a repository's FIRST push (or going public):
#                                                       every line any commit on any branch or tag added
#
# The range: by default merge-base(BASE, HEAD)..HEAD, the lines the branch adds over the newest base
# commit it contains. It prints the range it scanned. If HEAD merged in commits BASE does not have
# (BASE is stale, or another branch was merged in), it says so: --fetch updates BASE first.
# Exit codes: 0 nothing found (and pushed, with --then-push); 1 something found, nothing pushed;
# 2 bad command line or a tool error (a scanner or git failed, the WORDS file is missing, the push
# failed). Never chain it with ";": use --then-push, or `pre-push.sh && git push ...`.
# As a git hook: put "exec /path/to/toolbox/recipes/pre-push.sh" in .git/hooks/pre-push (git's own
# arguments, the remote's name and URL, are ignored).
# Pieces: scan-for-secrets, scan-control-chars. Walkthrough: recipes/pre-push.md
set -u
HERE=$(cd "$(dirname "$0")/.." && pwd)
PYTHON=${PYTHON:-$(command -v python3 || command -v python)}
run_piece() { name=$1; shift; "$PYTHON" "$HERE/components/$name.py" "$@"; }
fail() { echo "pre-push: $*" >&2; exit 2; }

BASE=origin/main RANGE="" FETCH="" FIRST="" PUSH_REMOTE="" PUSH_REFS=""
while [ $# -gt 0 ]; do
    case "$1" in
        --base) [ $# -ge 2 ] || fail "--base needs a ref"; BASE=$2; shift 2 ;;
        --fetch) FETCH=1; shift ;;
        --first-push) FIRST=1; shift ;;
        --then-push)
            [ $# -ge 3 ] || fail "--then-push needs a remote and at least one ref"
            PUSH_REMOTE=$2; shift 2; PUSH_REFS="$*"; break ;;
        -h|--help) sed -n '2,21p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
        --*) fail "unknown option $1 (see --help)" ;;
        *..*) RANGE=$1; shift ;;
        *) shift ;;   # a git hook's remote name and URL
    esac
done

if [ -n "${WORDS:-}" ] && [ ! -r "$WORDS" ]; then
    fail "the WORDS file '$WORDS' does not exist or cannot be read; nothing was scanned"
fi
if [ -n "$FIRST" ] && { [ -n "$RANGE" ] || [ -n "$FETCH" ]; }; then
    fail "--first-push scans the whole history; it takes no range and no --fetch"
fi
if [ -n "$FETCH" ]; then
    case "$BASE" in */*) ;; *) fail "--fetch needs a base like origin/main, not '$BASE'" ;; esac
    git fetch --quiet "${BASE%%/*}" "${BASE#*/}" || fail "could not fetch $BASE"
fi
if [ -n "$FIRST" ]; then
    # Before the first push, everything the remote will receive is new: every commit, including
    # lines a later commit deleted (they stay in every clone).
    COUNT=$(git rev-list --count --all) || fail "git rev-list failed"
    echo "pre-push: first push: scanning every line any commit added ($COUNT commit(s), all branches and tags)" >&2
elif [ -z "$RANGE" ]; then
    FORK=$(git merge-base "$BASE" HEAD) || fail "no merge base between $BASE and HEAD (is $BASE fetched?)"
    RANGE="$FORK..HEAD"
    COUNT=$(git rev-list --count "$RANGE") || fail "git rev-list failed"
    echo "pre-push: scanning $RANGE: what HEAD adds over $BASE ($COUNT commit(s))" >&2
    # A merge in the range whose other parent BASE does not have: either BASE is stale (the
    # branch merged a newer base in), or another branch was merged in. Both are scanned; say so.
    for MERGE in $(git rev-list --merges "$RANGE"); do
        for PARENT in $(git rev-list --parents -n 1 "$MERGE" | cut -d' ' -f3-); do
            if ! git merge-base --is-ancestor "$PARENT" "$BASE"; then
                echo "pre-push: note: merge $(echo "$MERGE" | cut -c1-12) brings in $(echo "$PARENT" | cut -c1-12), which $BASE does not have; if that is the base branch, $BASE is stale: run with --fetch" >&2
            fi
        done
    done
else
    echo "pre-push: scanning $RANGE" >&2
fi

status=0
for SCANNER in scan-for-secrets scan-control-chars; do
    if [ -n "$FIRST" ]; then set -- --history; else set -- --diff "$RANGE"; fi
    if [ "$SCANNER" = scan-for-secrets ]; then
        run_piece "$SCANNER" "$@" --format text ${WORDS:+--words "$WORDS"}
    else
        run_piece "$SCANNER" "$@" --format text
    fi
    code=$?
    case $code in
        0) ;;
        1) [ $status -eq 2 ] || status=1 ;;
        *) echo "pre-push: $SCANNER failed (exit code $code)" >&2; status=2 ;;
    esac
done
WHAT=${RANGE:-the history}
if [ $status -eq 1 ]; then echo "pre-push: something was found in $WHAT; nothing was pushed." >&2; fi
if [ $status -eq 2 ]; then echo "pre-push: a scanner failed; the scan is incomplete, nothing was pushed." >&2; fi
if [ $status -ne 0 ] || [ -z "$PUSH_REMOTE" ]; then exit $status; fi

echo "pre-push: clean; git push $PUSH_REMOTE $PUSH_REFS" >&2
# shellcheck disable=SC2086  # the refs are separate arguments on purpose
git push "$PUSH_REMOTE" $PUSH_REFS || fail "the push failed"
exit 0
