# CSMS Hub · firmware

ESP32-C3 Super Mini que barre 16 sensores capacitivos v1.2 a través del CD74HC4067 hacia el canal A0 del ADS1115. Muestra los voltajes en la OLED, los envía por USB y, cada minuto, al **servicio Fenocam del servidor del laboratorio**, que guarda el historial y lo muestra en su panel (`/fenocam/suelo`). El hub no sirve páginas: solo mide y envía.

Probado con Arduino ESP32 **3.3.12** y U8g2 **2.36.19**. El ADS1115 se maneja directo por registros, sin librería. Con WiFi y HTTP compila a ~1,16 MB (88 % de la partición por defecto).

## Cargar

```sh
cd firmware/csms_hub
arduino-cli compile -b esp32:esp32:esp32c3:CDCOnBoot=cdc --output-dir build .
arduino-cli upload  -b esp32:esp32:esp32c3:CDCOnBoot=cdc -p /dev/cu.usbmodemXXXX --input-dir build .
arduino-cli monitor -p /dev/cu.usbmodemXXXX --config baudrate=115200
```

`CDCOnBoot=cdc` es necesario: sin esa opción, el ESP32-C3 no envía nada por el USB. Gracias a D2 puedes dejar conectados el adaptador de 9 V y el USB a la vez.

## Qué hace

- Cada 10 s mide los 16 canales (el barrido dura ~5,6 s).
- Por canal: cambia el mux, espera 80 ms en silencio, hace **2 conversiones lentas de 8 SPS** y promedia. A 8 SPS el ADS promedia ~125 ms por dentro. Durante cada conversión no hay tráfico I2C: se inicia, se espera 135 ms y se lee una vez.
- Si una conversión falla, la reintenta una vez. Si vuelve a fallar, ese canal queda vacío en ese barrido y se cuenta el error. El barrido nunca se queda colgado.
- Un canal bajo 0,10 V se marca sin sensor. Ojo: un canal vacío flota entre 0,3 y 1 V y no se detecta como vacío. Declara los canales con sensor con `canales` (`todos`, `ninguno` o una lista como `1-4,7`). Los canales inactivos no se miden, y los minutos sin ningún dato no se envían.
- La OLED alterna cada 3 s entre S1–S8 y S9–S16. Si un envío falla, la reinicia sola, y además la reinicializa cada 60 s.
- El LED azul del Super Mini (GPIO8) se enciende mientras mide.

### Por qué se mide así

La salida del sensor v1.2 tiene alta impedancia (cientos de kΩ). Medido con el hub:

- **Si se consulta el ADS cada 4 ms mientras convierte**, la entrada baja ~130 mV (6 %) y sale «ruidosa».
- **Sin tráfico durante la conversión**, el valor es estable: S1 en aire dio 2210,4–2211,4 mV en barridos seguidos.
- Las dos conversiones de un canal difieren de forma constante en ~6 mV. La columna «ruido» de la tabla (`t`) refleja sobre todo esa diferencia. La repetibilidad real entre barridos es de ~0,2 mV.

## Registro en el servidor

```
16 sensores ─barrido cada 10 s─▶ hub ─promedio de 1 min─▶ POST /fenocam/api/suelo/ingest ─▶ SQLite (tabla suelo) ─▶ /fenocam/suelo
                                        └─ búfer de 24 h si el servidor no responde
```

- Cada minuto el hub promedia sus barridos por canal y guarda el resultado en un búfer de 1440 minutos.
- Entre barridos, nunca durante una medición, envía hasta 60 minutos por solicitud con el token `X-CSMS-Token`. Si falla, reintenta con espera creciente, de 10 s a 5 min.
- El hub no tiene reloj: manda la edad de cada minuto y el servidor fija la hora.
- Los canales inactivos (`canales`) no se miden y llegan como `null`.
- La OLED muestra el estado en la esquina: `red:ok`, `sin red`, `conect.`, `sin tok` o `error`.

**Configurar** (por USB, con `tools/csms.py`; el token y la contraseña nunca se muestran):

```sh
python3 tools/csms.py wifi              # te pide SSID y contraseña (ejecútalo tú)
python3 tools/csms.py config --ssh ALIAS # alias SSH del servidor (se guarda en .csms.local)
python3 tools/csms.py servidor http://TU_SERVIDOR/fenocam/api/suelo/ingest
python3 tools/csms.py token             # crea el token, lo instala en el servidor y en el hub
python3 tools/csms.py canales 1-4,7     # canales con sensor ("todos" para los 16)
python3 tools/csms.py estado            # red, servidor y envíos pendientes
```

