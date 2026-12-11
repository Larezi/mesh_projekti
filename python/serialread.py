import serial
import json
import time
import paho.mqtt.client as mqtt
from config import SERIAL_PORT, BAUD_RATE, MQTT_BROKER, MQTT_PORT, MQTT_TOPIC

def parse_line(raw: str) -> dict | None:
    line = raw.strip()
    if not line:
        return None

    now_ms = int(time.time() * 1000)

    if line.startswith("{") and line.endswith("}"):
        data = json.loads(line)
        data.setdefault("timestamp", now_ms)
        return data

    return None

def main ():
    # Muodostaa yhteydet MQTT brokeriin
    client = mqtt.Client()
    try:
        client.connect(MQTT_BROKER, MQTT_PORT, 60)
        client.loop_start()
        print(f"Yhteys MQTT brokeriin:{MQTT_BROKER}:{MQTT_PORT} muodostettu.")
    except Exception as e:
        print(f"Yhteyden muodostaminen epäonnistui: {e}")
        return

    # Muodostaa yhteyden sarjaporttiin
    ser = None
    try:
        ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
        print(f"Lukee dataa sarjaportista {SERIAL_PORT}...")

        # Lukee dataa sarjaportista ja julkaisee sen MQTT brokeriin
        while True:
                if ser.in_waiting > 0:
                    data = ser.readline().decode('utf-8', errors='ignore').strip()
                    parse_data = parse_line(data)
                    if parse_data:
                        payload_json = json.dumps(parse_data)
                        client.publish(MQTT_TOPIC, payload_json)
                        print(f"Julkaistu data: {payload_json}")
                else:
                    time.sleep(0.05)

    except KeyboardInterrupt:
        print("\nPysäytetään ohjelma")
    except Exception as e:
        print(f"Virhe datan lukemisessa tai julkaisemisessa: {e}")
    finally:
        if ser is not None and ser.is_open:
            ser.close()
        client.loop_stop()
        client.disconnect()
        print("Yhteys suljettu.")

if __name__ == "__main__":
    main()