#!/bin/bash
# Builds MacFinderOS.iso with Debian live-build. Needs Debian/Ubuntu (or WSL) and internet. Run:  bash build-iso.sh
set -euo pipefail
cd "$(dirname "$0")"
SUDO=""; [ "$(id -u)" -ne 0 ] && SUDO="sudo"
command -v lb >/dev/null || { $SUDO apt-get update && $SUDO apt-get install -y live-build; }
$SUDO rm -rf build && mkdir build && cd build
$SUDO lb config --distribution bookworm --architectures amd64 --binary-images iso-hybrid \
  --debian-installer none --apt-recommends false --archive-areas "main contrib non-free non-free-firmware" \
  --iso-application "MacFinder OS" --iso-volume "MACFINDER" --bootappend-live "boot=live components quiet splash loglevel=0 vt.global_cursor_default=0 systemd.show_status=false rd.systemd.show_status=false udev.log_level=0 consoleblank=0 username=user"
$SUDO mkdir -p config/package-lists config/includes.chroot/opt config/includes.chroot/etc/skel config/hooks/normal
$SUDO cp ../overlay/packages.list config/package-lists/macfinder.list.chroot
$SUDO cp -r ../macfinder config/includes.chroot/opt/macfinder
$SUDO cp ../overlay/start.sh config/includes.chroot/opt/macfinder/start.sh
$SUDO cp ../overlay/persist.sh config/includes.chroot/opt/macfinder/persist.sh
$SUDO mkdir -p config/includes.chroot/etc/systemd/system
$SUDO cp ../overlay/macfinder.service config/includes.chroot/etc/systemd/system/macfinder.service
$SUDO cp ../overlay/9000-macfinder.hook.chroot config/hooks/normal/9000-macfinder.hook.chroot
$SUDO lb build
$SUDO mv live-image-amd64.hybrid.iso MacFinderOS.iso
ls -lh MacFinderOS.iso
