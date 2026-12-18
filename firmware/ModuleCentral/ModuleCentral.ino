// Module central du Cassard — Arduino UNO R4 WiFi.
//
// Sert l'interface web (port 80, pages compressées en flash dans PagesWeb.h)
// et le WebSocket de pilotage (port 81). Chaque trame signée est vérifiée
// (CassardAuth.h), validée, puis transmise par I2C au module concerné
// (adresse 1 tourelle, 2 propulsion).
//
// Bibliothèques : paquet « Arduino UNO R4 Boards » (WiFiS3, Wire,
// Arduino_LED_Matrix) et WebSockets de Markus Sattler (Links2004) >= 2.7.

#include <CassardControl.h>
#include <Wire.h>
#include <WiFiS3.h>
#include <WebSocketsServer.h>
#include <Arduino_LED_Matrix.h>
#include <EEPROM.h>
#include <CassardControl/Protocol.h>
#include "CassardAuth.h"

#if !__has_include("CassardSecret.h")
#error "Cle de pilotage absente : lancer python3 outils/generer-cle-pilotage.py"
#endif
#include "CassardSecret.h"
#if !__has_include("CassardWifi.h")
#error "Reglages Wi-Fi absents : copier CassardWifi.exemple.h en CassardWifi.h et le completer"
#endif
#include "CassardWifi.h"
#if !__has_include("PagesWeb.h")
#error "Pages web absentes : lancer python3 outils/generer-pages-web.py"
#endif
#include "PagesWeb.h"

#ifndef CASSARD_WIFI_CANAL
#define CASSARD_WIFI_CANAL 6
#endif

#if CASSARD_WIFI_POINT_ACCES
static_assert(sizeof(CASSARD_WIFI_MOT_DE_PASSE) - 1 >= 8, "WPA2 : mot de passe Wi-Fi d'au moins 8 caracteres");
#endif

const uint16_t HttpPort = 80;
const uint16_t WebSocketPort = 81;
const uint8_t NoClient = 0xFF;
const byte MaxCommandLength = 5;
// Le plus long message est SETKEY,<64 hex> (71 caracteres) ; la trame signee ajoute |sequence|mac.
const byte MaxFrameLength = 120;
const byte MaxPayloadLength = 80;

WiFiServer httpServer(HttpPort);
// Adaptations de la bibliothèque WebSockets à l'UNO R4 (WiFiS3) :
//  - loop() : la bibliothèque appelle accept() à chaque tour et crée un client même
//    sans connexion en attente (socket -1), aussitôt jeté avec un événement
//    « déconnecté » parasite (environ 120 par seconde) ; on ne crée un client que
//    pour une vraie connexion ;
//  - clientAddress() : remoteIP() n'est pas fournie sur l'UNO R4 ; on lit
//    l'adresse sur la connexion TCP du client, une seule fois, à sa connexion.
class CassardWebSocketServer : public WebSocketsServer
{
  public:
    using WebSocketsServer::WebSocketsServer;

    void loop()
    {
      WiFiClient pending = _server->accept();
      if (pending)
        handleNewClient(new WiFiClient(pending));
      WebSocketsServerCore::loop();
    }

    uint32_t clientAddress(uint8_t num)
    {
      if (num >= WEBSOCKETS_SERVER_CLIENT_MAX || !_clients[num].tcp)
        return 0;
      return (uint32_t)_clients[num].tcp->remoteIP();
    }
};

CassardWebSocketServer webSocket(WebSocketPort, "", "cassard");
ArduinoLEDMatrix matrix;

// Sessions de pilotage : plusieurs postes peuvent être connectés en même temps ; chacun a sa
// propre session (nonce et séquence), liée à son client WebSocket. Les commandes de tous les
// postes validés sont exécutées dans l'ordre d'arrivée (la dernière l'emporte).
// pilotClient est le poste qui a émis la dernière commande acceptée : si sa liaison tombe,
// le navire est mis en sécurité (arrêt moteur, barre au centre). La perte d'un poste qui
// ne commandait pas ne touche pas au navire.
struct ClientSession
{
  bool hasNonce;                           // AUTH reçu : un nonce a été remis
  bool ready;                              // mot de passe validé (PING signé accepté)
  char nonce[CassardNonceLength * 2 + 1];
  uint32_t lastSequence;
};
ClientSession sessions[WEBSOCKETS_SERVER_CLIENT_MAX];
uint8_t pilotClient = NoClient;
uint8_t entropyPool[32];

