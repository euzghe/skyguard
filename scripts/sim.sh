#!/usr/bin/env bash
# PX4 SITL + Gazebo simülasyonunu başlatır (x500 quadcopter).
# PX4 farklı bir yerdeyse: PX4_DIR=/yol/PX4-Autopilot ./scripts/sim.sh
set -e

PX4_DIR="${PX4_DIR:-$HOME/dev/PX4-Autopilot}"
cd "$PX4_DIR"

# PX4'ün Python ortamı
source .venv/bin/activate
# Gazebo (pixi ile kurulu conda-forge ortamı)
eval "$(pixi shell-hook --shell bash --manifest-path Tools/setup/macos/pixi.toml)"
# PX4'ün Python'u, Gazebo ortamındaki Python'un önünde kalsın
export PATH="$PX4_DIR/.venv/bin:$PATH"
# Gazebo sunucusu ve arayüzü birbirini bilgisayar içinde bulsun
export GZ_IP=127.0.0.1

make px4_sitl gz_x500
