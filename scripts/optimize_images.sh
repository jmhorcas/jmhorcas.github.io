#!/usr/bin/env bash
# Generate the lightweight WebP versions used by the timelines:
#   assets/img/generated/thumb/<path>.webp  (carousel)
#   assets/img/generated/large/<path>.webp  (enlarged image)
# Originals are never modified. Only new or changed images are processed.
# Requires ImageMagick. Usage: scripts/optimize_images.sh
set -euo pipefail
cd "$(dirname "$0")/../assets/img"

make_webp() { # source, destination, max size
    [[ -f $2 && ! $1 -nt $2 ]] && return
    mkdir -p "$(dirname "$2")"
    magick "$1" -auto-orient -strip -resize "$3>" -quality 82 "$2"
    echo "$2"
}

for img in awards/* media/* software/*; do
    make_webp "$img" "generated/thumb/$img.webp" 640x960
    make_webp "$img" "generated/large/$img.webp" 1800x1800
done
