#!/usr/bin/env bash
set -euo pipefail
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw deny 8000/tcp || true
sudo ufw deny 9880/tcp || true
sudo ufw deny 9881/tcp || true
sudo ufw deny 9890/tcp || true
sudo ufw enable
sudo ufw status verbose