Lo mismo se puede escribir en el monitor serie, con Enter: `ssid …`, `clave …`, `servidor …`, `token …`, `canales …`, `red` y `olvidar`.

**Si no conecta:** `red` muestra el motivo de la última desconexión, y `redes` lista las redes de 2,4 GHz que ve el hub, con su señal y su seguridad. Las redes WPA2-Empresa (p. ej., eduroam) no están soportadas. El Super Mini tiene una antena débil:
- `potencia <dBm>` ajusta la potencia de transmisión (8.5, 11, 13, 15, 17, 18.5, 19 o 19.5).
- En el laboratorio, la red llega a −85 dBm. Conectó con **13 dBm**: no conectó con 8,5 ni con 19,5. La configuración vive en la NVS del ESP32 y sobrevive a reinicios y cargas de firmware.

**Si el servidor cambia de IP:** `python3 tools/csms.py servidor http://NUEVA_IP/fenocam/api/suelo/ingest`.

## Salida USB

Por defecto sale CSV, con una fila por barrido y los valores en mV (promedio de las dos conversiones):

```
t_ms,S1_mV,S2_mV,...,S16_mV
3880,1523.4,1611.0,...,
```

| Tecla | Acción |
|---|---|
| `c` | CSV, y vuelve a imprimir el encabezado |
| `t` | Tabla con la desviación entre las dos conversiones de cada canal |
| `p` | Pausa o sigue |
| `m` | Mide una vez (útil en pausa) |
| `i` | Escanea el bus I2C |
| `d` | Diagnóstico: ACK de la OLED y del ADS, y reintentos y errores del ADS |
| `x` | Línea de tiempo del bus durante 60 ms tras una conversión en C2, C0, C1 y C0 |
| `r` | Captura cruda de S1 a 250 SPS (~1,7 s). Consultar tan seguido baja la lectura: sirve para ver la forma y el ruido, no el valor |
| `h` | Ayuda |

Con Enter: `red`, `redes`, `potencia …`, `canales …`, `ssid …`, `clave …`, `servidor …`, `token …` y `olvidar`. Ver [Registro en el servidor](#registro-en-el-servidor).

## Ajustes (`Config.h`)

- Pines: SDA 4, SCL 3, S0–S3 en 5, 6, 7 y 10, y LED en 8.
- `SENSOR_A_CANAL`: qué canal del mux corresponde a cada sensor. Si el 4067 resulta numerado al revés, se invierte esta tabla.
- `ESPERA_MUX_MS`, `CONVERSIONES`, `ESPERA_CONV_MS`, `PERIODO_MS` y `UMBRAL_SIN_SENSOR_V`.

## Si algo no anda

| Síntoma | Causa probable |
|---|---|
| Los 16 canales suben juntos lentamente, con unos 100 mVpp de ruido, y el ADS responde a veces | El lado analógico no tiene energía (solo USB, sin el adaptador de 9 V), o falla el 7805 o el LM317. Mide 5V_A y 3V3_A |
| `OLED: no encontrada` y `d` muestra 0x3C sin ACK | Revisa el cable: la OLED trae el orden GND, VCC, SCL, SDA y el conector J2 es SDA, SCL, GND, 3V3 |
| `ADS1115 no responde` en bucle | Sin 3V3_A, o problema en SDA/SCL. Prueba con `d` |
| Un sensor da ~0,4 V fijo y no cambia con agua | No le llega alimentación: mide VCC–GND en el sensor (debe dar ~4,9 V). En este hub, R3 era de 10 kΩ en vez de 10 Ω |
| Todo en `--` | No hay sensores conectados, o el 4067 no recibe VCC |
| Un canal siempre vacío y `x` muestra errores 4 periódicos tras convertir en él | El bus está cargado. En este hub era la OLED conectada en el orden equivocado; también puede ser un puente de estaño en esa fila |

## WiFi y ruido

Se probó encender el WiFi del ESP32 durante las mediciones: punto de acceso a 19,5 dBm, solo balizas y luego con ~200 paquetes UDP/s. S1 no cambió más allá de su deriva lenta (~1 mV en 50 s, igual que con el WiFi apagado), y la diferencia entre conversiones siguió en 4,2–4,6 mV.

El diseño lo aguanta: el 3V3 analógico sale de su propio LM317, los sensores tienen su filtro (10 Ω + 470 µF) y las tierras se unen en un solo punto. Además, cada conversión promedia 125 ms.

## Pendientes

Ver los [issues del repositorio](https://github.com/BIOLIMON/csms-hub/issues).
