#!/usr/bin/env bash
# Daily dealer-gamma history (date, price, dix, gex), SqueezeMetrics, via the public mirror caribbel/DIX.
# No license was found for the mirror, so the file stays local (gitignored) and is not committed.
set -euo pipefail
cd "$(dirname "$0")" && mkdir -p cache
curl -fsSL -o cache/DIX.csv https://raw.githubusercontent.com/caribbel/DIX/main/DIX.csv
tail -1 cache/DIX.csv
