#!/bin/bash
# XappiensOS: instala xappiens-default-settings, que lleva todo el overlay
# (includes.chroot) y en su postinst aplica la identidad, el tema de Plymouth,
# el logo, los atajos de COSMIC y el servicio de Bluetooth. Así el sistema
# instalado desde la ISO es igual que un Pop!_OS convertido con el .deb, y APT
# puede actualizar o desinstalar esos ficheros.
set -euo pipefail

shopt -s nullglob
debs=(/iso/packages/xappiens-default-settings_*_all.deb)
if [ ${#debs[@]} -ne 1 ]; then
    echo "ERROR: falta xappiens-default-settings en /iso/packages; construye con ./build.sh" >&2
    exit 1
fi

# El initramfs se regenera en la etapa live; bt-quirks se aplica al arrancar.
export DEBIAN_FRONTEND=noninteractive XAPPIENS_NO_INITRAMFS=1 XAPPIENS_IMAGE_BUILD=1
apt-get install -y --no-install-recommends "${debs[0]}"

# El postinst tolera fallos de set-logo y configure-desktop en un sistema ya
# instalado; en la ISO, mejor detenerse que publicarla a medias.
fail() { echo "ERROR: $*" >&2; exit 1; }
grep -q '^ID=xappiens' /etc/xappiens/os-release || fail "falta la identidad en /etc/xappiens"
[ "$(readlink -f /usr/share/plymouth/themes/default.plymouth)" = \
  /usr/share/plymouth/themes/xappiens/xappiens.plymouth ] || fail "el tema de Plymouth no es xappiens"
grep -q clipboard-history /etc/xappiens/cosmic/com.system76.CosmicSettings.Shortcuts/v1/defaults \
    || fail "configure-desktop no publicó los atajos de XappiensOS"
systemctl is-enabled xappiens-bt-quirks.service >/dev/null || fail "xappiens-bt-quirks.service no está activado"

echo "Tema de Plymouth: $(readlink -f /usr/share/plymouth/themes/default.plymouth)"
echo "Logo: $(readlink -f /usr/share/icons/Pop/256x256/places/distributor-logo.svg 2>/dev/null || echo '(sin tema Pop)')"
echo "Avatar: $(readlink -f /usr/share/pixmaps/faces/pop-robot.png 2>/dev/null || echo '(sin avatar de Pop)')"
