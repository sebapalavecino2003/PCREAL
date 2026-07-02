#include <WiFi.h>
#include <PubSubClient.h>
#include <DHT.h>
#include <ArduinoJson.h>

// --- Configuration ---
#define WIFI_SSID "your-ssid"
#define WIFI_PASSWORD "your-password"

#define MQTT_BROKER "192.168.1.100"
#define MQTT_PORT 1883
#define MQTT_USER "nodealert"
#define MQTT_PASSWORD "nodealert_secret"

#define NODE_NAME "Node-1"

// Pin definitions
#define DHTPIN 4
#define DHTTYPE DHT11
#define FLAME_PIN 5
#define GAS_PIN 34
#define BUZZER_PIN 23
#define TEMP_CRITICAL 50.0f
#define GAS_WARNING 3000
#define GAS_CRITICAL 4000

// Timing
const unsigned long PUBLISH_INTERVAL = 5000; // 5 seconds

// Globals
WiFiClient wifiClient;
PubSubClient mqttClient(wifiClient);
DHT dht(DHTPIN, DHTTYPE);

String nodeId;
unsigned long lastPublish = 0;
unsigned long lastReconnectAttempt = 0;
int reconnectDelay = 1000;

bool tempAlertActive = false;
bool gasAlertActive = false;
String gasAlertSeverity = "none";
bool flameAlertActive = false;

// Runtime threshold variables (overwritten by MQTT config)
float runtime_temp_critical = TEMP_CRITICAL;
int runtime_gas_warning = GAS_WARNING;
int runtime_gas_critical = GAS_CRITICAL;
bool runtime_buzzer_enabled = true;

void setup() {
    Serial.begin(115200);
    
    // Generate unique node ID from MAC address
    uint64_t chipId = ESP.getEfuseMac();
    nodeId = String((uint16_t)(chipId >> 32), HEX) + 
             String((uint32_t)chipId, HEX);
    
    pinMode(FLAME_PIN, INPUT);
    pinMode(GAS_PIN, INPUT);
    pinMode(BUZZER_PIN, OUTPUT);
    digitalWrite(BUZZER_PIN, LOW);  // Start with buzzer off
    
    dht.begin();
    mqttClient.setServer(MQTT_BROKER, MQTT_PORT);
    
    connectWiFi();
}

void loop() {
    if (WiFi.status() != WL_CONNECTED) {
        connectWiFi();
        return;
    }
    
    if (!mqttClient.connected()) {
        connectMQTT();
        delay(100);
        return;
    }
    
    mqttClient.loop();
    
    checkAlerts();  // Evaluate thresholds every iteration, outside 5s timer
    
    unsigned long now = millis();
    if (now - lastPublish >= PUBLISH_INTERVAL) {
        lastPublish = now;
        publishTelemetry();
    }
}

void connectWiFi() {
    Serial.print("Connecting to WiFi");
    WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
    
    int attempts = 0;
    while (WiFi.status() != WL_CONNECTED && attempts < 40) {
        delay(500);
        Serial.print(".");
        attempts++;
    }
    
    if (WiFi.status() == WL_CONNECTED) {
        Serial.println("\nWiFi connected");
        Serial.print("IP: ");
        Serial.println(WiFi.localIP());
    } else {
        Serial.println("\nWiFi failed, will retry");
    }
}

void connectMQTT() {
    String clientId = "NodeAlert-" + nodeId;
    mqttClient.setCallback(mqttCallback);
    
    if (mqttClient.connect(clientId.c_str(), MQTT_USER, MQTT_PASSWORD)) {
        Serial.println("MQTT connected");
        reconnectDelay = 1000;
        
        // Announce node info
        String topic = "nodealert/nodes/" + nodeId + "/status";
        mqttClient.publish(topic.c_str(), "online");

        // Subscribe to config topic
        String configTopic = "nodealert/nodes/" + nodeId + "/config";
        mqttClient.subscribe(configTopic.c_str());
        Serial.print("Subscribed to: ");
        Serial.println(configTopic);
    } else {
        Serial.print("MQTT failed, rc=");
        Serial.println(mqttClient.state());
        
        // Exponential backoff
        reconnectDelay = min(reconnectDelay * 2, 60000);
        delay(reconnectDelay);
    }
}

