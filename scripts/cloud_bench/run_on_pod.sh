#!/usr/bin/env bash
# Run the ReadEase Cloud benchmark on any rented Linux machine with an NVIDIA
# GPU (RunPod pod, Vast.ai instance, ...) or on a plain CPU server.
#
#   PRICE=0.69 LABEL="RunPod L4" bash run_on_pod.sh
#
# PRICE is what the machine costs per hour in USD, as the provider shows it.
set -euo pipefail
cd "$(dirname "$0")"

PRICE="${PRICE:-0}"
LABEL="${LABEL:-$(hostname)}"
mkdir -p results

if command -v nvidia-smi >/dev/null 2>&1; then
  DEVICE=cuda
  EXTRA="vieneu[cuda]==3.6.3"
else
  DEVICE=cpu
  EXTRA="vieneu==3.6.3"
fi

python3 -m venv .venv
. .venv/bin/activate
pip install -q --upgrade pip
pip install -q "$EXTRA" "kokoro>=0.9.4" soundfile
command -v espeak-ng >/dev/null 2>&1 || (apt-get update -qq && apt-get install -y -qq espeak-ng) || true

tag="$(echo "$LABEL" | tr ' /' '__')"
python bench_tts.py --engine vieneu --device "$DEVICE" --price-per-hour "$PRICE" \
  --label "$tag" --out "results/$tag-vieneu.json"
python bench_tts.py --engine kokoro --device "$DEVICE" --price-per-hour "$PRICE" \
  --label "$tag" --out "results/$tag-kokoro.json"
python summarize.py results/*.json | tee results/summary.md
