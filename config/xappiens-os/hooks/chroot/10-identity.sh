#!/bin/bash
# XappiensOS: la identidad (/etc/xappiens/*) la escribe y activa el postinst de
# xappiens-default-settings (05-default-settings.sh). Aquí sólo se activa su
# servicio de arranque: la imagen de la ISO vuelve a la identidad de Pop!_OS
# para el instalador (ver hooks/live/90-identity.sh).
set -euo pipefail

systemctl enable xappiens-identity.service

echo "Identidad del sistema:"
cat /etc/os-release
