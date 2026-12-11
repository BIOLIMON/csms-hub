// SPDX-FileCopyrightText: 2026 Nicolás Müller, PGR Lab (Universidad Andrés Bello)
// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <Arduino.h>
#include "Config.h"

struct Lectura {
  float volts = NAN;     // promedio de las conversiones
  float ruido_mv = NAN;  // desviacion estandar entre conversiones, en mV
  bool presente = false;
};

bool medicionBegin();                 // true si el ADS1115 responde
bool adsPresente();
uint32_t adsErrores();
uint32_t adsReintentos();            // conversiones que hubo que repetir               // conversiones que no terminaron a tiempo
void medirTodos(Lectura out[Config::NUM_SENSORES], uint16_t mascara = 0xFFFF);  // bit c = canal activo
Lectura medirSensor(uint8_t sensor);  // 0..15
void seleccionarCanal(uint8_t canal);  // canal Cx del mux
uint16_t capturaCruda(uint8_t sensor, int16_t *buf, uint16_t n, uint32_t &duracion_us);  // 860 SPS
float voltsPorCuenta();
