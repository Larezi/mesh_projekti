import serial
import json
import time
import re
import paho.mqtt.client as mqtt
from config import SERIAL_PORT, BAUD_RATE, MQTT_BROKER, MQTT_PORT, MQTT_TOPIC

def parse_line(raw: str) -> dict | None:
    line = raw.strip()
    if not line:
        return None

    now_ms = int(time.time() * 1000)

    if line.startswith("{"):
        data = json.loads(line)
        data.setdefault("timestamp", now_ms)
        return data

    kv = dict(re.findall(r"([a-zA-Z0-9_]+)\s*[:=]\s*(-?\d+(?:\.\d+)?|[a-zA-Z0-9_.-]+)",line))
    if kv:
        out: dict = {"timestamp": now_ms}
        if "id" in kv or "sensor_id" in kv or "sensor" in kv:
            out["sensor_id"] = kv.get("id") or kv.get("sensor_id") or kv.get("sensor")
        for key in ("temp", "temperature", "t"):
            if key in kv:
                out["temperature"] = float(kv[key])
                break
        for key in ("hum", "humidity", "h"):
            if key in kv:
                out["humidity"] = float(kv[key])
                break
        if len(out) > 1:
            return out

    parts = [p.strip() for p in re.split(r"[,;\s]+", line) if p.strip()]
    if len(parts) >= 3:
        try: 
            return {
                "timestamp": now_ms,
                "sensor_id": parts[0],
                "temperature": float(parts[1]),
                "humidity": float(parts[2]),
            }
        except ValueError:
            return None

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