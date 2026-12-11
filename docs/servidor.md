# Registro en el servidor

El hub no sirve páginas. Cada minuto envía sus datos a un **servicio web del laboratorio** (el mismo que registra la cámara de fenotipado, «Fenocam»), ampliado para recibir también la humedad de suelo. Así comparte servidor, base de datos, proxy y estilo de panel con la Fenocam, sin tocar sus datos.

- **Panel:** `http://TU_SERVIDOR/fenocam/suelo`.
- **Código del servidor:** vive en el proyecto Fenocam, no en este repositorio. En su carpeta `server/`:
  - `fenocam_server.py`: rutas `/suelo` y `/api/suelo/*`, y la tabla `suelo`. Es Python 3 con solo la biblioteca estándar;
  - `web/suelo.html` y `web/suelo.js`;
  - los estilos del panel, al final de `web/style.css`.
- **Publicación:** nginx reenvía `/fenocam/` al servicio, que escucha en `127.0.0.1`.

## Datos

Tabla `suelo` en la misma base SQLite que la tabla `lecturas` de la Fenocam:

| Columna | Contenido |
|---|---|
| `device` | Nombre del hub (`csms-hub-XXXX`, según su MAC) |
| `ts` | Epoch (s) del fin del minuto medido. El hub no tiene reloj: manda la edad en ms y el servidor fija la hora |
| `n` | Barridos promediados en ese minuto (~6) |
| `s1` … `s16` | Voltaje en **mV, sin calibrar**. `NULL` = canal inactivo o sin dato |

Clave primaria `(device, ts)`: reenviar un mismo minuto no lo duplica. Los valores fuera de 0–5000 mV se descartan.

## API (bajo `/fenocam/`)

| Ruta | Respuesta |
|---|---|
| `GET suelo` | Panel: los 16 canales ahora, un gráfico pequeño por sensor con el cursor sincronizado, escala común o por sensor, rangos de 6 h a 30 d y CSV |
| `GET api/suelo/actual` | `{online, lectura: {ts, n, mv: [16]}, registros, desde, hub}` |
| `GET api/suelo/serie?desde=&hasta=&puntos=` | `{ts, n, canales: [16][[media, mín, máx]], paso}` |
| `GET api/suelo/csv?desde=&hasta=` | Una fila por minuto: `fecha_local, epoch_s, barridos, s1_mv … s16_mv` |
| `POST api/suelo/ingest` | Solo el hub, con el encabezado `X-CSMS-Token`. Cuerpo: `{"device", "version", "ip", "rssi", "pending", "readings": [[edad_ms, n, [mV×16 o null]], …]}`. Hasta 500 minutos por envío |

`desde` y `hasta` aceptan epoch o fecha ISO (`2026-12-10T08:00`). Por defecto, las últimas 24 h.

## Token

- El hub tiene **su propio token**, `csms_token`, guardado en el `config.json` del servicio (permisos 600). Es distinto del de la Fenocam, así que se puede revocar sin afectarla.
- Lo crea e instala `python3 tools/csms.py token`:
  - lo agrega por SSH al servidor indicado con `csms.py config --ssh ALIAS`;
  - lo guarda en el hub por USB;
  - lo guarda en `.csms.local`, ignorado por Git.

  Nunca se imprime.
- `--nuevo` lo rota; `--solo-hub` lo reenvía al hub sin tocar el servidor.

## Envío desde el hub

- Promedio de los barridos de cada minuto por canal, y búfer de 1440 minutos (24 h) en RAM.
- Envía **entre barridos, nunca durante una medición**, hasta 60 minutos por solicitud. Si falla, reintenta con espera creciente, de 10 s a 5 min.
- No se envían los minutos sin ningún canal con dato.

## Puesta en marcha (10 dic 2026)

1. Respaldo de la base del servicio.
2. Despliegue del servicio ampliado: se reinició solo y creó la tabla `suelo`. La Fenocam siguió registrando sin interrupción.
3. Instalación del token con `csms.py token`.
4. Primer envío del hub aceptado (HTTP 200).