// Clé de pilotage : la clé compilée (CassardSecret.h) tant que le mot de passe n'a pas été
// changé depuis l'interface ; sinon la clé enregistrée en mémoire EEPROM. Elle est lue en RAM.
uint8_t pilotKey[CassardKeyLength];

// Matrice de LED (8 lignes x 12 colonnes). Elle n'est redessinée que si son
// contenu change, au plus toutes les 20 ms (un rendu coûte environ 70 us) :
// l'affichage ne doit jamais freiner le pilotage.
//  lignes 0-2, col. 0-2   : « C » - un poste est connecté à l'application (connexion
//                           exclusive : une seule icône) ;
//  lignes 5-7, col. 0-2   : antenne - au moins un appareil sur le Wi-Fi. Le module Wi-Fi
//                           ne sait pas lister les appareils associés : on compte ceux
//                           qui ont l'application ouverte (liaison WebSocket active,
//                           retirés dès sa perte, ~3 s) ou qui ont chargé une page
//                           depuis moins de 10 s ;
//  colonne 5             : trames reçues - un pixel qui descend d'une ligne à chaque
//                           trame valide reçue, visible 1 s après la dernière ;
//  colonne 7             : trames I2C - un pixel qui monte d'une ligne à chaque trame
//                           émise vers les cartes Nano, visible 1 s après la dernière ;
//  colonne 11, lignes 2-5 : trame refusée dans les 2 dernières secondes ;
//  ligne 0, colonne 11    : témoin de vie, clignote à 1 Hz.
const char* const IconApplication[3] = { ".XX", "X..", ".XX" };
const char* const IconWifi[3] = { ".X.", ".X.", "XXX" };
const byte MaxWifiDevices = 4;
const uint32_t WifiDeviceTimeoutMs = 10000;
uint8_t matrixPixels[8][12];
bool matrixDirty = true;
byte receivedStep = 0;
bool receivedSeen = false;
uint32_t lastFrameMs = 0;
byte i2cStep = 0;
bool i2cSeen = false;
uint32_t lastI2cMs = 0;
bool errorSeen = false;
uint32_t lastErrorMs = 0;
uint32_t wifiDeviceIp[MaxWifiDevices];
uint32_t wifiDeviceSeenMs[MaxWifiDevices];
uint32_t webSocketClientIp[WEBSOCKETS_SERVER_CLIENT_MAX];   // 0 : emplacement libre
bool webSocketClientConnected[WEBSOCKETS_SERVER_CLIENT_MAX];

bool parseByteField(const char* frame, byte& position, byte& value)
{
  if (frame[position] < '0' || frame[position] > '9')
    return false;

  unsigned int parsed = 0;
  while (frame[position] >= '0' && frame[position] <= '9')
  {
    parsed = parsed * 10 + frame[position] - '0';
    if (parsed > 255)
      return false;
    position++;
  }

  value = (byte)parsed;
  return true;
}

byte expectedCommandLength(const byte* command, byte fieldCount)
{
  if (fieldCount < 3 || command[fieldCount - 1] != END_OF_TRAME)
    return 0;

  if (command[0] == MODULE_TOURELLE &&
      command[1] == TOURELLE_SETAZIMUTELEVATION)
    return fieldCount == 5 && command[2] <= 180 && command[3] <= 80 ? 5 : 0;

  if (command[0] == MODULE_PROPULSION)
  {
    if (command[1] == PROPULSION_STOPENGINE ||
        command[1] == PROPULSION_GOSTRAIGHT)
      return fieldCount == 3 ? 3 : 0;
    if (command[1] == PROPULSION_FORWARDENGINE ||
        command[1] == PROPULSION_REVERSEENGINE)
      return fieldCount == 4 && command[2] <= 100 ? 4 : 0;
    if (command[1] == PROPULSION_TURNRIGHT ||
        command[1] == PROPULSION_TURNLEFT)
      return fieldCount == 4 && command[2] <= 90 ? 4 : 0;
    if (command[1] == PROPULSION_SETPROPORTIONALMODE)
      return fieldCount == 4 && command[2] <= 5 ? 4 : 0;
  }

  return 0;
}

