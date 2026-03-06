#!/bin/bash

server_name=$(hostname)

# Function for installation of Python3 on the device``

function python3_install() {
 echo ""
 echo "Python3 installation in progress on ${server_name}"
# sudo apt update
 sudo apt install python3 -y
 echo "Python3 is installed on ${server_name} "
 echo ""
}

function rpp_install() {
 echo ""
 echo "Please make sure you have completed the ssh key generation step"
 echo "RPP packages installation in progress on ${server_name}"
 #FILE_URL="https:/"
 #LOCAL_FILE="/var/log/new.py"
 cd Downloads/
 sudo wget --user=admin --password=BTIAdmin@123#$ http://10.110.0.32/iso/'my_rpp_build.py'
 sudo python3 'my_rpp_build.py'
 #sudo python3 $FILE_URL
 echo "Installing the script from $FILE_URL..."

}

function dlt_install() {
 echo ""
 echo "DLT viewer installation in progress on ${server_name}"
 sudo apt-get install dlt-viewer
 echo "DLT viewer is installed on ${server_name}..."

}

menu(){
 echo -ne "
 Software Installation Menu :-
 1) Python installer
 2) RPP Installer
 3) DLT viewer
 0) Exit
('Choose an option:') "
read a
case $a in
                1) python3_install ; menu ;;
                2) rpp_install ; menu ;;
                3) dlt_install ; menu ;;
                0) exit 0 ;;
                *) echo -e $red"Wrong option."$clear;
 WrongCommand;;
        esac
 }
 # Call the menu function
 menu
