// SPDX-FileCopyrightText: 2026 Nicolás Müller, PGR Lab (Universidad Andrés Bello)
// SPDX-License-Identifier: GPL-3.0-or-later
#include "Red.h"

#include <HTTPClient.h>
#include <Preferences.h>
#include <WiFi.h>

namespace {
struct Registro {
  uint32_t t_ms;                        // millis() al cerrar el minuto
  uint8_t n;                            // barridos promediados
  uint16_t mv10[Config::NUM_SENSORES];  // mV x 10; 0xFFFF = sin dato
};
constexpr uint16_t SIN_DATO = 0xFFFF;

Preferences prefs;
String ssid, clave, url, token;
uint16_t mascara = 0xFFFF;  // bit c = canal c+1 activo
uint8_t potencia = 34;      // en pasos de 0,25 dBm (34 = 8,5 dBm; 78 = 19,5 dBm)

Registro bufer[Config::BUFER_MINUTOS];
uint16_t inicio = 0, cuenta = 0;
uint32_t descartados = 0;

double suma[Config::NUM_SENSORES];
uint16_t nSuma[Config::NUM_SENSORES];
uint8_t barridosMinuto = 0;
uint32_t tMinuto = 0;

uint32_t tProximoEnvio = 0, espera = Config::REINTENTO_MIN_MS;
int ultimoCodigo = 0;
uint32_t tUltimoOk = 0;
bool algunOk = false;
String nombre;
volatile uint8_t motivoDesconexion = 0;
uint32_t tSinRed = 0;  // desde cuando no hay red (0 = conectado)  // ultimo motivo (codigos wifi_err_reason_t)

void cargar() {
  prefs.begin("csms", true);
  ssid = prefs.getString("ssid", "");
  clave = prefs.getString("clave", "");
  url = prefs.getString("url", Config::URL_POR_DEFECTO);
  token = prefs.getString("token", "");
  mascara = prefs.getUShort("canales", 0xFFFF);
  potencia = prefs.getUChar("potencia", 34);
  prefs.end();
}

void guardar(const char *k, const String &v) {
  prefs.begin("csms", false);
  prefs.putString(k, v);
  prefs.end();
}

const char *textoMotivo(uint8_t m) {
  switch (m) {
    case 0: return "ninguno";
    case 2: case 15: case 204: return "clave incorrecta o tiempo de autenticacion agotado";
    case 201: return "no se ve la red (fuera de alcance o solo 5 GHz)";
    case 202: return "autenticacion rechazada";
    case 203: return "asociacion rechazada";
    case 8: return "desconectado por el propio hub";
    default: return "otro";
  }
}

const char *textoSeguridad(wifi_auth_mode_t a) {
  switch (a) {
    case WIFI_AUTH_OPEN: return "abierta";
    case WIFI_AUTH_WEP: return "WEP";
    case WIFI_AUTH_WPA_PSK: return "WPA";
    case WIFI_AUTH_WPA2_PSK: return "WPA2";
    case WIFI_AUTH_WPA_WPA2_PSK: return "WPA/WPA2";
    case WIFI_AUTH_WPA2_ENTERPRISE: return "WPA2-Empresa (no soportada)";
    case WIFI_AUTH_WPA3_PSK: return "WPA3";
    case WIFI_AUTH_WPA2_WPA3_PSK: return "WPA2/WPA3";
    default: return "otra";
  }
}

void conectar() {
  WiFi.disconnect(true);
  if (ssid.isEmpty()) return;
  WiFi.mode(WIFI_STA);
  WiFi.setHostname(nombre.c_str());
  WiFi.setAutoReconnect(true);
  WiFi.begin(ssid.c_str(), clave.c_str());
  // El Super Mini tiene la antena desadaptada: a menudo conecta mejor con 8,5 dBm que a potencia
  // maxima, pero con poca senal puede hacer falta mas. Se ajusta con el comando "potencia".
  WiFi.setTxPower((wifi_power_t)potencia);
  WiFi.setSleep(true);  // modem sleep: la radio duerme entre balizas
}

void cerrarMinuto() {
  Registro r;
  r.t_ms = millis();
  r.n = barridosMinuto;
  for (uint8_t c = 0; c < Config::NUM_SENSORES; c++) {
    const double mv = nSuma[c] ? suma[c] / nSuma[c] : -1;
    r.mv10[c] = (mv >= 0 && mv < 6553) ? (uint16_t)lround(mv * 10) : SIN_DATO;
    suma[c] = 0;
    nSuma[c] = 0;
  }
  barridosMinuto = 0;
  bool alguno = false;
  for (uint8_t c = 0; c < Config::NUM_SENSORES; c++) alguno |= r.mv10[c] != SIN_DATO;
  if (!alguno) return;  // minuto sin ningun canal con dato: no se guarda ni se envia
  if (cuenta == Config::BUFER_MINUTOS) {  // lleno: se pierde el mas antiguo
    inicio = (inicio + 1) % Config::BUFER_MINUTOS;
    cuenta--;
    descartados++;
  }
  bufer[(inicio + cuenta) % Config::BUFER_MINUTOS] = r;
  cuenta++;
}

void enviar() {
  const uint8_t lote = cuenta < Config::LOTE_MAX ? cuenta : Config::LOTE_MAX;
  const uint32_t ahora = millis();
  String body;
  body.reserve(256 + lote * 140);
  body += "{\"device\":\"";
  body += nombre;
  body += "\",\"version\":\"";
  body += Config::VERSION;
  body += "\",\"ip\":\"";
  body += WiFi.localIP().toString();
  body += "\",\"rssi\":";
  body += WiFi.RSSI();
  body += ",\"pending\":";
  body += cuenta;
  body += ",\"readings\":[";
  for (uint8_t i = 0; i < lote; i++) {
    const Registro &r = bufer[(inicio + i) % Config::BUFER_MINUTOS];
    if (i) body += ',';
    body += '[';
    body += (uint32_t)(ahora - r.t_ms);
    body += ',';
    body += r.n;
    body += ",[";
    for (uint8_t c = 0; c < Config::NUM_SENSORES; c++) {
      if (c) body += ',';
      if (r.mv10[c] == SIN_DATO) body += "null";
      else { body += r.mv10[c] / 10; body += '.'; body += r.mv10[c] % 10; }
    }
    body += "]]";
  }
  body += "]}";

  HTTPClient http;
  http.setTimeout(Config::HTTP_TIMEOUT_MS);
  http.setConnectTimeout(Config::HTTP_TIMEOUT_MS);
  if (!http.begin(url)) { ultimoCodigo = -100; return; }
  http.addHeader("Content-Type", "application/json");
  http.addHeader("X-CSMS-Token", token);
  ultimoCodigo = http.POST(body);
  http.end();
  if (ultimoCodigo == 200) {
    inicio = (inicio + lote) % Config::BUFER_MINUTOS;
    cuenta -= lote;
    tUltimoOk = millis();
    algunOk = true;
    espera = Config::REINTENTO_MIN_MS;
    tProximoEnvio = cuenta ? millis() + 500 : 0;  // si quedan, sigue pronto
  } else {
    tProximoEnvio = millis() + espera;
    espera = min(espera * 2, Config::REINTENTO_MAX_MS);
  }
}

// "1-4,7,9" -> mascara; "todos" -> 0xFFFF
bool parsearCanales(String s, uint16_t &m) {
  s.trim();
  if (s == "todos") { m = 0xFFFF; return true; }
  if (s == "ninguno") { m = 0; return true; }
  m = 0;
  int pos = 0;
  while (pos < (int)s.length()) {
    int coma = s.indexOf(',', pos);
    if (coma < 0) coma = s.length();
    String parte = s.substring(pos, coma);
    parte.trim();
    const int guion = parte.indexOf('-');
    const int a = parte.substring(0, guion < 0 ? parte.length() : guion).toInt();
    const int b = guion < 0 ? a : parte.substring(guion + 1).toInt();
    if (a < 1 || b > Config::NUM_SENSORES || a > b) return false;
    for (int c = a; c <= b; c++) m |= 1 << (c - 1);
    pos = coma + 1;
  }
  return m != 0;
}

String textoCanales() {
  if (mascara == 0xFFFF) return "1-16";
  if (mascara == 0) return "ninguno";
  String s;
  for (int c = 0; c < Config::NUM_SENSORES; c++) {
    if (!(mascara & (1 << c))) continue;
    int d = c;
    while (d + 1 < Config::NUM_SENSORES && (mascara & (1 << (d + 1)))) d++;
    if (s.length()) s += ',';
    s += String(c + 1);
    if (d > c) { s += '-'; s += String(d + 1); }
    c = d;
  }
  return s;
}

void imprimirEstado() {
  Serial.printf("# hub %s v%s | canales %s | potencia WiFi %.1f dBm\n", nombre.c_str(), Config::VERSION,
                textoCanales().c_str(), potencia / 4.0f);
  if (ssid.isEmpty()) Serial.println("# red: sin configurar (usa: ssid <nombre> y luego clave <contrasena>)");
  else if (WiFi.isConnected())
    Serial.printf("# red: conectado a \"%s\", IP %s, %d dBm\n", ssid.c_str(), WiFi.localIP().toString().c_str(), WiFi.RSSI());
  else Serial.printf("# red: conectando a \"%s\"... (ultimo motivo %u: %s)\n", ssid.c_str(), motivoDesconexion,
                     textoMotivo(motivoDesconexion));
  Serial.printf("# servidor: %s | token: %s\n", url.c_str(), token.isEmpty() ? "falta" : "configurado");
  Serial.printf("# envio: %u minutos pendientes, %lu descartados, ultimo codigo %d, ultimo ok %s\n", cuenta,
                (unsigned long)descartados, ultimoCodigo,
                algunOk ? (String((millis() - tUltimoOk) / 1000) + " s atras").c_str() : "nunca");
}
}  // namespace

