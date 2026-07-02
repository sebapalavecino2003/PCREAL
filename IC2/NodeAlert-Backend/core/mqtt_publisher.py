"""
Publicador MQTT para comandos dirigidos a dispositivos (AUTO-04).

Utiliza paho.mqtt.publish.single() para realizar publicaciones
desconectadas (connect → publish → disconnect), evitando mantener
una conexión persistente. Esto es intencional: el servidor de
desarrollo de Django con autoreload puede crear múltiples hilos,
y una conexión MQTT persistente desde un hilo podría no ser
correctamente gestionada al recargar.

Cada publicación utiliza QoS 1 (al menos una entrega) para garantizar
que el mensaje llegue al broker, aceptando posibles duplicados que
el firmware maneja siendo idempotente.
"""
import json
import os

import paho.mqtt.publish as publish

# Prefijo para todos los topics MQTT de NodeAlert.
# El topic completo sigue el patrón: nodealert/{device_id}/commands
TOPIC_PREFIX = 'nodealert/'


COMMAND_MAP = {
    'buzzer_on': 'alarm_on',
    'buzzer_off': 'alarm_off',
    'reboot': 'reboot',
    'return_to_auto': 'return_to_auto',
    'acknowledge_alarm': 'acknowledge_alarm',
    'update_thresholds': 'update_thresholds',
}


def publish_command(device_id: str, cmd: str, params: dict = None) -> bool:
    """
    Publica un comando MQTT hacia un dispositivo específico.
    Envía el payload como texto plano para compatibilidad con el
    firmware ESP32 que compara el mensaje directamente como string.
    Si se proporcionan parámetros adicionales, se envían como JSON
    en una segunda línea.
    La conexión se realiza contra el broker Mosquitto en el puerto
    estándar 1883, autenticándose con el usuario 'mqtt_publisher'.

    Args:
        device_id: Identificador único del dispositivo destino.
        cmd: Comando a ejecutar (buzzer_on, reboot, etc.).
        params: Diccionario opcional con parámetros del comando.

    Returns:
        True si la publicación fue exitosa, False en caso de error.
    """
    host = 'mosquitto'
    port = 1883
    user = os.environ.get('MQTT_PUBLISHER_USER', 'mqtt_publisher')
    password = os.environ.get('MQTT_PUBLISHER_PASSWORD', 'test_password')

    mqtt_cmd = COMMAND_MAP.get(cmd, cmd)

    try:
        publish.single(
            topic=f"{TOPIC_PREFIX}{device_id}/commands",
            payload=mqtt_cmd,
            qos=1,
            hostname=host,
            port=port,
            auth={'username': user, 'password': password},
        )
        return True
    except Exception as e:
        print(f"[MQTT PUBLISH ERROR] {e}")
        return False