bool parseCommand(const char* frame, byte* command, byte& fieldCount)
{
  if (strlen(frame) > 19)
    return false;

  fieldCount = 0;
  byte position = 0;

  while (frame[position])
  {
    if (fieldCount >= MaxCommandLength ||
        !parseByteField(frame, position, command[fieldCount]))
      return false;
    fieldCount++;

    if (!frame[position])
      break;
    if (frame[position] != ',')
      return false;
    position++;
    if (!frame[position])
      return false;
  }

  if (fieldCount == 0 ||
      (command[0] != MODULE_TOURELLE && command[0] != MODULE_PROPULSION) ||
      expectedCommandLength(command, fieldCount) != fieldCount)
    return false;

  return true;
}

void noteI2cFrame()
{
  i2cStep = (i2cStep + 1) % 8;
  i2cSeen = true;
  lastI2cMs = millis();
  matrixDirty = true;
}

void forwardCommand(const byte* command, byte fieldCount)
{
  noteI2cFrame();
  Wire.beginTransmission(command[0]);
  for (byte field = 0; field < fieldCount; field++)
    Wire.write(command[field]);
  Wire.endTransmission();
}

void sendSafeStop()
{
  const byte stopEngine[] = { MODULE_PROPULSION, PROPULSION_STOPENGINE, END_OF_TRAME };
  const byte goStraight[] = { MODULE_PROPULSION, PROPULSION_GOSTRAIGHT, END_OF_TRAME };
  forwardCommand(stopEngine, sizeof(stopEngine));
  forwardCommand(goStraight, sizeof(goStraight));
}

// Mélange le bruit des entrées analogiques libres (A4/A5 servent à l'I2C)
// et la gigue de micros() dans un réservoir haché.
void newSessionNonce(ClientSession& session)
{
  CassardSha256 sha;
  cassardSha256Begin(sha);
  cassardSha256Update(sha, entropyPool, sizeof(entropyPool));
  for (byte round = 0; round < 32; round++)
  {
    uint16_t samples[5] = { (uint16_t)analogRead(A0), (uint16_t)analogRead(A1),
                            (uint16_t)analogRead(A2), (uint16_t)analogRead(A3),
                            (uint16_t)micros() };
    cassardSha256Update(sha, (const uint8_t*)samples, sizeof(samples));
  }
  uint32_t now = micros();
  cassardSha256Update(sha, (const uint8_t*)&now, sizeof(now));
  cassardSha256End(sha, entropyPool);
  cassardToHex(entropyPool, CassardNonceLength, session.nonce);
  session.lastSequence = 0;
  session.hasNonce = true;
  session.ready = false;
}

void reply(uint8_t client, const char* message)
{
  webSocket.sendTXT(client, message);
}

void noteFrame()
{
  receivedStep = (receivedStep + 1) % 8;
  receivedSeen = true;
  lastFrameMs = millis();
  matrixDirty = true;
}

void noteError()
{
  errorSeen = true;
  lastErrorMs = millis();
  matrixDirty = true;
}

// Appareil vu sur le Wi-Fi (page chargée) : on garde les 4 plus récents.
void noteWifiDevice(uint32_t ip, uint32_t now)
{
  byte slot = 0;
  for (byte i = 0; i < MaxWifiDevices; i++)
  {
    if (wifiDeviceIp[i] == ip)
    {
      slot = i;
      break;
    }
    if (wifiDeviceSeenMs[i] < wifiDeviceSeenMs[slot])
      slot = i;
  }
  if (wifiDeviceIp[slot] != ip)
    matrixDirty = true;
  wifiDeviceIp[slot] = ip;
  wifiDeviceSeenMs[slot] = now;
}

