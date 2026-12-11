// SPDX-FileCopyrightText: 2026 Nicolás Müller, PGR Lab (Universidad Andrés Bello)
// SPDX-License-Identifier: GPL-3.0-or-later
#include "Pantalla.h"

#include <U8g2lib.h>
#include <Wire.h>

// La OLED comparte el bus con el ADS. U8g2 por defecto llama Wire.setClock() en cada envio
// y no revisa si el envio fallo. Este callback usa el Wire ya iniciado tal cual, cuenta los
// errores y permite reiniciar la pantalla si deja de responder (p. ej. tras una descarga).
static U8G2_SSD1315_128X64_NONAME_F_HW_I2C oled(U8G2_R0, U8X8_PIN_NONE);
static bool oledOk = false;
static uint8_t oledAddr = 0;
static uint32_t erroresOled = 0, reiniciosOled = 0;
static uint8_t erroresSeguidos = 0;

extern "C" uint8_t byteCbBus(u8x8_t *u8x8, uint8_t msg, uint8_t arg_int, void *arg_ptr) {
  switch (msg) {
    case U8X8_MSG_BYTE_INIT:
    case U8X8_MSG_BYTE_SET_DC:
      break;  // el bus ya esta iniciado en setup()
    case U8X8_MSG_BYTE_START_TRANSFER:
      Wire.beginTransmission(u8x8_GetI2CAddress(u8x8) >> 1);
      break;
    case U8X8_MSG_BYTE_SEND:
      Wire.write((uint8_t *)arg_ptr, (int)arg_int);
      break;
    case U8X8_MSG_BYTE_END_TRANSFER:
      if (Wire.endTransmission() != 0) { erroresOled++; erroresSeguidos++; }
      break;
    default:
      return 0;
  }
  return 1;
}

static bool responde(uint8_t addr) {
  Wire.beginTransmission(addr);
  return Wire.endTransmission() == 0;
}

static bool iniciarOled() {
  oled.getU8x8()->byte_cb = byteCbBus;
  oled.setI2CAddress(oledAddr << 1);
  erroresSeguidos = 0;
  oled.begin();
  oled.setContrast(40);
  return erroresSeguidos == 0;
}

bool pantallaBegin() {
  for (uint8_t addr : {0x3C, 0x3D}) {
    delay(1);
    if (responde(addr)) {
      oledAddr = addr;
      oledOk = iniciarOled();
      return oledOk;
    }
  }
  return false;
}

uint32_t pantallaErrores() { return erroresOled; }
uint32_t pantallaReinicios() { return reiniciosOled; }

// Envia el cuadro; si hubo errores, reinicia la pantalla y lo reenvia una vez.
static void enviar() {
  erroresSeguidos = 0;
  oled.sendBuffer();
  if (erroresSeguidos == 0) return;
  delay(2);
  if (oledAddr && responde(oledAddr) && iniciarOled()) {
    reiniciosOled++;
    oled.sendBuffer();
  }
}

void pantallaRefrescar() {  // reinicializa el controlador sin borrar el cuadro (recupera la OLED si se "congelo")
  if (!oledOk) return;
  if (iniciarOled()) reiniciosOled++;
}

void pantallaMensaje(const char *l1, const char *l2, const char *l3) {
  if (!oledOk) return;
  oled.clearBuffer();
  oled.setFont(u8g2_font_7x13B_tf);
  oled.drawStr(0, 14, l1);
  oled.setFont(u8g2_font_6x10_tf);
  if (l2) oled.drawStr(0, 34, l2);
  if (l3) oled.drawStr(0, 50, l3);
  enviar();
}

void pantallaLecturas(const Lectura l[Config::NUM_SENSORES], uint32_t barrido, uint8_t pagina, const char *red) {
  if (!oledOk) return;
  char buf[24];
  oled.clearBuffer();
  oled.setFont(u8g2_font_5x8_tf);
  uint8_t presentes = 0;
  for (uint8_t i = 0; i < Config::NUM_SENSORES; i++) presentes += l[i].presente;
  snprintf(buf, sizeof buf, "%u/16 #%lu", presentes, (unsigned long)barrido);
  oled.drawStr(0, 7, buf);
  snprintf(buf, sizeof buf, "red:%s", red);
  oled.drawStr(128 - oled.getStrWidth(buf), 7, buf);
  oled.drawHLine(0, 10, 128);
  oled.setFont(u8g2_font_6x10_tf);
  const uint8_t base = pagina ? 8 : 0;
  for (uint8_t k = 0; k < 8; k++) {
    const uint8_t s = base + k;
    const uint8_t x = (k < 4) ? 0 : 66, y = 22 + (k % 4) * 12;
    if (l[s].presente) snprintf(buf, sizeof buf, "S%-2u %.3fV", s + 1, l[s].volts);
    else snprintf(buf, sizeof buf, "S%-2u   --", s + 1);
    oled.drawStr(x, y, buf);
  }
  enviar();
}
