#!/usr/bin/env bash
# XappiensOS: aplica el overlay de ficheros y ejecuta los hooks de una etapa.
#
# Uso: xappiens-hooks.sh <chroot|live> <directorio-chroot> <directorio-config>
#
# Se llama desde mk/chroot.mk con el chroot ya montado. Si la configuración de
# la distro no tiene overlay ni hooks (p. ej. pop-os), no hace nada.
set -euo pipefail

STAGE="$1"
ROOT="$2"
CONF="$3"

OVERLAY="$CONF/includes.$STAGE"
HOOKS="$CONF/hooks/$STAGE"

# El overlay del sistema instalado viaja dentro de xappiens-default-settings
# (packaging/build-deb.sh lo empaqueta desde includes.chroot) y lo instala
# hooks/chroot/05-default-settings.sh: así los ficheros pertenecen a un paquete
# que APT actualiza y puede desinstalar. Sólo se copia en crudo sin ese paquete.
packaged_overlay() {
    [ "$STAGE" = chroot ] && [ -n "${XAPPIENS_PACKAGES:-}" ] \
        && compgen -G "$XAPPIENS_PACKAGES/xappiens-default-settings_*_all.deb" >/dev/null
}

if [ -d "$OVERLAY" ] && packaged_overlay; then
    echo "==> [xappiens:$STAGE] overlay empaquetado en xappiens-default-settings"
elif [ -d "$OVERLAY" ]; then
    echo "==> [xappiens:$STAGE] overlay $OVERLAY"
    # Permisos normalizados (755 dirs / 644 ficheros): el repositorio puede
    # estar en un sistema de ficheros sin permisos POSIX (NTFS, exFAT...).
    # Los hooks se encargan de marcar como ejecutable lo que lo necesite.
    sudo rsync -rlpt --chmod=D755,F644 --exclude='__pycache__/' --exclude='*.py[co]' "$OVERLAY/" "$ROOT/"
fi

if [ -d "$HOOKS" ]; then
    sudo rm -rf "$ROOT/iso/hooks" "$ROOT/iso/packages"
    sudo mkdir -p "$ROOT/iso/hooks" "$ROOT/iso/packages"
    sudo rsync -rt --chmod=D755,F755 "$HOOKS/" "$ROOT/iso/hooks/"

    # Paquetes propios construidos por build.sh (packaging/build-deb.sh), para
    # que los hooks los instalen.
    if [ -n "${XAPPIENS_PACKAGES:-}" ] && [ -d "$XAPPIENS_PACKAGES" ]; then
        sudo rsync -rt --chmod=D755,F644 "$XAPPIENS_PACKAGES/" "$ROOT/iso/packages/"
    fi

    for hook in $(cd "$ROOT/iso/hooks" && ls -1 -- *.sh 2>/dev/null | sort); do
        echo "==> [xappiens:$STAGE] hook $hook"
        sudo env -i \
            PATH=/usr/sbin:/usr/bin:/sbin:/bin \
            DISTRO_CODE="${DISTRO_CODE:-}" \
            DISTRO_NAME="${DISTRO_NAME:-}" \
            DISTRO_VERSION="${DISTRO_VERSION:-}" \
            UBUNTU_CODE="${UBUNTU_CODE:-}" \
            UBUNTU_NAME="${UBUNTU_NAME:-}" \
            chroot "$ROOT" /bin/bash -e "/iso/hooks/$hook"
    done

    sudo rm -rf "$ROOT/iso/hooks" "$ROOT/iso/packages"
fi