// Appareils distincts : liaison WebSocket ouverte, ou page chargée depuis moins de 10 s.
byte wifiDeviceCount(uint32_t now)
{
  uint32_t seen[WEBSOCKETS_SERVER_CLIENT_MAX + MaxWifiDevices];
  byte count = 0;
  for (byte i = 0; i < WEBSOCKETS_SERVER_CLIENT_MAX + MaxWifiDevices; i++)
  {
    uint32_t ip = 0;
    if (i < WEBSOCKETS_SERVER_CLIENT_MAX)
      ip = webSocketClientIp[i];
    else if (now - wifiDeviceSeenMs[i - WEBSOCKETS_SERVER_CLIENT_MAX] < WifiDeviceTimeoutMs)
      ip = wifiDeviceIp[i - WEBSOCKETS_SERVER_CLIENT_MAX];
    if (ip == 0)
      continue;
    bool known = false;
    for (byte j = 0; j < count; j++)
      known = known || seen[j] == ip;
    if (!known)
      seen[count++] = ip;
  }
  return count;
}

void drawIcon(const char* const icon[3], byte firstRow)
{
  for (byte row = 0; row < 3; row++)
    for (byte col = 0; col < 3; col++)
      matrixPixels[firstRow + row][col] = icon[row][col] == 'X';
}

void updateMatrix()
{
  static uint32_t lastRenderMs = 0;
  static bool shownApplication = false;
  static bool shownWifi = false;
  static bool shownAlive = false;
  static bool shownReceived = false;
  static bool shownI2c = false;
  static bool shownError = false;

  uint32_t now = millis();
  if (now - lastRenderMs < 20)
    return;

  bool application = webSocket.connectedClients() > 0;
  bool wifi = wifiDeviceCount(now) > 0;
  bool alive = (now / 500) & 1;
  bool received = receivedSeen && now - lastFrameMs < 1000;
  bool i2c = i2cSeen && now - lastI2cMs < 1000;
  bool error = errorSeen && now - lastErrorMs < 2000;
  if (!matrixDirty && application == shownApplication && wifi == shownWifi && alive == shownAlive &&
      received == shownReceived && i2c == shownI2c && error == shownError)
    return;

  memset(matrixPixels, 0, sizeof(matrixPixels));
  if (application)
    drawIcon(IconApplication, 0);
  if (wifi)
    drawIcon(IconWifi, 5);
  if (received)
    matrixPixels[receivedStep][5] = 1;       // de haut en bas
  if (i2c)
    matrixPixels[7 - i2cStep][7] = 1;        // de bas en haut
  if (error)
    for (byte row = 2; row <= 5; row++)
      matrixPixels[row][11] = 1;
  matrixPixels[0][11] = alive;
  matrix.renderBitmap(matrixPixels, 8, 12);

  shownApplication = application;
  shownWifi = wifi;
  shownAlive = alive;
  shownReceived = received;
  shownI2c = i2c;
  shownError = error;
  matrixDirty = false;
  lastRenderMs = now;
}

void endSession()
{
  sendSafeStop();
  pilotClient = NoClient;
}

// ---- Mot de passe modifiable depuis l'interface ----
// L'interface calcule la nouvelle clé (PBKDF2, comme à la connexion) et l'envoie dans une trame
// signée avec la clé actuelle : "SETKEY,<64 hexadécimaux>". Elle est enregistrée en EEPROM :
//   "CKY1" | repère de la clé compilée (4 octets) | clé (32 octets) | contrôle (4 octets).
// Le repère lie l'enregistrement à la clé compilée : régénérer CassardSecret.h et téléverser
// remet le mot de passe d'origine (un ancien enregistrement n'est plus pris en compte).
const int KeyRecordAddress = 0;
const byte KeyRecordLength = 4 + 4 + CassardKeyLength + 4;

void compiledKey(uint8_t* key)
{
  for (byte i = 0; i < CassardKeyLength; i++)
    key[i] = CASSARD_PGM_BYTE(&CassardPilotKey[i]);
}

