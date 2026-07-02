#include <WiFi.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>
#include <DHT.h>

#define DHTPIN      4
#define DHTTYPE     DHT11
#define MQ2_PIN     34
#define FLAME_PIN   32
#define BUZZER_PIN  26
#define N 5
#define INTERVALO_MS 10000

DHT dht(DHTPIN, DHTTYPE);

float buffer1[N];
float buffer2[N];
float buffer3[N];
int indice = 0;

float temperature = 0;
float humidity = 0;
int gasValue = 0;
int flame = 4095;

const char* WIFI_SSID = "Karen";
const char* WIFI_PASS = "53271646";
const char* MQTT_BROKER = "192.168.0.195";
const int MQTT_PORT = 1883;
const char* MQTT_USER = "nodealert_esp32";
const char* MQTT_PASSWORD = "test_password";
const char* DEVICE_ID = "nodealert-03";
const float TEMP_ADVERTENCIA = 40.0;
const float TEMP_PELIGRO    = 50.0;
const int GAS_ADVERTENCIA = 1000;
const int GAS_PELIGRO    = 2000;
const int FLAME_ADVERTENCIA = 2000;
const int FLAME_PELIGRO     = 500;

WiFiClient espClient;
PubSubClient client(espClient);

const String TOPIC_TELEMETRY = "nodealert/" + String(DEVICE_ID) + "/telemetry";
const String TOPIC_EVENTS    = "nodealert/" + String(DEVICE_ID) + "/events";

void logInfo(String msg) {
  Serial.print("[INFO] "); Serial.println(msg);
}

float calcularMedia(float* buffer) {
  float suma = 0;
  for (int i = 0; i < N; i++) suma += buffer[i];
  return suma / N;
}

void connectWiFi() {
  logInfo("Conectando a WiFi...");
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  int attempts = 0;
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
    if (++attempts > 60) { ESP.restart(); }
  }
  Serial.println();
  logInfo("WiFi conectado. IP: " + WiFi.localIP().toString());
}

void reconnectMQTT() {
  while (!client.connected()) {
    logInfo("Conectando MQTT...");
    if (client.connect(DEVICE_ID, MQTT_USER, MQTT_PASSWORD)) {
      logInfo("MQTT conectado");
    } else {
      logError("Fallo MQTT: " + String(client.state()));
      delay(5000);
    }
  }
}

void logError(String msg) {
  Serial.print("[ERROR] "); Serial.println(msg);
}

void publishEvent(String eventType, String severity, String message) {
  StaticJsonDocument<256> doc;
  doc["device_id"] = DEVICE_ID;
  doc["event_type"] = eventType;
  doc["severity"] = severity;
  doc["message"] = message;
  char buffer[256];
  serializeJson(doc, buffer);
  client.publish(TOPIC_EVENTS.c_str(), buffer, true);
}

void publishTelemetry() {
  float t = dht.readTemperature();
  float h = dht.readHumidity();
  if (!isnan(t) && !isnan(h)) { temperature = t; humidity = h; }
  gasValue = analogRead(MQ2_PIN);
  flame = analogRead(FLAME_PIN);

  buffer1[indice] = temperature;
  buffer2[indice] = humidity;
  buffer3[indice] = gasValue;
  indice = (indice + 1) % N;

  float tempFilt = calcularMedia(buffer1);
  float humFilt  = calcularMedia(buffer2);
  float gasFilt  = calcularMedia(buffer3);

  const char* tempStatus;
  const char* gasStatus;
  const char* flameStatus;

  if (tempFilt < TEMP_ADVERTENCIA)      tempStatus = " Óptima";
  else if (tempFilt < TEMP_PELIGRO)     tempStatus = "Advertencia";
  else                                  tempStatus = "Peligro";

  if (gasFilt < GAS_ADVERTENCIA)        gasStatus = "Óptima";
  else if (gasFilt < GAS_PELIGRO)       gasStatus = "Advertencia";
  else                                  gasStatus = "Peligro";

  if (flame >= FLAME_ADVERTENCIA)       flameStatus = "Óptima";
  else if (flame >= FLAME_PELIGRO)      flameStatus = "Advertencia";
  else                                  flameStatus = "Peligro";

  StaticJsonDocument<512> doc;
  doc["device_id"]    = DEVICE_ID;
  doc["temperature"]  = tempFilt;
  doc["humidity"]     = humFilt;
  doc["gas_ppm"]      = gasFilt;
  doc["flame"]        = flame;
  doc["temp_status"]  = tempStatus;
  doc["gas_status"]   = gasStatus;
  doc["flame_status"] = flameStatus;

  logInfo("Temp: " + String(tempFilt) + "°C [" + tempStatus + "] | Hum: " + String(humFilt) + "% | Gas: " + String(gasFilt) + "ppm [" + gasStatus + "] | Flame: " + String(flame) + " [" + flameStatus + "]");

  char jsonBuffer[512];
  serializeJson(doc, jsonBuffer);
  client.publish(TOPIC_TELEMETRY.c_str(), jsonBuffer, true);

  if (flame < FLAME_PELIGRO)          publishEvent("flame_critical", "critical", "Llama detectada");
  else if (flame < FLAME_ADVERTENCIA)   publishEvent("flame_warning", "medium", "Posible llama");
  if (gasFilt >= GAS_PELIGRO)     publishEvent("gas_critical", "high", "Nivel de gas peligroso");
  else if (gasFilt >= GAS_ADVERTENCIA) publishEvent("gas_warning", "medium", "Nivel de gas elevado");
  if (tempFilt >= TEMP_PELIGRO)   publishEvent("temp_critical", "high", "Temperatura peligrosa");
  else if (tempFilt >= TEMP_ADVERTENCIA) publishEvent("temp_warning", "medium", "Temperatura elevada");

  if (flame < FLAME_PELIGRO || gasFilt >= GAS_PELIGRO || tempFilt >= TEMP_PELIGRO) {
    tone(BUZZER_PIN, 2500);
    delay(500);
    noTone(BUZZER_PIN);
  }
}

void callback(char* topic, byte* payload, unsigned int length) {
  String msg;
  for (unsigned int i = 0; i < length; i++) msg += (char)payload[i];
  logInfo("Comando recibido: " + msg);

  if (msg == "REBOOT") ESP.restart();
  else if (msg == "BUZZER_ON") { tone(BUZZER_PIN, 2500); }
  else if (msg == "BUZZER_OFF") { noTone(BUZZER_PIN); }
  else if (msg == "AUTO") { /* no-op, handled server-side */ }
}

void setup() {
  Serial.begin(115200);
  delay(1000);
  Serial.println("NodeAlert ESP32 iniciando...");

  pinMode(FLAME_PIN, INPUT);
  pinMode(BUZZER_PIN, OUTPUT);
  dht.begin();

  for (int i = 0; i < N; i++) {
    buffer1[i] = dht.readTemperature();
    buffer2[i] = dht.readHumidity();
    buffer3[i] = analogRead(MQ2_PIN);
    delay(50);
  }

  connectWiFi();
  client.setServer(MQTT_BROKER, MQTT_PORT);
  client.setCallback(callback);
  reconnectMQTT();
  client.subscribe((String("nodealert/") + String(DEVICE_ID) + "/commands").c_str());
}

unsigned long lastPublish = 0;

void loop() {
  if (!client.connected()) reconnectMQTT();
  client.loop();

  unsigned long now = millis();
  if (now - lastPublish >= INTERVALO_MS) {
    publishTelemetry();
    lastPublish = now;
  }
}
