#!/usr/bin/env bash
set -euo pipefail
# 假设项目部署在 /srv/tts-gateway
sudo cp deploy/systemd/tts-gateway.service /etc/systemd/system/tts-gateway.service
sudo systemctl daemon-reload
sudo systemctl enable --now tts-gateway
sudo systemctl status tts-gateway --no-pager