void keyRecordDigest(const uint8_t* data, byte length, uint8_t* first4)
{
  CassardSha256 sha;
  uint8_t digest[32];
  cassardSha256Begin(sha);
  cassardSha256Update(sha, data, length);
  cassardSha256End(sha, digest);
  memcpy(first4, digest, 4);
}

void buildKeyRecord(const uint8_t* key, uint8_t* record)
{
  uint8_t defaultKey[CassardKeyLength];
  compiledKey(defaultKey);
  memcpy(record, "CKY1", 4);
  keyRecordDigest(defaultKey, CassardKeyLength, record + 4);
  memcpy(record + 8, key, CassardKeyLength);
  keyRecordDigest(record, 8 + CassardKeyLength, record + 8 + CassardKeyLength);
}

void loadPilotKey()
{
  compiledKey(pilotKey);
  uint8_t stored[KeyRecordLength];
  for (byte i = 0; i < KeyRecordLength; i++)
    stored[i] = EEPROM.read(KeyRecordAddress + i);
  uint8_t expected[KeyRecordLength];
  buildKeyRecord(stored + 8, expected);
  if (memcmp(stored, expected, KeyRecordLength) == 0)
  {
    memcpy(pilotKey, stored + 8, CassardKeyLength);
    Serial.println(F("Mot de passe de pilotage : valeur modifiee depuis l'interface"));
  }
}

void storePilotKey(const uint8_t* key)
{
  uint8_t record[KeyRecordLength];
  buildKeyRecord(key, record);
  for (byte i = 0; i < KeyRecordLength; i++)
    EEPROM.update(KeyRecordAddress + i, record[i]);
  memcpy(pilotKey, key, CassardKeyLength);
}

bool parseHexKey(const char* hex, uint8_t* key)
{
  for (byte i = 0; i < CassardKeyLength * 2; i++)
  {
    char c = hex[i];
    byte nibble;
    if (c >= '0' && c <= '9') nibble = c - '0';
    else if (c >= 'a' && c <= 'f') nibble = c - 'a' + 10;
    else return false;
    if (i % 2 == 0) key[i / 2] = nibble << 4;
    else key[i / 2] |= nibble;
  }
  return hex[CassardKeyLength * 2] == 0;
}

// Nouvelle clé acceptée : les autres postes (signés avec l'ancienne clé) sont invalidés et
// renvoyés à l'écran de connexion ; le navire est mis en sécurité.
void changePilotKey(uint8_t client, const uint8_t* key)
{
  storePilotKey(key);
  endSession();
  for (uint8_t other = 0; other < WEBSOCKETS_SERVER_CLIENT_MAX; other++)
  {
    if (other == client)
      continue;
    if (sessions[other].ready || sessions[other].hasNonce)
      reply(other, "AUTH,CLE");
    sessions[other].ready = false;
    sessions[other].hasNonce = false;
  }
  Serial.println(F("Mot de passe de pilotage modifie"));
}

