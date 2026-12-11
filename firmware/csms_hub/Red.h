// SPDX-FileCopyrightText: 2026 Nicolás Müller, PGR Lab (Universidad Andrés Bello)
// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <Arduino.h>

#include "Medicion.h"

// WiFi (modo estacion), promedio por minuto, bufer de 24 h y envio al servidor.
// Configuracion en NVS (Preferences "csms"): ssid, clave, url, token, canales.
void redBegin();
void redAgregarBarrido(const Lectura l[Config::NUM_SENSORES]);  // tras cada barrido
void redTick();             // entre barridos: cierra minutos y envia (nunca durante una medicion)
bool canalActivo(uint8_t sensor);
const char *redEstadoCorto();  // para la OLED
// Comandos por USB (devuelven false si la linea no es de red)
bool redComando(const String &linea);
