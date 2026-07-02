#!/bin/sh
set -e

touch /mosquitto/config/passwordfile
chown root:mosquitto /mosquitto/config/passwordfile

if [ -n "$MQTT_PASSWORD" ]; then
    mosquitto_passwd -b /mosquitto/config/passwordfile nodealert "$MQTT_PASSWORD"
    chmod 0640 /mosquitto/config/passwordfile
fi

chown root:mosquitto /mosquitto/config/aclfile
chmod 0640 /mosquitto/config/aclfile
chown -R mosquitto:mosquitto /mosquitto/data

exec "$@"
