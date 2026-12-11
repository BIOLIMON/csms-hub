// SPDX-FileCopyrightText: 2026 Nicolás Müller, PGR Lab (Universidad Andrés Bello)
// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <Arduino.h>

// CSMS Hub v1 - configuracion. Pines segun el layout de KiCad (hub_7x9).
namespace Config {
// Bus I2C compartido por el ADS1115 y la OLED
constexpr uint8_t PIN_SDA = 4;
constexpr uint8_t PIN_SCL = 3;
constexpr uint32_t I2C_HZ = 100000;  // 100 kHz: de sobra para esto y con menos flancos

// Selectores del CD74HC4067 (EN va fijo a GND en la placa)
constexpr uint8_t PIN_S[4] = {5, 6, 7, 10};  // S0, S1, S2, S3

// LED azul del Super Mini (activo en bajo)
constexpr uint8_t PIN_LED = 8;

// ADS1115
constexpr uint8_t ADS_ADDR = 0x48;  // ADDR a GND

// Sensores: SENSOR_A_CANAL[n] = canal Cx del mux para el sensor S(n+1).
// En la placa S1 va a C0 ... S16 a C15. Si el modulo resulta numerado al reves,
// basta invertir esta tabla.
constexpr uint8_t NUM_SENSORES = 16;
constexpr uint8_t SENSOR_A_CANAL[NUM_SENSORES] = {0, 1, 2,  3,  4,  5,  6,  7,
                                                  8, 9, 10, 11, 12, 13, 14, 15};

// Medicion (ver Medicion.cpp: el trafico I2C durante la conversion arrastra la entrada)
constexpr uint16_t ESPERA_MUX_MS = 80;   // tras cambiar de canal, en silencio (la entrada se asienta)
constexpr uint8_t CONVERSIONES = 2;      // conversiones a 8 SPS por canal (~125 ms cada una)
constexpr uint16_t ESPERA_CONV_MS = 135; // 1/8 s + margen por el oscilador del ADS
constexpr uint32_t PERIODO_MS = 10000;   // un barrido (~5,6 s) cada 10 s
constexpr float UMBRAL_SIN_SENSOR_V = 0.10;  // bajo esto el canal se marca vacio

// Red y registro en el servidor del laboratorio (servicio Fenocam, /fenocam/api/suelo/ingest)
constexpr const char *VERSION = "1.1.0";
constexpr const char *URL_POR_DEFECTO = "http://servidor.local/fenocam/api/suelo/ingest";  // se cambia con "servidor <url>"
constexpr uint32_t MINUTO_MS = 60000;      // se promedian los barridos de cada minuto
constexpr uint16_t BUFER_MINUTOS = 1440;   // 24 h guardadas si el servidor no responde
constexpr uint8_t LOTE_MAX = 60;           // minutos por envio
constexpr uint16_t HTTP_TIMEOUT_MS = 4000;
constexpr uint32_t REINTENTO_MIN_MS = 10000, REINTENTO_MAX_MS = 300000;

// Pantalla
constexpr uint32_t PAGINA_MS = 3000;    // alterna S1-8 / S9-16
}  // namespace Config
