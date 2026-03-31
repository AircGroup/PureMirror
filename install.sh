#!/bin/bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SERVICE_USER="${SUDO_USER:-$USER}"
INSTALL_DIR="/opt/pure-mirror"

if [ "$EUID" -ne 0 ]; then
    echo "Run as root or with sudo"
    exit 1
fi

echo "Installing pure-mirror..."

mkdir -p "$INSTALL_DIR"
cp "$SCRIPT_DIR"/*.py "$INSTALL_DIR/"
chmod +x "$INSTALL_DIR"/*.py

cat > /etc/systemd/system/pure-mirror-resync.service <<EOF
[Unit]
Description=Pure Mirror Resync
After=network-online.target
Wants=network-online.target

[Service]
Type=oneshot
User=$SERVICE_USER
ExecStart=/usr/bin/python3 $INSTALL_DIR/resync.py
StandardOutput=journal
StandardError=journal
EOF

cat > /etc/systemd/system/pure-mirror-resync.timer <<EOF
[Unit]
Description=Pure Mirror Resync Timer

[Timer]
OnBootSec=5min
OnUnitActiveSec=1h
Persistent=true

[Install]
WantedBy=timers.target
EOF

cat > /etc/systemd/system/pure-mirror-clear.service <<EOF
[Unit]
Description=Pure Mirror Clear Old Files

[Service]
Type=oneshot
User=$SERVICE_USER
ExecStart=/usr/bin/python3 $INSTALL_DIR/clear.py
StandardOutput=journal
StandardError=journal
EOF

cat > /etc/systemd/system/pure-mirror-clear.timer <<EOF
[Unit]
Description=Pure Mirror Clear Timer

[Timer]
OnCalendar=daily
Persistent=true

[Install]
WantedBy=timers.target
EOF

systemctl daemon-reload
systemctl enable --now pure-mirror-resync.timer
systemctl enable --now pure-mirror-clear.timer

echo "Installation complete"
echo "Check status: systemctl status pure-mirror-resync.timer"
echo "Check logs: journalctl -u pure-mirror-resync.service"
