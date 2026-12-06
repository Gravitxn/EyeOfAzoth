#!/usr/bin/env bash
# Renders every animation into dist/animations (keyboard-ready .bin files + preview GIFs).
# Needs Python 3 with numpy, pillow and scipy.
set -euo pipefail
cd "$(dirname "$0")/animations/generator"
export AZOTH_OUT="$(cd ../.. && pwd)/dist/animations"
mkdir -p "$AZOTH_OUT/system" "$AZOTH_OUT/previews"
for f in a[0-9][0-9]_*.py; do
  [ "$f" = "a00_test_still.py" ] && continue
  python3 "$f"
done
python3 a00_test_still.py
python3 z_battery_low.py
mv "$AZOTH_OUT/zz_battery_low.bin" "$AZOTH_OUT/system/battery_low.bin"
mv "$AZOTH_OUT"/*_preview.gif "$AZOTH_OUT/previews/"
echo "Rendered $(ls "$AZOTH_OUT"/*.bin | wc -l) animations"
