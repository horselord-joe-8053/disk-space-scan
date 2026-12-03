#!/usr/bin/env bash
# diagnose_recent_growth.sh
#
# Read-only snapshot of what is using the internal disk right now, aimed at
# a sudden free-space drop (minutes to hours), not a full-disk walk.
#
# Checks that explained past drops on this Mac:
#   - APFS free vs purgeable (df "Available" includes purgeable)
#   - swap files under /System/Volumes/VM (recreated after reboot, 1 GiB each)
#   - local Time Machine snapshots
#   - staged macOS update (/System/Volumes/Update)
#   - Cursor ShipIt updater cache
#   - Docker.raw falling back onto the internal disk
#   - large files touched in the last WINDOW_MIN minutes in known hot paths
#
# Usage:
#   ./diagnose_recent_growth.sh
#   WINDOW_MIN=20 ./diagnose_recent_growth.sh

set -u

WINDOW_MIN="${WINDOW_MIN:-20}"
HOME_DIR="${HOME}"

section() {
  echo
  echo "=== $* ==="
}

section "When"
date

section "Free space (df Available includes purgeable on APFS)"
df -h / /System/Volumes/Data /System/Volumes/VM 2>/dev/null || df -h /

section "APFS volume accounting"
diskutil info / 2>/dev/null | grep -E "Volume Name|File System|Volume Free Space|Volume Available Space|Container Free Space|Purgeable|Volume Used Space|APFS Container" || true

section "APFS container volumes (Capacity Consumed)"
diskutil apfs list 2>/dev/null | grep -E "Volume disk|Name:|Capacity Consumed|Capacity Not Allocated|Role:" | head -80 || true

section "Boot time"
sysctl kern.boottime 2>/dev/null || true
uptime || true

section "Swap / VM (often the post-reboot drop)"
echo "-- vm.swapusage --"
sysctl vm.swapusage 2>/dev/null || true
echo "-- memory_pressure --"
memory_pressure 2>/dev/null | head -30 || true
echo "-- /System/Volumes/VM --"
du -sh /System/Volumes/VM /private/var/vm 2>/dev/null || true
# Birth time tells us whether these files appeared after the reboot.
if ls /System/Volumes/VM/swapfile* >/dev/null 2>&1; then
  stat -f "birth=%SB  modified=%Sm  size=%z  %N" /System/Volumes/VM/swapfile* 2>/dev/null || true
else
  echo "(no swapfile* under /System/Volumes/VM)"
  ls -lhT /System/Volumes/VM 2>/dev/null | head -30 || true
fi
echo "-- sleepimage / other vm files --"
ls -lhT /System/Volumes/VM /private/var/vm 2>/dev/null | head -40 || true

section "RAM by process name (swap grows when this exceeds physical RAM)"
ps -axo rss,comm | awk '{rss[$2]+=$1; n[$2]++} END {for (c in rss) printf "%8.0f MB  %4d procs  %s\n", rss[c]/1024, n[c], c}' | sort -nr | head -12 || true

section "Local Time Machine snapshots"
tmutil listlocalsnapshots / 2>/dev/null || echo "(tmutil listlocalsnapshots failed)"

section "Staged macOS update"
du -sh /System/Volumes/Update /System/Volumes/Update/* 2>/dev/null | sort -hr | head -20 || true

section "Cursor updater cache (ShipIt) and internal Application Support"
du -sh "$HOME_DIR/Library/Caches"/com.todesktop.*.ShipIt 2>/dev/null || echo "(no ShipIt cache)"
du -sh "$HOME_DIR/Library/Application Support/Cursor" 2>/dev/null || true
du -sh -P "$HOME_DIR/Library/Application Support/Cursor"/* 2>/dev/null | sort -hr | head -12 || true

section "Docker internal disk image (should stay small if SSD relocation held)"
DOCKER_RAW="$HOME_DIR/Library/Containers/com.docker.docker/Data/vms/0/data/Docker.raw"
if [[ -e "$DOCKER_RAW" ]]; then
  echo "INTERNAL Docker.raw present:"
  ls -lhT "$DOCKER_RAW" 2>/dev/null || true
  du -sh "$DOCKER_RAW" 2>/dev/null || true
else
  echo "No internal Docker.raw (good if the SSD image is in use)."
fi
du -sh "$HOME_DIR/Library/Containers/com.docker.docker" 2>/dev/null || true

section "Chrome cache link (do not follow; size on internal disk only)"
du -sh -P "$HOME_DIR/Library/Caches/Google" 2>/dev/null || true

section "Known runaway log"
ALEMBIC="$HOME_DIR/projects/languages/portuguese-learn/logs/migrate/alembic.log"
if [[ -f "$ALEMBIC" ]]; then
  ls -lhT "$ALEMBIC"
else
  echo "alembic.log not present"
fi

section "Large files born in the last ${WINDOW_MIN} min (shallow; skips dependency trees)"
# Birth time, not mtime: a log appended today still has an old birth, and a
# full walk of ~/Library/Containers or an SSD symlink will stall the disk.
HOT_ROOTS=(
  "$HOME_DIR/Library/Logs"
  "$HOME_DIR/Library/Caches"
  "$HOME_DIR/Library/Application Support/Cursor"
  "$HOME_DIR/.cursor"
  "$HOME_DIR/Downloads"
  "$HOME_DIR/projects/languages"
  "/private/var/log"
  "/Library/Updates"
)
for root in "${HOT_ROOTS[@]}"; do
  [[ -d "$root" ]] || continue
  echo "-- $root --"
  find "$root" -maxdepth 6 \
    \( -name node_modules -o -name .venv -o -name venv -o -name .git -o -name target \) -prune -o \
    -type f -Bmin "-${WINDOW_MIN}" -size +20M -print0 2>/dev/null \
    | xargs -0 stat -f "%z  %SB  %N" 2>/dev/null \
    | sort -nr \
    | head -12 \
    || true
done

section "DONE"
df -h / | tail -1
