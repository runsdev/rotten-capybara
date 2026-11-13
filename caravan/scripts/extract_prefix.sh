#!/usr/bin/env bash
# Extract whatever contiguous prefix of the Caravan tarball has downloaded so far.
# Safe to re-run while fetch_caravan.sh is still going: existing files are skipped and the
# member cut off at the end of the prefix is deleted so no truncated CSV is left behind.
set -uo pipefail
cd "$(dirname "$0")/../data"
mkdir -p raw
parts=()
for i in $(seq -f %05g 0 99999); do [[ -f parts/$i ]] || break; parts+=("parts/$i"); done
echo "contiguous chunks: ${#parts[@]}"
((${#parts[@]})) || exit 0
cat "${parts[@]}" | tar -xzv --skip-old-files -C raw > extract.list 2> extract.err
if [[ $? -ne 0 ]]; then
  last=$(tail -1 extract.list)
  [[ -n $last && -f raw/$last ]] && rm -f "raw/$last" && echo "removed truncated $last"
fi
echo "timeseries files: $(find raw -path '*timeseries/csv/*' -name '*.csv' | wc -l)"
