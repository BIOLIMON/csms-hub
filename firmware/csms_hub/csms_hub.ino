// SPDX-FileCopyrightText: 2026 Nicolás Müller, PGR Lab (Universidad Andrés Bello)
// SPDX-License-Identifier: GPL-3.0-or-later
// CSMS Hub - firmware (ver Config::VERSION)
// ESP32-C3 Super Mini + CD74HC4067 + ADS1115 + OLED SSD1315, 16 sensores capacitivos v1.2.
// Barre los canales activos, muestra los voltajes en la OLED, los envia por USB y, cada
// minuto, al servicio Fenocam del servidor del laboratorio (entre barridos, nunca durante una medicion).
#include <Wire.h>

#include "Config.h"
#include "Medicion.h"
#include "Pantalla.h"
#include "Red.h"

static Lectura lect[Config::NUM_SENSORES];
static uint32_t barrido = 0, tUltimo = 0, tPagina = 0, tRefresco = 0;
static uint8_t pagina = 0;
static bool pausado = false, modoTabla = false;

static void escanearI2C() {
  Serial.print("# I2C:");
  uint8_t n = 0;
  for (uint8_t a = 0x08; a <= 0x77; a++) {
    Wire.beginTransmission(a);
    if (Wire.endTransmission() == 0) { Serial.printf(" 0x%02X", a); n++; }
    delay(1);
  }
  Serial.println(n ? "" : " ningun dispositivo");
}

static void diagnostico() {
  for (uint8_t a : {0x3C, 0x3D, 0x48}) {
    delay(1);
    Wire.beginTransmission(a);
    const uint8_t r = Wire.endTransmission();
    Serial.printf("# 0x%02X -> %u %s\n", a, r, r == 0 ? "(responde)" : r == 2 ? "(sin ACK)" : "(error de bus)");
  }
  Serial.printf("# ADS: %lu reintentos, %lu errores\n", (unsigned long)adsReintentos(), (unsigned long)adsErrores());
  Serial.printf("# OLED: %lu envios fallidos, %lu reinicios\n", (unsigned long)pantallaErrores(), (unsigned long)pantallaReinicios());
}

// Diagnostico 'x': linea de tiempo del bus durante 60 ms tras iniciar una conversion en C2, C0, C1 y C0.
// + = responde y la conversion termino, b = responde y aun convierte, digito = error de endTransmission, r = fallo al leer
static void lineaTiempoBus() {
  for (uint8_t c : {2, 0, 1, 0}) {
    seleccionarCanal(c);
    delay(30);
    Wire.beginTransmission(Config::ADS_ADDR);
    Wire.write(0x01); Wire.write(0xC3); Wire.write(0x83);
    const uint8_t w = Wire.endTransmission();
    const uint32_t t0 = micros();
    char linea[70]; uint8_t n = 0;
    while (n < 60) {
      while (micros() - t0 < (uint32_t)n * 1000) {}
      Wire.beginTransmission(Config::ADS_ADDR);
      Wire.write(0x01);
      const uint8_t e = Wire.endTransmission();
      char ch;
      if (e) ch = '0' + e;
      else if (Wire.requestFrom(Config::ADS_ADDR, (uint8_t)2) != 2) ch = 'r';
      else { uint16_t v = Wire.read() << 8; v |= Wire.read(); ch = (v & 0x8000) ? '+' : 'b'; }
      while (Wire.available()) Wire.read();
      linea[n++] = ch;
    }
    linea[n] = 0;
    Serial.printf("# C%u (inicio %u) %s\n", c, w, linea);
  }
}

// 'r': captura cruda de S1 a 250 SPS, 430 muestras (~1,7 s), partiendo desde S16
static uint8_t sensorCaptura = 0;
static void capturar() {
  static int16_t buf[430];
  uint32_t dur = 0;
  const uint16_t n = capturaCruda(sensorCaptura, buf, 430, dur);
  Serial.printf("# captura S%u: %u muestras en %lu us (mV)\n", sensorCaptura + 1, n, (unsigned long)dur);
  for (uint16_t i = 0; i < n; i++) Serial.printf("%.2f%c", buf[i] * voltsPorCuenta() * 1000.0f, (i % 20 == 19) ? '\n' : ' ');
  Serial.println("\n# fin captura");
}

static void ayuda() {
  Serial.println(F("# Comandos: c = CSV (por defecto) | t = tabla con ruido (desv. est.) | p = pausa/sigue"));
  Serial.println(F("#   con Enter: red | redes | potencia <dBm> | canales 1-4,7 | ssid <nombre> | clave <contrasena> | servidor <url> | token <token> | olvidar"));
  Serial.println(F("#           i = escanear I2C | d = diagnostico | x = linea de tiempo del bus | m = medir una vez | h = ayuda"));
}

static void encabezadoCSV() {
  Serial.print("t_ms");
  for (uint8_t s = 1; s <= Config::NUM_SENSORES; s++) Serial.printf(",S%u_mV", s);
  Serial.println();
}

