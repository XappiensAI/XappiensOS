# cosmic-config busca los valores del sistema en XDG_DATA_DIRS, no en /etc/cosmic.
# El directorio generado conserva todos los atajos de COSMIC y añade Super+V.
case ":${XDG_DATA_DIRS:-}:" in
    *:/etc/xappiens:*) ;;
    *) XDG_DATA_DIRS="/etc/xappiens:${XDG_DATA_DIRS:-/usr/local/share:/usr/share}" ;;
esac
export XDG_DATA_DIRS
# También cubre gestores --user que ya estaban activos al instalar el paquete
# (por ejemplo con linger). start-cosmic sólo importa claves ya conocidas por
# el gestor antes de iniciar el compositor; registra aquí XDG_DATA_DIRS.
# Sólo si al gestor le falta /etc/xappiens y nunca desde SSH ni consolas de
# texto: un login así no debe pisar el entorno de la sesión gráfica abierta.
if [ "${XDG_SESSION_TYPE:-}" != tty ] && [ -z "${SSH_CONNECTION:-}${SSH_TTY:-}" ] \
        && command -v systemctl >/dev/null 2>&1; then
    case "$(systemctl --user show-environment 2>/dev/null | sed -n 's/^XDG_DATA_DIRS=//p')" in
        */etc/xappiens*) ;;
        *) systemctl --user import-environment XDG_DATA_DIRS >/dev/null 2>&1 || true ;;
    esac
fi
