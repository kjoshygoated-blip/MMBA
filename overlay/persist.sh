#!/bin/bash
# MacFinder OS: keep everything on the SAME USB stick the system booted from.
# It only ever touches that one disk (it adds a data partition in the unused space). Other disks are never touched.
exec >>/tmp/persist.log 2>&1
MED=$(findmnt -rn -o SOURCE /run/live/medium 2>/dev/null)
[ -b "$MED" ] || { echo "no live medium found"; exit 0; }
PK=$(lsblk -no PKNAME "$MED" | head -1); [ -n "$PK" ] || exit 0
DISK=/dev/$PK; LABEL=MACFINDER-DATA
P=$(lsblk -lnpo NAME,LABEL "$DISK" | awk -v l="$LABEL" '$2==l{print $1; exit}')
if [ -z "$P" ]; then
  LINE=$(parted -s -m "$DISK" unit MB print free 2>/dev/null | awk -F: '$5 ~ /^free/ {s=$2; z=$4} END{print s":"z}')
  S=${LINE%%:*}; Z=${LINE##*:}; S=${S%MB}; Z=${Z%MB}
  echo "free space on $DISK starts at ${S}MB size ${Z}MB"
  if [ -n "$S" ] && [ -n "$Z" ] && awk "BEGIN{exit !($Z>=900)}"; then
    START=$(awk "BEGIN{printf \"%d\", int($S)+2}")
    BEFORE=$(lsblk -lnpo NAME "$DISK" | wc -l)
    parted -s "$DISK" mkpart primary ext4 "${START}MB" 100%
    partx -a "$DISK" 2>/dev/null; udevadm settle; sleep 1
    AFTER=$(lsblk -lnpo NAME "$DISK" | wc -l)
    if [ "$AFTER" -gt "$BEFORE" ]; then
      P=$(lsblk -lnpo NAME "$DISK" | tail -1)
      mkfs.ext4 -F -q -L "$LABEL" "$P" || P=""
    fi
  else
    echo "not enough free space on the USB stick - nothing will be saved"
  fi
fi
[ -n "$P" ] || exit 0
mkdir -p /media/macdata && mount "$P" /media/macdata || exit 0
U=$(id -un 1000 2>/dev/null || echo user); H=$(getent passwd "$U" | cut -d: -f6)
mkdir -p /media/macdata/chromium /media/macdata/home
for d in Desktop Documents Downloads Pictures Music Videos .local/share/Trash/files; do
  mkdir -p "/media/macdata/home/$d" "$H/$d"; mount --bind "/media/macdata/home/$d" "$H/$d"
done
chown -R "$U:$U" /media/macdata/chromium /media/macdata/home
echo "saving to $P ($DISK)"