void handleFrame(uint8_t client, const uint8_t* data, size_t length)
{
  if (client >= WEBSOCKETS_SERVER_CLIENT_MAX)
    return;
  ClientSession& session = sessions[client];
  while (length > 0 && (data[length - 1] == '\r' || data[length - 1] == '\n' || data[length - 1] == ' '))
    length--;
  if (length == 0)
    return;
  if (length > MaxFrameLength)
  {
    noteError();
    reply(client, "AUTH,ERR");
    return;
  }
  char frame[MaxFrameLength + 1];
  memcpy(frame, data, length);
  frame[length] = 0;

  // Ouverture de session de ce poste : nouveau nonce, sans effet sur les autres postes.
  if (strcmp(frame, "AUTH") == 0)
  {
    newSessionNonce(session);
    char message[6 + sizeof(session.nonce)];
    strcpy(message, "NONCE,");
    strcat(message, session.nonce);
    reply(client, message);
    return;
  }

  char payload[MaxPayloadLength];
  if (!session.hasNonce ||
      !cassardVerifyFrame(pilotKey, session.nonce, session.lastSequence, frame, payload, sizeof(payload)))
  {
    noteError();
    reply(client, "AUTH,ERR");
    return;
  }

  if (strcmp(payload, "PING") == 0)
  {
    session.ready = true;
    noteFrame();
    reply(client, "AUTH,OK");
    return;
  }

  // Un PING valide (mot de passe vérifié) est nécessaire avant toute autre commande.
  if (!session.ready)
  {
    noteError();
    reply(client, "AUTH,ERR");
    return;
  }

  if (strncmp(payload, "SETKEY,", 7) == 0)
  {
    uint8_t newKey[CassardKeyLength];
    if (parseHexKey(payload + 7, newKey))
    {
      changePilotKey(client, newKey);
      noteFrame();
      reply(client, "KEY,OK");
    }
    else
    {
      noteError();
      reply(client, "KEY,ERR");
    }
    return;
  }

  byte command[MaxCommandLength];
  byte fieldCount;
  if (parseCommand(payload, command, fieldCount))
  {
    pilotClient = client;
    forwardCommand(command, fieldCount);
    noteFrame();
  }
  else
    noteError();   // signée mais invalide (commande, longueur ou valeur)
}

void onWebSocketEvent(uint8_t client, WStype_t type, uint8_t* data, size_t length)
{
  switch (type)
  {
    case WStype_TEXT:
      handleFrame(client, data, length);
      break;
    case WStype_CONNECTED:
      if (client >= WEBSOCKETS_SERVER_CLIENT_MAX)
        break;
      webSocketClientConnected[client] = true;
      webSocketClientIp[client] = webSocket.clientAddress(client);
      sessions[client].hasNonce = false;
      sessions[client].ready = false;
      matrixDirty = true;
      Serial.print(F("Application : client "));
      Serial.print(client);
      Serial.print(F(" connecte depuis "));
      Serial.println(IPAddress(webSocketClientIp[client]));
      break;
    case WStype_DISCONNECTED:
      // Seul un client vraiment connecté compte (pas une poignée de main avortée).
      if (client >= WEBSOCKETS_SERVER_CLIENT_MAX || !webSocketClientConnected[client])
        break;
      webSocketClientConnected[client] = false;
      webSocketClientIp[client] = 0;
      sessions[client].hasNonce = false;
      sessions[client].ready = false;
      matrixDirty = true;
      Serial.print(F("Application : client "));
      Serial.print(client);
      Serial.println(F(" deconnecte"));
      // Liaison du pilote (dernier poste à avoir commandé) perdue (fermeture, ou plus de
      // réponse au ping : navire hors de portée) : arrêt moteur et barre au centre.
      if (client == pilotClient)
      {
        Serial.println(F("Liaison du pilote perdue : arret de securite"));
        endSession();
      }
      break;
    default:
      break;
  }
}

const CassardWebFile* findWebFile(const String& path)
{
  for (uint8_t i = 0; i < CassardWebFileCount; i++)
    if (path == CassardWebFiles[i].path)
      return &CassardWebFiles[i];
  return nullptr;
}

// Renvoie true si une requête a été servie.
bool serveHttp()
{
  WiFiClient client = httpServer.available();
  if (!client)
    return false;
  noteWifiDevice((uint32_t)client.remoteIP(), millis());

  client.setTimeout(1000);
  String requestLine = client.readStringUntil('\n');
  while (client.connected())
  {
    String header = client.readStringUntil('\n');
    if (header.length() <= 1)
      break;
  }

  // "GET /chemin?requete HTTP/1.1"
  const CassardWebFile* file = nullptr;
  if (requestLine.startsWith("GET "))
  {
    int end = requestLine.indexOf(' ', 4);
    String path = requestLine.substring(4, end < 0 ? requestLine.length() : end);
    int query = path.indexOf('?');
    if (query >= 0)
      path = path.substring(0, query);
    file = findWebFile(path == "/" ? String("/index.html") : path);
  }

  if (!file)
  {
    client.print(F("HTTP/1.1 404 Not Found\r\nContent-Type: text/plain\r\nConnection: close\r\n\r\nIntrouvable"));
  }
  else
  {
    client.print(F("HTTP/1.1 200 OK\r\nContent-Type: "));
    client.print(file->contentType);
    client.print(F("\r\nContent-Encoding: gzip\r\nContent-Length: "));
    client.print(file->length);
    client.print(F("\r\nCache-Control: no-cache\r\nX-Content-Type-Options: nosniff\r\nConnection: close\r\n\r\n"));
    for (uint32_t offset = 0; offset < file->length; offset += 512)
    {
      uint32_t chunk = file->length - offset < 512 ? file->length - offset : 512;
      client.write(file->data + offset, chunk);
    }
  }
  client.flush();
  client.stop();
  return true;
}

