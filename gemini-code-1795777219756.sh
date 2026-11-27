#!/bin/bash
set -u

LOG="/var/log/fsitam-intune-install.log"
exec >>"$LOG" 2>&1
echo "=== $(date) Freshservice ITAM Agent install start ==="

if [ -d "/opt/freshworks/freshservice-itam-agent" ] || /bin/launchctl print system/com.fsitam.agent.daemon >/dev/null 2>&1; then
  echo "Already installed; exiting."
  exit 0
fi

BASE="http://10.10.2.2/BTIversion_ubuntuISO/Freshservice"
ARCH=$(/usr/sbin/sysctl -n hw.optional.arm64 2>/dev/null)

if [ "$ARCH" = "1" ]; then
  ZIP="Freshservice-ITAM-macOS-Agent-ARM-1.0.0.0.zip"
else
  ZIP="Freshservice_macOS-Agent-Intel-1.0.0.0.zip"
fi

WORK=$(/usr/bin/mktemp -d /private/tmp/fsitam.XXXXXX) || { echo "mktemp failed"; exit 1; }
trap '/bin/rm -rf "$WORK"' EXIT

echo "Downloading $BASE/$ZIP ..."
/usr/bin/curl -fsSL --retry 2 --retry-delay 3 -o "$WORK/agent.zip" "$BASE/$ZIP" || {
  echo "Download failed"
  exit 1
}

/usr/bin/unzip -qo "$WORK/agent.zip" -d "$WORK/extracted" || {
  echo "Unzip failed"
  exit 1
}

PKG=$(/usr/bin/find "$WORK/extracted" -name "*.pkg" -maxdepth 3 | /usr/bin/head -n 1)
ENC=$(/usr/bin/find "$WORK/extracted" -name "fs_itam_agent_config.enc" -maxdepth 3 | /usr/bin/head -n 1)

if [ -z "$PKG" ] || [ ! -f "$PKG" ]; then
  echo "No .pkg found in archive"
  exit 1
fi

if [ -z "$ENC" ] || [ ! -f "$ENC" ]; then
  echo "fs_itam_agent_config.enc not found in archive"
  exit 1
fi

DIR=$(/usr/bin/dirname "$PKG")
if [ ! -f "$DIR/fs_itam_agent_config.enc" ]; then
  /bin/cp "$ENC" "$DIR/" || { echo "Failed to copy config file"; exit 1; }
fi

/usr/bin/defaults write /Library/Preferences/com.fsitam.agent.install AcceptEula -int 1

echo "Installing $PKG ..."
/usr/sbin/installer -pkg "$PKG" -target /
RESULT=$?
echo "Installer exit code: $RESULT"
exit $RESULT