void redBegin() {
  uint8_t mac[6];
  WiFi.macAddress(mac);
  char buf[24];
  snprintf(buf, sizeof buf, "csms-hub-%02x%02x", mac[4], mac[5]);
  nombre = buf;
  WiFi.onEvent([](WiFiEvent_t, WiFiEventInfo_t info) { motivoDesconexion = info.wifi_sta_disconnected.reason; },
               ARDUINO_EVENT_WIFI_STA_DISCONNECTED);
  cargar();
  tMinuto = millis();
  conectar();
}

bool canalActivo(uint8_t sensor) { return sensor < Config::NUM_SENSORES && (mascara & (1 << sensor)); }

void redAgregarBarrido(const Lectura l[Config::NUM_SENSORES]) {
  for (uint8_t c = 0; c < Config::NUM_SENSORES; c++) {
    if (!canalActivo(c) || !l[c].presente) continue;
    suma[c] += l[c].volts * 1000.0;
    nSuma[c]++;
  }
  barridosMinuto++;
}

void redTick() {
  // Vigilante: con senal debil la reconexion automatica del ESP32 puede quedarse pegada.
  // Si pasa mas de 1 minuto sin red, se rehace la conexion desde cero.
  if (!ssid.isEmpty()) {
    if (WiFi.isConnected()) tSinRed = 0;
    else if (!tSinRed) tSinRed = millis();
    else if (millis() - tSinRed > 60000) { conectar(); tSinRed = millis(); }
  }
  if (millis() - tMinuto >= Config::MINUTO_MS) {
    tMinuto += Config::MINUTO_MS;
    if (barridosMinuto) cerrarMinuto();
  }
  if (cuenta && !token.isEmpty() && WiFi.isConnected() &&
      (tProximoEnvio == 0 || (int32_t)(millis() - tProximoEnvio) >= 0))
    enviar();
}

