#!/bin/sh
# Linux: sudo apt install python3-requests, Brave z brave.com. Pierwszy raz: ./uruchom-linux.sh widevine
cd "$(dirname "$0")" && exec python3 telewizja.py "$@"
