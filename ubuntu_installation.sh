#!/bin/bash

echo "--- Starting of the script ---"
sudo apt update

sudo apt install xrdp -y
sudo systemctl start xrdp
sudo systemctl enable xrdp

#install the vim editor
sudo apt-get install vim -y

#echo "--- Append the changes to the file ---"
sudo sed -i 's/#domain-name=local/domain-name=.alocal/g' /etc/avahi/avahi-daemon.conf

#echo "--- Restart the avahi service ---"
sudo systemctl restart avahi-daemon.service

#Need to remove the domain from AD first and then we can connect the domain

#echo "--- Add entry to the local hosts file ---"
sudo sed -i "2c 127.0.0.1 $(hostname).bmwtechworks.local $(hostname)" /etc/hosts

sudo sed -i '2a\
10.110.0.15 BTIPUNAD01.bmwtechworks.local bmwtechworks.local\
10.110.41.11 BTICHNAD01.bmwtechworks.local bmwtechworks.local\
10.110.17.15 BTIBLRADSRV01.Bmwtechworks.local bmwtechworks.local' /etc/hosts

#echo "--- update the package ---"
sudo apt update

sudo apt install realmd sssd sssd-tools libnss-sss libpam-sss krb5-user adcli samba-common-bin oddjob oddjob-mkhomedir packagekit -y

#a. BMWTECHWORKS.LOCAL 
#b. BTIPUNAD01
#c. BTIPUNAD01

sudo pam-auth-update --enable pam_winbind

sudo pam-auth-update --enable mkhomedir

#echo "--- Restart the sssd service ---"
sudo systemctl restart sssd

#echo "--- Join the Domain to the System ---"
realm discover bmwtechworks.local

echo "admin@123" | sudo realm join -v --user=administrator bmwtechworks.local
#----
#admin@123 
#----

#echo "--- Install the Chrony service and enable it ---"
sudo apt install chrony -y
sudo systemctl enable chrony
sudo systemctl start chronyd
sudo systemctl restart chrony

#echo "--- Append the permissive access in sssd.conf file ---"
sudo sed -i "18i ad_gpo_access_control = permissive" /etc/sssd/sssd.conf
sudo sed -i "14c fallback_homedir = /home/%u" /etc/sssd/sssd.conf
sudo sed -i "16c use_fully_qualified_names = False" /etc/sssd/sssd.conf

#echo "--- Check for the nvidia drivers ---"
sudo lspci | grep -i nvidia

sudo lsmod | grep nvidia

#echo "--- Remove the nvidia drivers ---"
sudo apt remove --purge nvidia-* -y

#echo "--- Update and upgrade the packages ---"
sudo apt update && sudo apt upgrade -y

#echo "--- Add the Restrictions to apt-repository ---"
sudo printf "\n" | sudo add-apt-repository restricted
sudo printf "\n" | sudo add-apt-repository multiverse
sudo apt update

#echo "--- check the Kernel version ---"
uname -r

sudo tee /etc/udev/rules.d/99-usb-restriction.rules <<EOF
# Allow YubiKeys (specifically looking for HID/FIDO/SmartCard interfaces)
SUBSYSTEMS=="usb", ATTRS{idVendor}=="1050", ACTION=="add", ATTR{authorized}="1"

# Block all USB Mass Storage devices
SUBSYSTEM=="usb", ENV{ID_USB_INTERFACES}=="*:08*:*", ACTION=="add", ATTR{authorized}="0"
EOF

sudo udevadm control --reload-rules
sudo udevadm trigger

sudo systemctl start intune-daemon.service
sudo systemctl start intune-daemon.socket

sudo apt update

sudo apt install build-essential linux-headers-$(uname -r) -y

software-properties-gtk

echo "--- End of the script ---"-
