# Capturas de pantalla

En COSMIC, **Impr Pant** a veces no responde: el portal
`xdg-desktop-portal-cosmic` se cae o el compositor no puede importar el
framebuffer (`Failed to render texture` / modificador DRM no reconocido). El
diálogo interactivo de `cosmic-screenshot` queda entonces en blanco o no aparece.

XappiensOS sustituye la acción del sistema por `/usr/lib/xappiens/screenshot`:

| Tecla | Acción |
|-------|--------|
| **Impr Pant** | Captura directa (sin modal), con reintento tras reiniciar el portal COSMIC |
| **Mayús + Impr Pant** | Selector interactivo de `cosmic-screenshot` |
| **Super + Mayús + S** | Recorte de área (`/usr/lib/xappiens/snip-area`) |

Las capturas se guardan en `~/Imágenes/Screenshots` (o la carpeta `PICTURES` de
`xdg-user-dir`).

`configure-desktop` publica estos valores en
`/etc/xappiens/cosmic/com.system76.CosmicSettings.Shortcuts/v1`, junto con el
historial del portapapeles. Las preferencias del usuario en `~/.config/cosmic`
siguen teniendo prioridad.

Tras instalar o actualizar el paquete conviene **volver a iniciar sesión** para
que el compositor lea la acción Screenshot actualizada.

## Validación

```bash
python3 -m unittest tests.test_configure_desktop tests.test_screenshot -v
/usr/lib/xappiens/screenshot
ls ~/Imágenes/Screenshots | tail
```
