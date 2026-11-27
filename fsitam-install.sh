#!/bin/bash
LOG="/var/log/fsitam-intune-install.log"
exec >>"$LOG" 2>&1
echo "$(date) start"
if /bin/launchctl list | grep -q "com.fsitam.agent.daemon"; then
  echo "already installed"; exit 0
fi
BASE="http://10.100.26.20/BTIversion_ubuntuISO/Freshservice"
if [ "$(/usr/sbin/sysctl -n hw.optional.arm64 2>/dev/null)" = "1" ]; then
  ZIP="Freshservice-ITAM-macOS-Agent-ARM-1.0.0.0.zip"
else
  ZIP="Freshservice_macOS-Agent-Intel-1.0.0.0.zip"
fi
WORK=$(/usr/bin/mktemp -d /private/tmp/fsitam.XXXXXX)
/usr/bin/curl -fsSL -o "$WORK/agent.zip" "$BASE/$ZIP" || { echo "download failed"; exit 1; }
/usr/bin/unzip -q "$WORK/agent.zip" -d "$WORK" || { echo "unzip failed"; exit 1; }
PKG=$(/usr/bin/find "$WORK" -name "*.pkg" | /usr/bin/head -n 1)
DIR=$(/usr/bin/dirname "$PKG")
ENC=$(/usr/bin/find "$WORK" -name "fs_itam_agent_config.enc" | /usr/bin/head -n 1)
[ -f "$DIR/fs_itam_agent_config.enc" ] || /bin/cp "$ENC" "$DIR/"
/usr/bin/defaults write /Library/Preferences/com.fsitam.agent.install AcceptEula '1'
cd "$DIR" && /usr/sbin/installer -pkg "$PKG" -target /
RESULT=$?
echo "installer exit code $RESULT"
/bin/rm -rf "$WORK"
exit $RESULT
