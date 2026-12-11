// SPDX-FileCopyrightText: 2026 Nicolás Müller, PGR Lab (Universidad Andrés Bello)
// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include "Medicion.h"

bool pantallaBegin();  // true si encontro la OLED en 0x3C o 0x3D
void pantallaMensaje(const char *l1, const char *l2 = nullptr, const char *l3 = nullptr);
uint32_t pantallaErrores();     // envios a la OLED que fallaron
uint32_t pantallaReinicios();   // veces que se reinicio la OLED
void pantallaRefrescar();       // reinicializa la OLED
void pantallaLecturas(const Lectura l[Config::NUM_SENSORES], uint32_t barrido, uint8_t pagina, const char *red = "");
