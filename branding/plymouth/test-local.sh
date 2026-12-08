#!/usr/bin/env bash
# Prueba la pantalla de arranque de XappiensOS en este equipo, sin reiniciar.
#
# Uso (necesita sudo):  branding/plymouth/test-local.sh [segundos] [--password]
#
# Ejecútalo desde una consola de texto (Ctrl+Alt+F3, inicia sesión y lanza el
# script): Plymouth necesita la pantalla para él solo y no se ve encima de una
# sesión gráfica. El tema se copia con otro nombre (xappiens-prueba) y se
# elige con plymouth.theme= en una línea de arranque simulada: no se tocan las
# alternativas, plymouthd.conf ni el tema que instala xappiens-default-settings.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC="$HERE/../../config/xappiens-os/includes.chroot/usr/share/plymouth/themes/xappiens"
THEMES=/usr/share/plymouth/themes
NAME=xappiens-prueba
DEST="$THEMES/$NAME"
SECS=10
ASK_PASSWORD=0
for arg in "$@"; do
    case "$arg" in
        --password) ASK_PASSWORD=1 ;;
        ''|*[!0-9]*) echo "Argumento no válido: $arg" >&2; exit 2 ;;
        *) SECS="$arg" ;;
    esac
done

command -v plymouthd >/dev/null || { echo "plymouth no está instalado" >&2; exit 1; }
[ -f "$SRC/xappiens.plymouth" ] || { echo "No encuentro el tema en $SRC" >&2; exit 1; }
if [ -e "$DEST" ] && [ ! -f "$DEST/.xappiens-prueba" ]; then
    echo "$DEST existe y no lo creó este script; no lo toco." >&2
    exit 1
fi

restore() {
    sudo plymouth quit 2>/dev/null || true
    sudo rm -rf "$DEST"
    echo "Prueba terminada; el tema del sistema no se ha modificado."
}

trap restore EXIT
sudo rm -rf "$DEST"
sudo mkdir -p "$DEST"
sudo touch "$DEST/.xappiens-prueba"
sudo cp "$SRC"/*.png "$DEST"/
sed -e "s|^ImageDir=.*|ImageDir=$DEST|" "$SRC/xappiens.plymouth" \
    | sudo tee "$DEST/$NAME.plymouth" >/dev/null

sudo plymouthd --kernel-command-line="quiet splash plymouth.theme=$NAME"
sudo plymouth show-splash
if [ "$ASK_PASSWORD" = 1 ]; then
    sleep 3
    sudo plymouth ask-for-password --prompt "Contraseña del disco (prueba, escribe cualquier cosa)" >/dev/null || true
fi
sleep "$SECS"
