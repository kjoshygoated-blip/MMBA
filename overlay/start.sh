#!/bin/bash
# Starts the MacFinder OS server and shows it full screen
export MACFINDER_ISO=1 MF_PORT=48217
DATA=/tmp/mf-profile
if mountpoint -q /media/macdata && [ -d /media/macdata/chromium ]; then
  DATA=/media/macdata/chromium            # your USB stick keeps your account, notes, settings, apps and files
elif D=$(blkid -L MACDATA 2>/dev/null); then   # older option: a second stick labeled MACDATA
  sudo mkdir -p /media/macdata && sudo mount "$D" /media/macdata 2>/dev/null \
    && sudo chown "$(id -u):$(id -g)" /media/macdata 2>/dev/null && DATA=/media/macdata/chromium
fi
mkdir -p "$DATA"; rm -f "$DATA"/Singleton* 2>/dev/null
pkill -f macfinder/server.py 2>/dev/null
python3 /opt/macfinder/server.py >/tmp/mf.log 2>&1 &
for i in $(seq 1 40); do curl -s http://127.0.0.1:48217/ >/dev/null 2>&1 && break; sleep .25; done
exec chromium --user-data-dir="$DATA" --no-sandbox --ozone-platform=wayland --enable-features=UseOzonePlatform \
  --kiosk --app="http://localhost:48217/?t=local" --autoplay-policy=no-user-gesture-required \
  --noerrdialogs --disable-infobars --no-first-run --disable-translate --disable-session-crashed-bubble --password-store=basic
