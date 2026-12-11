// SPDX-FileCopyrightText: 2026 Nicolás Müller, PGR Lab (Universidad Andrés Bello)
// SPDX-License-Identifier: GPL-3.0-or-later
#include "Medicion.h"

#include <Wire.h>

// ADS1115 manejado directo por registros (sin libreria).
namespace {
constexpr uint8_t REG_CONV = 0x00, REG_CFG = 0x01;
// OS=1 (inicia) | MUX=AIN0/GND | PGA=+-4.096 V | modo unico | 128 SPS | comparador apagado (ALRT en alta impedancia)
constexpr uint16_t CFG_A0 = 0x8000 | 0x4000 | 0x0200 | 0x0100 | 0x0080 | 0x0003;
// Variantes: unica a 8 SPS (DR=000), continua a 250 SPS (DR=101) y reposo (unica sin iniciar)
constexpr uint16_t CFG_LENTO = CFG_A0 & ~0x00E0;
constexpr uint16_t CFG_CONTINUO = (CFG_A0 & ~0x8000 & ~0x0100 & ~0x00E0) | 0x00A0;
constexpr uint16_t CFG_REPOSO = CFG_A0 & ~0x8000;
constexpr float VOLTS_POR_CUENTA = 4.096f / 32768.0f;

bool adsOk = false;
uint32_t erroresAds = 0, reintentosAds = 0;

bool escribir(uint8_t reg, uint16_t v) {
  Wire.beginTransmission(Config::ADS_ADDR);
  Wire.write(reg);
  Wire.write(v >> 8);
  Wire.write(v & 0xFF);
  return Wire.endTransmission() == 0;
}

bool leer(uint8_t reg, uint16_t &v) {
  Wire.beginTransmission(Config::ADS_ADDR);
  Wire.write(reg);
  if (Wire.endTransmission() != 0) return false;
  if (Wire.requestFrom(Config::ADS_ADDR, (uint8_t)2) != 2) return false;
  v = (uint16_t)(Wire.read() << 8);
  v |= (uint16_t)Wire.read();
  return true;
}

// Conversion unica a 8 SPS. Sin consultar el bus mientras convierte.
bool convertirLento(int16_t &raw) {
  for (uint8_t intento = 0; intento < 2; intento++) {
    if (escribir(REG_CFG, CFG_LENTO)) {
      delay(Config::ESPERA_CONV_MS);
      uint16_t cfg, conv;
      for (uint8_t extra = 0; extra < 3; extra++) {  // por si el oscilador del ADS va lento
        if (!leer(REG_CFG, cfg)) break;
        if (cfg & 0x8000) {
          if (!leer(REG_CONV, conv)) break;
          raw = (int16_t)conv;
          return true;
        }
        delay(10);
      }
    }
    reintentosAds++;
    delay(5);
  }
  erroresAds++;
  return false;
}
}  // namespace

// Captura cruda en modo continuo a 250 SPS (una lectura cada 4 ms), partiendo desde otro canal.
// Ojo: consultar tan seguido arrastra la entrada ~130 mV; sirve para ver forma y ruido, no el valor.
uint16_t capturaCruda(uint8_t sensor, int16_t *buf, uint16_t n, uint32_t &duracion_us) {
  if (!adsOk || sensor >= Config::NUM_SENSORES) return 0;
  seleccionarCanal(Config::SENSOR_A_CANAL[(sensor + 15) % Config::NUM_SENSORES]);  // canal previo
  escribir(REG_CFG, CFG_CONTINUO);
  delay(100);
  seleccionarCanal(Config::SENSOR_A_CANAL[sensor]);
  const uint32_t t0 = micros();
  uint16_t k = 0;
  while (k < n) {
    const uint32_t objetivo = t0 + (uint32_t)k * 4000;
    while ((int32_t)(micros() - objetivo) < 0) {}
    uint16_t v;
    if (!leer(REG_CONV, v)) break;
    buf[k++] = (int16_t)v;
  }
  duracion_us = micros() - t0;
  escribir(REG_CFG, CFG_REPOSO);
  return k;
}

float voltsPorCuenta() { return VOLTS_POR_CUENTA; }

uint32_t adsErrores() { return erroresAds; }

uint32_t adsReintentos() { return reintentosAds; }
bool adsPresente() { return adsOk; }

void seleccionarCanal(uint8_t canal) {
  for (uint8_t b = 0; b < 4; b++) digitalWrite(Config::PIN_S[b], (canal >> b) & 1);
}

bool medicionBegin() {
  for (uint8_t b = 0; b < 4; b++) {
    pinMode(Config::PIN_S[b], OUTPUT);
    digitalWrite(Config::PIN_S[b], LOW);  // en bajo hasta confirmar que el lado analogico tiene energia
  }
  uint16_t cfg;
  adsOk = leer(REG_CFG, cfg);
  return adsOk;
}

// Medicion por canal: la salida del sensor tiene alta impedancia y el trafico I2C mientras
// el ADS convierte la arrastra hacia abajo (~130 mV si se consulta cada 4 ms). Por eso:
// se elige el canal, se espera en silencio, se inicia una conversion lenta (8 SPS: el ADS
// promedia ~125 ms por dentro), se espera en silencio y se lee una sola vez.
Lectura medirSensor(uint8_t sensor) {
  Lectura l;
  if (!adsOk || sensor >= Config::NUM_SENSORES) return l;
  seleccionarCanal(Config::SENSOR_A_CANAL[sensor]);
  delay(Config::ESPERA_MUX_MS);

  int16_t m[Config::CONVERSIONES];
  uint8_t k = 0;
  for (uint8_t i = 0; i < Config::CONVERSIONES; i++) {
    int16_t raw;
    if (convertirLento(raw)) m[k++] = raw;
  }
  if (k == 0) return l;
  double media = 0;
  for (uint8_t i = 0; i < k; i++) media += m[i];
  media /= k;
  double var = 0;
  for (uint8_t i = 0; i < k; i++) var += (m[i] - media) * (m[i] - media);
  var = (k > 1) ? var / (k - 1) : 0;
  l.volts = media * VOLTS_POR_CUENTA;
  l.ruido_mv = (k > 1) ? sqrt(var) * VOLTS_POR_CUENTA * 1000.0 : NAN;
  l.presente = l.volts > Config::UMBRAL_SIN_SENSOR_V;
  return l;
}

void medirTodos(Lectura out[Config::NUM_SENSORES], uint16_t mascara) {
  for (uint8_t s = 0; s < Config::NUM_SENSORES; s++)
    out[s] = (mascara & (1 << s)) ? medirSensor(s) : Lectura();  // canal inactivo: no se mide
  escribir(REG_CFG, CFG_REPOSO);  // apaga el ADS entre barridos
  seleccionarCanal(0);
}
