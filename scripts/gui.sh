#!/usr/bin/env bash
# Gazebo arayüzünü açar (simülasyon scripts/sim.sh ile ayrıca çalışıyor olmalı).
set -e

PX4_DIR="${PX4_DIR:-$HOME/dev/PX4-Autopilot}"
cd "$PX4_DIR"

eval "$(pixi shell-hook --shell bash --manifest-path Tools/setup/macos/pixi.toml)"
# Arayüz, sunucuyu bilgisayar içinde bu adresten bulur
export GZ_IP=127.0.0.1

gz sim -g
