# Bitácora del desarrollo

Registro de decisiones, problemas y mediciones, en orden. Sirve para entender **por qué** el hub es como es.

## 25 nov 2026 · Diseño inicial

- **Idea de partida:** ESP32-C3 Super Mini en una perfboard de 10×10, con un multiplexor TCA9548A y un ADC externo, para minimizar el ruido.
- **Cambio de multiplexor:** el TCA9548A solo conmuta el bus I²C, no señales analógicas, así que se cambió por un **CD74HC4067**. Este lleva los 16 sensores a la entrada A0 de **un solo ADS1115**: un solo camino de medición y una sola referencia para todos los canales. El ADC interno del ESP32 no se usa.
- **Filtros RC por canal** (1 kΩ + 100 nF) **antes** del mux.
- **Alimentación:** el 3,3 V del ESP32 es ruidoso por los picos del WiFi, así que se separaron las ramas:
  - adaptador de 9 V, con un 1N4007 de protección;
  - un 7805 para lo digital y los sensores;
  - un LM317 propio para el ADS y el mux;
  - tierras unidas en un solo punto.

  MechatronicStore no tenía LDO de bajo ruido ni ferritas: el LM317 con 10 µF en ADJ cubre ese rol.
- Lista de compra ajustada al catálogo de MechatronicStore.

## 27 nov · Compactación a 7×9 cm y paso a KiCad

- **Reorganización para la placa de 7×9 (24×30 agujeros):**
  - el 4067 va vertical, con sus C0–C15 en línea con los 16 conectores del borde derecho;
  - los condensadores de cada canal van bajo el 4067;
  - el ADS va vertical, alineado con el mux;
  - un solo 7805, y el 5 V de los sensores con su propio filtro de 10 Ω + 470 µF;
  - EN del mux fijo a GND.
- Los dibujos a mano tenían el jack mal ubicado y piezas que chocaban con los módulos. Se rehízo el layout como **script de KiCad**, con un chequeo físico propio (alturas bajo los módulos, cuerpos, disipador) más el DRC. Resultado: 0 problemas físicos y ningún corto.

## 28 nov · Compras y caja

- Se compraron módulos, reguladores, pasivos, cables JST XH y sensores.
- Los pares JST XH no calzan a 2,54 mm en fila, así que **la mitad del par se suelda directo** a la placa.
- **Caja en OpenSCAD**, con el estilo de la caja de la Fenocam:
  - tornillos M3 DIN912 sin tuercas;
  - OLED con contraplaca;
  - hueco con faldón sobre los conectores;
  - jack y USB atrás;
  - panal de ventilación junto al disipador.

  Se verificaron los choques contra el modelo de la placa generado desde KiCad.

## 30 nov · Diodo D2

- Con el USB del PC y el 9 V conectados a la vez quedaban dos fuentes de 5 V en paralelo.
- Se agregó **D2 (1N4007)** entre el 7805 y el pin 5V del ESP32, acostado bajo el módulo, y se regeneró y verificó el layout.

## 9–10 dic · Firmware v1 y puesta en marcha

1. **El barrido se colgaba:** la librería Adafruit del ADS espera la conversión sin límite. Se reemplazó por manejo directo de registros, con tiempo máximo y reintento.
2. **Con solo USB todo flotaba:** era lo esperado por D2, no una falla.
3. **El bus I²C fallaba en C0 y no aparecía la OLED:** la OLED estaba conectada en el orden de J2. Al cruzar los cables por nombre, todo quedó limpio, con 0 errores.
4. **Los sensores no respondían, con ~0,43 V fijos, en cualquier conector:** el sensor recibía 1,46 V porque **R3 era de 10 kΩ en vez de 10 Ω**. Tras cambiarla: 2,21 V en aire.
5. **Ruido aparente de 300–400 mVpp:**
   - Una captura cruda a 860 SPS mostró un transitorio al empezar cada conversión.
   - Después se descubrió que **la actividad I²C mientras el ADS convierte arrastra la entrada ~130 mV**, porque la salida del sensor tiene alta impedancia.
   - Solución: 80 ms de espera tras cambiar de canal, y **2 conversiones de 8 SPS por canal, sin tocar el bus mientras convierte**.
   - Resultado: S1 en aire da 2210,4–2211,4 mV, con ~0,2 mV entre barridos.
6. **Sensor en agua destilada:** 1292 mV, contra 2211 mV en aire. Un rango de ~920 mV con menos de 2 mV de variación.
7. **¿El WiFi mete ruido?** Se midió con un punto de acceso a 19,5 dBm, solo con balizas y luego con ~200 paquetes UDP/s: **sin efecto medible**. El diseño de la alimentación lo absorbe.

## 10 dic · Registro en el servidor

- Para no cargar al ESP32 con un dashboard, el hub **envía cada minuto** al servicio Fenocam del servidor del laboratorio. Allí se agregó la tabla `suelo`, la API y el panel `/fenocam/suelo`, con un token propio. Ver [servidor.md](servidor.md).
- El hub promedia por minuto, guarda hasta 24 h si no hay red y envía entre barridos.
- Se configura por USB con `tools/csms.py`, sin mostrar el token ni la contraseña.
- **WiFi:** la red del laboratorio llega a −85 dBm.
  - Con 8,5 y con 19,5 dBm el saludo con el punto de acceso fallaba (motivos 2, 15 y 204); con **13 dBm** conectó.
  - Se agregaron los comandos `redes`, `potencia` y el motivo de desconexión.
  - Tras un reinicio, la reconexión automática se quedaba pegada, así que se agregó un **vigilante** que rehace la conexión al minuto sin red.
- **Canales vacíos:** un conector sin sensor marca 0,3–1 V y se registraba como dato. Por ahora se declaran los canales a mano (`canales`), incluido `ninguno`, y los minutos sin datos no se envían.

## Lecciones

- Con sensores de **alta impedancia**, la forma de medir importa tanto como el ADC. Ojo con el tráfico digital durante la conversión.
- Verificar el **código de colores** de cada resistencia de 5 bandas antes de soldar.
- Revisar el **orden de los pines** de cada módulo contra el del conector de la placa.
- El ESP32-C3 Super Mini necesita probar la **potencia de transmisión**: ni la mínima ni la máxima fueron las mejores.