const char *redEstadoCorto() {
  if (ssid.isEmpty()) return "sin red";
  if (!WiFi.isConnected()) return "conect.";
  if (token.isEmpty()) return "sin tok";
  if (ultimoCodigo == 200 || (!ultimoCodigo && !cuenta)) return "ok";
  return "error";
}

bool redComando(const String &linea) {
  String cmd = linea, arg;
  const int esp = linea.indexOf(' ');
  if (esp > 0) { cmd = linea.substring(0, esp); arg = linea.substring(esp + 1); }
  if (cmd == "ssid") {
    arg.trim();
    if (arg.isEmpty() || arg.length() > 32) { Serial.println("@error ssid de 1 a 32 caracteres"); return true; }
    ssid = arg;
    guardar("ssid", ssid);
    Serial.printf("@ok ssid \"%s\" guardado; ahora envia: clave <contrasena> (o clave - si la red es abierta)\n", ssid.c_str());
    return true;
  }
  if (cmd == "clave") {
    if (arg == "-") arg = "";
    if (arg.length() && (arg.length() < 8 || arg.length() > 63)) { Serial.println("@error clave de 8 a 63 caracteres"); return true; }
    clave = arg;
    guardar("clave", clave);
    Serial.println("@ok clave guardada (no se muestra); conectando");
    conectar();
    return true;
  }
  if (cmd == "servidor") {
    arg.trim();
    if (!arg.startsWith("http://") && !arg.startsWith("https://")) { Serial.println("@error la URL debe empezar con http://"); return true; }
    url = arg;
    guardar("url", url);
    Serial.printf("@ok servidor %s\n", url.c_str());
    return true;
  }
  if (cmd == "token") {
    arg.trim();
    if (arg.length() < 16 || arg.length() > 80) { Serial.println("@error token de 16 a 80 caracteres"); return true; }
    token = arg;
    guardar("token", token);
    tProximoEnvio = 0;
    espera = Config::REINTENTO_MIN_MS;
    Serial.println("@ok token guardado (no se muestra)");
    return true;
  }
  if (cmd == "canales") {
    uint16_t m;
    if (!parsearCanales(arg, m)) { Serial.println("@error formato: canales 1-4,7  o  canales todos  o  canales ninguno"); return true; }
    mascara = m;
    prefs.begin("csms", false);
    prefs.putUShort("canales", mascara);
    prefs.end();
    Serial.printf("@ok canales %s\n", textoCanales().c_str());
    return true;
  }
  if (cmd == "olvidar") {
    ssid = clave = "";
    guardar("ssid", "");
    guardar("clave", "");
    WiFi.disconnect(true);
    WiFi.mode(WIFI_OFF);
    Serial.println("@ok red olvidada; WiFi apagado");
    return true;
  }
  if (cmd == "potencia") {
    const float dbm = arg.toFloat();
    const float validas[] = {8.5, 11, 13, 15, 17, 18.5, 19, 19.5};
    bool ok = false;
    for (float v : validas) ok |= fabsf(v - dbm) < 0.01f;
    if (!ok) { Serial.println("@error potencia: 8.5, 11, 13, 15, 17, 18.5, 19 o 19.5 (dBm)"); return true; }
    potencia = (uint8_t)lroundf(dbm * 4);
    prefs.begin("csms", false);
    prefs.putUChar("potencia", potencia);
    prefs.end();
    Serial.printf("@ok potencia %.1f dBm; reconectando\n", potencia / 4.0f);
    conectar();
    return true;
  }
  if (cmd == "redes") {
    Serial.println("# buscando redes de 2,4 GHz...");
    WiFi.disconnect(false);  // un intento de conexion en curso hace fallar el escaneo
    delay(100);
    const int n = WiFi.scanNetworks(false, true);
    for (int i = 0; i < n && i < 25; i++)
      Serial.printf("# red %2d: %-32s %4d dBm  canal %2d  %s\n", i + 1, WiFi.SSID(i).c_str(), (int)WiFi.RSSI(i), (int)WiFi.channel(i),
                    textoSeguridad(WiFi.encryptionType(i)));
    if (n <= 0) Serial.println("# ninguna red encontrada");
    WiFi.scanDelete();
    conectar();
    Serial.println("@ok redes");
    return true;
  }
  if (cmd == "red" || cmd == "estado") {
    imprimirEstado();
    return true;
  }
  return false;
}