static void imprimir() {
  if (modoTabla) {
    Serial.printf("# barrido %lu (t=%lu ms)\n", (unsigned long)barrido, (unsigned long)millis());
    for (uint8_t s = 0; s < Config::NUM_SENSORES; s++) {
      if (!canalActivo(s))
        Serial.printf("  S%-2u   inactivo\n", s + 1);
      else if (lect[s].presente)
        Serial.printf("  S%-2u  %7.1f mV   ruido %5.2f mV (desv. est.)\n", s + 1, lect[s].volts * 1000, lect[s].ruido_mv);
      else
        Serial.printf("  S%-2u   sin sensor (%.1f mV)\n", s + 1, lect[s].volts * 1000);
    }
    return;
  }
  Serial.print(millis());
  for (uint8_t s = 0; s < Config::NUM_SENSORES; s++) {
    Serial.print(',');
    if (lect[s].presente) Serial.print(lect[s].volts * 1000, 1);  // vacio = sin sensor
  }
  Serial.println();
}

static uint16_t mascaraActiva() {
  uint16_t m = 0;
  for (uint8_t s = 0; s < Config::NUM_SENSORES; s++) if (canalActivo(s)) m |= 1 << s;
  return m;
}

static void barrer() {
  digitalWrite(Config::PIN_LED, LOW);
  medirTodos(lect, mascaraActiva());
  digitalWrite(Config::PIN_LED, HIGH);
  barrido++;
  redAgregarBarrido(lect);
  imprimir();
  pantallaLecturas(lect, barrido, pagina, redEstadoCorto());
}

static void comandoLetra(char c) {
  switch (c) {
    case 'c': modoTabla = false; encabezadoCSV(); break;
    case 't': modoTabla = true; break;
    case 'p': pausado = !pausado; Serial.println(pausado ? "# pausa" : "# sigue"); break;
    case 'i': escanearI2C(); break;
    case 'm': barrer(); break;
    case 'd': diagnostico(); break;
    case 'x': lineaTiempoBus(); break;
    case 'r': capturar(); break;
    case 'h': case '?': ayuda(); break;
    default: break;
  }
}

// Comandos por USB: una letra (sin Enter) o una linea con Enter (ssid, clave, servidor, token, canales, red, olvidar).
static void comandos() {
  static String linea;
  static uint32_t tUltimo = 0;
  while (Serial.available()) {
    const char c = Serial.read();
    tUltimo = millis();
    if (c == '\r' || c == '\n') {
      linea.trim();
      if (linea.length() == 1) comandoLetra(linea[0]);
      else if (linea.length() > 1 && !redComando(linea)) Serial.printf("@error comando desconocido: %s\n", linea.c_str());
      linea = "";
    } else if (linea.length() < 120) {
      linea += c;
    }
  }
  // una sola letra sin Enter: se ejecuta tras 300 ms
  if (linea.length() == 1 && millis() - tUltimo > 300) {
    comandoLetra(linea[0]);
    linea = "";
  }
}

void setup() {
  pinMode(Config::PIN_LED, OUTPUT);
  digitalWrite(Config::PIN_LED, HIGH);
  Serial.begin(115200);
  uint32_t t0 = millis();
  while (!Serial && millis() - t0 < 3000) delay(10);  // espera breve al monitor USB, sin bloquear

  Wire.begin(Config::PIN_SDA, Config::PIN_SCL, Config::I2C_HZ);
  Wire.setTimeOut(20);
  const bool oled = pantallaBegin();
  pantallaMensaje("CSMS HUB", "iniciando...");
  redBegin();

  Serial.printf("\n# CSMS Hub v%s - 16 sensores capacitivos\n", Config::VERSION);
  escanearI2C();
  Serial.printf("# OLED: %s\n", oled ? "ok" : "no encontrada (0x3C/0x3D)");

  // Si el ADS no responde, el lado analogico no tiene energia (o falta el modulo):
  // S0-S3 quedan en bajo y se reintenta cada 2 s.
  while (!medicionBegin()) {
    Serial.println(F("# ADS1115 no responde en 0x48: revisa el adaptador de 9 V (con solo USB no hay 3V3_A)"));
    pantallaMensaje("SIN ADS1115", "Conecta 9V o", "revisa 0x48");
    for (uint8_t i = 0; i < 20; i++) { delay(100); comandos(); }
  }
  Serial.println(F("# ADS1115: ok (0x48, +-4.096 V, 2 conversiones de 8 SPS por canal, sin trafico I2C mientras convierte)"));
  ayuda();
  encabezadoCSV();
  tPagina = millis();
}

void loop() {
  comandos();
  const uint32_t ahora = millis();
  if (!pausado && ahora - tUltimo >= Config::PERIODO_MS) {
    tUltimo = ahora;
    barrer();
  }
  redTick();  // cierra minutos y envia, siempre fuera de un barrido
  if (ahora - tRefresco >= 60000) {  // reinicializa la OLED por si perdio su configuracion
    tRefresco = ahora;
    pantallaRefrescar();
  }
  if (ahora - tPagina >= Config::PAGINA_MS) {
    tPagina = ahora;
    pagina ^= 1;
    if (barrido) pantallaLecturas(lect, barrido, pagina, redEstadoCorto());
  }
}
