#!/bin/bash

# Exit immediately if a command exits with a non-zero status
set -e

echo "=== Starting FortiClient Upgrade Process ==="

# 1. Update the local package index to ensure everything is synced
echo "[1/5] Updating system package repositories..."
sudo apt-get update

# 2. Setup Fortinet 7.4 Repository Key and Source List
# Fortinet uses the 'ubuntu22' path in their official 7.4 repo channel to supply 24.04 compatible builds
echo "[2/5] Downloading and adding Fortinet repository signing key..."
wget -O - https://repo.fortinet.com/repo/forticlient/7.4/ubuntu22/DEB-GPG-KEY | \
    gpg --dearmor | \
    sudo tee /usr/share/keyrings/repo.fortinet.com.gpg > /dev/null

echo "[3/5] Creating Fortinet repository source file..."
echo "deb [arch=amd64 signed-by=/usr/share/keyrings/repo.fortinet.com.gpg] https://repo.fortinet.com/repo/forticlient/7.4/ubuntu22/ stable non-free" | \
    sudo tee /etc/apt/sources.list.d/repo.fortinet.com.list > /dev/null

# 3. Refresh repositories again to read the newly added source
echo "[4/5] Refreshing repository lists with the new Fortinet source..."
sudo apt-get update

# 4. Perform the upgrade to the latest 7.4 version (7.4.7.2003 Mature)
echo "[5/5] Upgrading FortiClient..."
sudo apt-get install --only-upgrade -y forticlient

# 5. Verification
echo "=== Upgrade Verification ==="
if command -v forticlient &> /dev/null; then
    INSTALLED_VER=$(forticlient --version 2>/dev/null || dpkg -s forticlient | grep Version)
    echo "Successfully updated! Current installation status:"
    echo "$INSTALLED_VER"
else
    echo "FortiClient install process completed, but the binary could not be verified automatically."
fi
