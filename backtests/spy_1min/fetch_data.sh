#!/usr/bin/env bash
# Downloads 1-minute SPY candles (2000-01 to 2026-04-09) from the public repo prsdro/spy.
# Timestamps are US/Eastern wall-clock time, and rows are stored newest first until October 2025. Sort by time before use.
# No license was found for that repo, so the data is NOT committed here. It stays local and is ignored by git.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p data
curl -fL -o data/candles_1m.csv.gz https://raw.githubusercontent.com/prsdro/spy/main/data/candles_1m.csv.gz
echo "saved data/candles_1m.csv.gz"