void mqttCallback(char* topic, byte* payload, unsigned int length) {
    String topicStr = String(topic);

    if (topicStr.indexOf("/config") > 0) {
        StaticJsonDocument<256> doc;
        DeserializationError error = deserializeJson(doc, payload, length);
        if (error) {
            Serial.print("Config parse failed: ");
            Serial.println(error.c_str());
            return;
        }

        if (doc.containsKey("temperature_critical")) {
            runtime_temp_critical = doc["temperature_critical"];
        }
        if (doc.containsKey("gas_warning")) {
            runtime_gas_warning = doc["gas_warning"];
        }
        if (doc.containsKey("gas_critical")) {
            runtime_gas_critical = doc["gas_critical"];
        }
        if (doc.containsKey("buzzer_enabled")) {
            runtime_buzzer_enabled = doc["buzzer_enabled"];
        }

        Serial.println("Config updated from MQTT");
    }
}

void publishTelemetry() {
    // Read sensors (skip failed sensors)
    float temperature = dht.readTemperature();
    float humidity = dht.readHumidity();
    
    if (isnan(temperature)) temperature = -1;
    if (isnan(humidity)) humidity = -1;
    
    int flame = digitalRead(FLAME_PIN); // LOW = fire detected
    int gas = analogRead(GAS_PIN);
    
    // Build JSON payload
    StaticJsonDocument<256> doc;
    doc["temperature"] = temperature;
    doc["humidity"] = humidity;
    doc["gas"] = gas;
    doc["flame"] = (flame == LOW) ? 1 : 0;
    
    char buffer[256];
    size_t n = serializeJson(doc, buffer);
    
    String topic = "nodealert/nodes/" + nodeId + "/telemetry";
    
    if (mqttClient.publish(topic.c_str(), buffer, n)) {
        Serial.print("Published: ");
        Serial.println(buffer);
    } else {
        Serial.println("Publish failed");
    }
}

void checkAlerts() {
    // Read sensors (same as publishTelemetry)
    float temperature = dht.readTemperature();
    if (isnan(temperature)) temperature = -1;
    int flame = digitalRead(FLAME_PIN);
    int gas = analogRead(GAS_PIN);

    // Temperature: critical only (>50C)
    bool tempExceeded = (temperature > runtime_temp_critical);
    if (tempExceeded && !tempAlertActive) {
        tempAlertActive = true;
        publishAlert("temperature", "critical", temperature, "Temperatura critica");
    } else if (!tempExceeded && tempAlertActive) {
        tempAlertActive = false;
        publishAlert("temperature", "resolved", temperature, "Temperatura normalizada");
    }

    // Gas: two thresholds (warning >3000, critical >4000)
    bool gasWarning = (gas > runtime_gas_warning);
    bool gasCritical = (gas > runtime_gas_critical);
    String newSeverity = "none";
    if (gasCritical) {
        newSeverity = "critical";
    } else if (gasWarning) {
        newSeverity = "warning";
    }
    if (newSeverity != gasAlertSeverity) {
        gasAlertSeverity = newSeverity;
        if (newSeverity == "none") {
            gasAlertActive = false;
            publishAlert("gas", "resolved", gas, "Gas normalizado");
        } else {
            gasAlertActive = true;
            if (newSeverity == "critical") {
                publishAlert("gas", "critical", gas, "Gas critico");
            } else {
                publishAlert("gas", "warning", gas, "Gas elevado");
            }
        }
    }

    // Flame: digital LOW = detected
    bool flameDetected = (flame == LOW);
    if (flameDetected && !flameAlertActive) {
        flameAlertActive = true;
        publishAlert("flame", "critical", 1, "Llama detectada");
    } else if (!flameDetected && flameAlertActive) {
        flameAlertActive = false;
        publishAlert("flame", "resolved", 0, "Llama extinguida");
    }

    // Buzzer: ON if ANY alert active and buzzer enabled
    if ((tempAlertActive || gasAlertActive || flameAlertActive) && runtime_buzzer_enabled) {
        digitalWrite(BUZZER_PIN, HIGH);
    } else {
        digitalWrite(BUZZER_PIN, LOW);
    }
}

void publishAlert(const char* type, const char* severity, float value, const char* message) {
    StaticJsonDocument<256> doc;
    doc["alert_type"] = type;
    doc["severity"] = severity;
    doc["value"] = value;
    doc["message"] = message;

    char buffer[256];
    size_t n = serializeJson(doc, buffer);

    String topic = "nodealert/nodes/" + nodeId + "/alerts";
    if (mqttClient.publish(topic.c_str(), buffer, n)) {
        Serial.print("Alert published: ");
        Serial.println(buffer);
    } else {
        Serial.println("Alert publish failed");
    }
}
