#!/bin/sh
# Run as root with the existing HTTPS virtual host file as the sole argument.
set -eu
site=$(readlink -f "$1")
test -f "$site"
cd "$(dirname "$0")"
if ! getent passwd dragon-mirror >/dev/null; then
    useradd --system --user-group --no-create-home --home-dir /var/lib/dragon-mirror --shell /usr/sbin/nologin dragon-mirror
fi
install -d -m 0755 /usr/local/lib/dragon-mirror /var/cache/nginx
install -d -o dragon-mirror -g dragon-mirror -m 0755 /var/www/dragon-companion
install -d -o dragon-mirror -g dragon-mirror -m 0700 /var/lib/dragon-mirror
install -d -o www-data -g www-data -m 0700 /var/cache/nginx/dragon-wakeup
install -m 0644 sync.py /usr/local/lib/dragon-mirror/sync.py
runuser -u dragon-mirror -- /usr/bin/python3 -I /usr/local/lib/dragon-mirror/sync.py
install -m 0644 dragon-mirror.service dragon-mirror.socket /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now dragon-mirror.socket
backup=$(mktemp -d /var/backups/dragon-https.XXXXXXXX)
cp -p "$site" "$backup/site"
include=/etc/nginx/snippets/dragon-companion.conf
rate=/etc/nginx/conf.d/dragon-rate.conf
for name in "$include" "$rate"; do
    if [ -f "$name" ]; then cp -p "$name" "$backup/"; fi
done
install -m 0644 dragon-companion.conf "$include"
install -m 0644 dragon-rate.conf "$rate"
python3 - "$site" "$include" <<'PY'
from pathlib import Path
import re,sys
site = Path(sys.argv[1])
old = site.read_text()
line = "    include " + sys.argv[2] + ";"
if line.strip() not in old:
    points = list(re.finditer(r"(?m)^ *listen +443 +ssl[^;]*;[ \t]*$",old))
    if len(points)!=1:
        raise SystemExit("Expected one HTTPS server")
    at = points[0].end()
    site.write_text(old[:at]+"\n"+line+old[at:])
PY
if ! nginx -t || ! systemctl reload nginx; then
    cp -p "$backup/site" "$site"
    for name in "$include" "$rate"; do
        original="$backup/$(basename "$name")"
        if [ -f "$original" ]; then
            cp -p "$original" "$name"
        else
            mv "$name" "$backup/"
        fi
    done
    nginx -t
    exit 1
fi
echo "HTTPS configuration saved at $backup"
systemctl is-active nginx dragon-mirror.socket
