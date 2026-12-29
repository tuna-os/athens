#!/bin/sh
# Fail when /root or /home of an image root is not a relative link into /var.
# bootc resolves /root inside the target root at install, and an absolute link
# leaves that root (tuna-os/athens#59).
#
# Usage: check-image-links.sh [ROOT]    (ROOT defaults to /)
set -eu

root="${1:-/}"
root="${root%/}"
status=0

for pair in root:var/roothome home:var/home; do
    name="${pair%%:*}"
    want="${pair#*:}"
    found="$(readlink "$root/$name" || true)"
    if [ "$found" != "$want" ]; then
        echo "link check: /$name must be a link to $want, found '${found:-not a link}'" >&2
        status=1
    fi
done

exit "$status"
