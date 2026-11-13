#!/usr/bin/env bash
# Resumable parallel download of Caravan v1.6 CSV (Zenodo 15530022, CC BY 4.0, 28.95 GB).
# Zenodo throttles ~0.4 MB/s per connection, so fetch 64 MB byte ranges over P connections.
# Re-run to resume; finished chunks are skipped. Then: verify md5, `cat parts/* | tar -xz`.
# Other files: URL=... SIZE=<bytes> P=4 ./fetch_caravan.sh <dir>   (e.g. GRDC-Caravan, see PLAN.md)
set -euo pipefail
export URL=${URL:-https://zenodo.org/api/records/15530022/files/Caravan-csv.tar.gz/content}
export SIZE=${SIZE:-28951089034} CHUNK=$((64 * 1024 * 1024)) DIR=${1:-data/parts}
mkdir -p "$DIR"

fetch() {
  local s=$(($1 * CHUNK)) f=$DIR/$(printf %05d "$1")
  local e=$((s + CHUNK - 1)); ((e >= SIZE)) && e=$((SIZE - 1))
  [[ -f $f && $(stat -c%s "$f") -eq $((e - s + 1)) ]] && return 0
  curl -sfL --retry 20 --retry-all-errors --retry-delay 5 -r "$s-$e" -o "$f.tmp" "$URL" && mv "$f.tmp" "$f"
}
export -f fetch
seq 0 $(((SIZE + CHUNK - 1) / CHUNK - 1)) | xargs -P "${P:-8}" -I{} bash -c 'fetch {}'
echo "all $(ls "$DIR" | grep -vc tmp) chunks present"
