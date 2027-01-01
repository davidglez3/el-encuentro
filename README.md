# El Encuentro

Web estática del bar El Encuentro: `index.html`, `ofertas.json` y `cervezas.json`, sin compilación.

La dirección, el contacto, el horario, los precios, las ofertas y los planes son de ejemplo. Cámbialos antes de difundir la web.

## Publicar

1. El repositorio tiene que ser público (o tener GitHub Pro).
2. Settings > Pages > Source: **GitHub Actions**.
3. Actions > Ofertas y publicación > Run workflow.

## Ofertas por Telegram

1. En Telegram, habla con `@BotFather`, envía `/newbot` y copia el token.
2. En Settings > Secrets and variables > Actions, crea el secreto `TELEGRAM_TOKEN`.
3. Envía `/id` a tu bot y pulsa Run workflow. Te responderá con tu número.
4. Guarda ese número en el secreto `TELEGRAM_ADMINS`. Para varias personas, sepáralos con comas.

Comandos:

    /oferta Jarra y nachos | Jarra de litro con nachos | 10 € | 15/01
    /lista                            ofertas con su número
    /precio 3 7,50                    cambia el precio de una oferta
    /editar 3 | | Texto nuevo | | no  deja vacío lo que no cambie; "no" quita la fecha
    /borrar 3
    /cervezas                         grifos con su número
    /cerveza 5 4,20                   cambia el precio de un grifo

La fecha es opcional: pasado ese día, la oferta desaparece de la web.
El bot se mira cada 15 minutos, de 8 a 22 h UTC, y GitHub puede retrasarse. Para no esperar, pulsa Run workflow.
En repositorios públicos, GitHub desactiva las tareas programadas tras 60 días sin actividad; se reactivan en Actions.

## Cambiar el resto

- **Noches:** lista `EDITA AQUÍ`, al final de `index.html`.
- **Cervezas (nombre, descripción, color):** `cervezas.json`.
- **Dirección, teléfono, correo y horario:** sección `id="visita"`.