void startWifi()
{
  if (WiFi.status() == WL_NO_MODULE)
  {
    Serial.println(F("Module Wi-Fi absent : verifier la carte UNO R4 WiFi"));
    while (true)
      delay(1000);
  }

#if CASSARD_WIFI_POINT_ACCES
  WiFi.config(IPAddress(192, 168, 4, 1));
  while (WiFi.beginAP(CASSARD_WIFI_SSID, CASSARD_WIFI_MOT_DE_PASSE, CASSARD_WIFI_CANAL) != WL_AP_LISTENING)
  {
    Serial.println(F("Point d'acces Wi-Fi : nouvel essai"));
    delay(1000);
  }
  Serial.print(F("Point d'acces Wi-Fi \"" CASSARD_WIFI_SSID "\" (WPA2)"));
#else
  while (WiFi.status() != WL_CONNECTED)
  {
    Serial.println(F("Connexion au Wi-Fi \"" CASSARD_WIFI_SSID "\""));
    WiFi.begin(CASSARD_WIFI_SSID, CASSARD_WIFI_MOT_DE_PASSE);
    for (byte attempt = 0; attempt < 20 && WiFi.status() != WL_CONNECTED; attempt++)
      delay(500);
  }
  // L'adresse IP peut rester à 0.0.0.0 quelques instants après la connexion.
  for (byte attempt = 0; attempt < 20 && WiFi.localIP() == IPAddress(0, 0, 0, 0); attempt++)
    delay(250);
  Serial.print(F("Connecte au Wi-Fi \"" CASSARD_WIFI_SSID "\""));
#endif
  Serial.print(F(" : interface sur http://"));
  Serial.println(WiFi.localIP());
}

void setup()
{
  Serial.begin(115200);
  matrix.begin();
  updateMatrix();
  Wire.begin();
  loadPilotKey();
  startWifi();
  httpServer.begin();
  webSocket.begin();
  webSocket.onEvent(onWebSocketEvent);
  // Ping toutes les secondes ; sans réponse deux fois de suite, le client est
  // déconnecté (environ 3 s), ce qui déclenche l'arrêt de sécurité.
  webSocket.enableHeartbeat(1000, 1000, 2);
}

void loop()
{
  webSocket.loop();

  // Chaque interrogation du serveur de pages coûte environ 5 ms (dialogue avec le
  // module Wi-Fi) : 10 fois par seconde suffisent, sauf pendant le chargement d'une
  // page (une quinzaine de fichiers), où l'on enchaîne les requêtes pendant 2 s.
  static uint32_t lastHttpPollMs = 0;
  static uint32_t httpBurstUntilMs = 0;
  uint32_t now = millis();
  if ((int32_t)(httpBurstUntilMs - now) > 0 || now - lastHttpPollMs >= 100)
  {
    lastHttpPollMs = now;
    if (serveHttp())
      httpBurstUntilMs = millis() + 2000;
  }

  updateMatrix();

#if !CASSARD_WIFI_POINT_ACCES
  static uint32_t lastWifiCheck = 0;
  if (millis() - lastWifiCheck > 10000)
  {
    lastWifiCheck = millis();
    if (WiFi.status() != WL_CONNECTED)
      startWifi();
  }
#endif
}
