#include <ESP8266WiFi.h>

// Replace with your Wi-Fi credentials
const char* WIFI_SSID = "YOUR_WIFI_NAME";
const char* WIFI_PASSWORD = "YOUR_WIFI_PASSWORD";

WiFiServer server(80);

// Safe output pins for NodeMCU ESP8266
const uint8_t FAN_PINS[4] = {D1, D2, D5, D6};
bool fanState[4] = {false, false, false, false};

// Most relay boards are active LOW (LOW = ON).
const bool RELAY_ACTIVE_LOW = true;

void applyRelay(uint8_t pin, bool on) {
  if (RELAY_ACTIVE_LOW) {
    digitalWrite(pin, on ? LOW : HIGH);
  } else {
    digitalWrite(pin, on ? HIGH : LOW);
  }
}

void setFan(uint8_t zoneIndex, bool on) {
  if (zoneIndex >= 4) return;
  fanState[zoneIndex] = on;
  applyRelay(FAN_PINS[zoneIndex], on);
}

String getPathFromRequestLine(const String& requestLine) {
  int firstSpace = requestLine.indexOf(' ');
  if (firstSpace < 0) return "";

  int secondSpace = requestLine.indexOf(' ', firstSpace + 1);
  if (secondSpace < 0) return "";

  String path = requestLine.substring(firstSpace + 1, secondSpace);
  int queryPos = path.indexOf('?');
  if (queryPos >= 0) {
    path = path.substring(0, queryPos);
  }
  return path;
}

bool parseFanPath(const String& path, uint8_t& zoneIndexOut, bool& turnOnOut) {
  // Expected paths: /fan1_on, /fan1_off ... /fan4_on, /fan4_off
  if (!path.startsWith("/fan")) return false;
  if (path.length() < 8) return false;

  char zoneChar = path.charAt(4);
  if (zoneChar < '1' || zoneChar > '4') return false;

  int underscorePos = path.indexOf('_');
  if (underscorePos < 0) return false;

  String action = path.substring(underscorePos + 1);
  if (action == "on") {
    turnOnOut = true;
  } else if (action == "off") {
    turnOnOut = false;
  } else {
    return false;
  }

  zoneIndexOut = static_cast<uint8_t>(zoneChar - '1');
  return true;
}

void sendResponse(WiFiClient& client, int statusCode, const char* statusText, const String& body) {
  client.print("HTTP/1.1 ");
  client.print(statusCode);
  client.print(" ");
  client.println(statusText);
  client.println("Content-Type: text/plain; charset=utf-8");
  client.print("Content-Length: ");
  client.println(body.length());
  client.println("Connection: close");
  client.println();
  client.print(body);
}

String buildStatusBody() {
  String body = "ESP8266 Fan Controller\n";
  body += "IP: ";
  body += WiFi.localIP().toString();
  body += "\n";
  body += "fan1=";
  body += (fanState[0] ? "ON" : "OFF");
  body += ", fan2=";
  body += (fanState[1] ? "ON" : "OFF");
  body += ", fan3=";
  body += (fanState[2] ? "ON" : "OFF");
  body += ", fan4=";
  body += (fanState[3] ? "ON" : "OFF");
  body += "\n";
  return body;
}

void connectWiFi() {
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);

  Serial.print("Connecting to Wi-Fi");
  while (WiFi.status() != WL_CONNECTED) {
    delay(400);
    Serial.print(".");
  }
  Serial.println();
  Serial.print("Connected. IP: ");
  Serial.println(WiFi.localIP());
}

void setup() {
  Serial.begin(115200);
  delay(200);

  for (uint8_t i = 0; i < 4; i++) {
    pinMode(FAN_PINS[i], OUTPUT);
    setFan(i, false);
  }

  connectWiFi();
  server.begin();
  Serial.println("HTTP server started on port 80");
}

void loop() {
  if (WiFi.status() != WL_CONNECTED) {
    connectWiFi();
  }

  WiFiClient client = server.available();
  if (!client) return;

  unsigned long startMs = millis();
  while (!client.available() && (millis() - startMs < 2000)) {
    delay(1);
  }
  if (!client.available()) {
    client.stop();
    return;
  }

  String requestLine = client.readStringUntil('\r');
  client.readStringUntil('\n');

  while (client.available()) {
    String line = client.readStringUntil('\n');
    if (line == "\r" || line.length() <= 1) break;
  }

  String path = getPathFromRequestLine(requestLine);
  Serial.print("Request path: ");
  Serial.println(path);

  if (path == "/") {
    sendResponse(client, 200, "OK", buildStatusBody());
  } else {
    uint8_t zoneIndex = 0;
    bool turnOn = false;
    if (parseFanPath(path, zoneIndex, turnOn)) {
      setFan(zoneIndex, turnOn);
      String body = "OK fan";
      body += String(zoneIndex + 1);
      body += "_";
      body += (turnOn ? "on" : "off");
      body += "\n";
      sendResponse(client, 200, "OK", body);
    } else {
      sendResponse(client, 404, "Not Found", "Unknown endpoint\n");
    }
  }

  delay(1);
  client.stop();
}
