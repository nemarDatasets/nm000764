#!/usr/bin/env bash
# Re-run the BIDS conversion of zenodo_4501987 from sourcedata/zenodo_4501987/ (converter commit ee5138b20f).
# usage: bash code/conversion/run.sh <deposit root (this dataset)> <new output dir> [work dir]
# Needs python 3.12 with code/conversion/requirements.txt. The converter reads the census record of the release
# (code/conversion/inputs/); reproduce.py points it at sourcedata/zenodo_4501987/ instead of the campaign path
# (<NEMAR_WORKSPACE>). Archives are staged (extracted) into the work dir. Output is a new BIDS tree; compare with this one.
set -euo pipefail
ROOT=$(cd "$1" && pwd); OUT=$2; WORK=${3:-$(mktemp -d)}
HERE=$ROOT/code/conversion
cd "$HERE/scripts"
python "$HERE/reproduce.py" --id zenodo_4501987 --source "$ROOT/sourcedata/zenodo_4501987" --inputs "$HERE/inputs" \
  --out "$OUT" --work "$WORK" --config "fnirs_bids/configs/zenodo_4501987.json" --commit ee5138b20f
