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

### Recorte de área (Super + Mayús + S)

`snip-area` pide al portal una captura sin diálogo, la muestra congelada en una
capa superpuesta (layer-shell) por monitor y recorta el rectángulo que se
arrastra. Al soltar, el PNG se copia al portapapeles y se guarda como
`Recorte_<fecha>.png`. Esc o el botón derecho cancelan; Enter acepta la
selección actual. Necesita `python3-gi-cairo`: sin él la capa no puede dibujar,
así que el programa lo comprueba antes y avisa con una notificación en vez de
dejar la pantalla en blanco. Cualquier error al dibujar cierra el recorte y,
como red de seguridad, la capa se retira sola a los tres minutos.

Si el portal reinicia el backend de COSMIC, se hace con
`systemctl --user restart org.freedesktop.impl.portal.desktop.cosmic.service`
y sólo si esa unidad no existe se recurre a matar y relanzar el proceso.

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
python3 -m unittest tests.test_configure_desktop tests.test_screenshot tests.test_snip_area -v
/usr/lib/xappiens/screenshot
ls ~/Imágenes/Screenshots | tail
```
