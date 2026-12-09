import sqlite3
import json
import paho.mqtt.client as mqtt
from config import DB_NAME, MQTT_BROKER, MQTT_PORT, MQTT_TOPIC

#--- TIETOKANTA FUNKTIOT ---#
def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sensor_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            received_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            sensor_ts INTEGER,
            sensor_id TEXT,
            temperature REAL,
            humidity REAL,
            raw_data TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()

def insert_data(raw_data: str):
    sensor_ts = None
    sensor_id = None
    temperature = None
    humidity = None

    try:
        parsed_data = json.loads(raw_data)
        if isinstance(parsed_data, dict):
            sensor_ts = parsed_data.get("timestamp")
            sensor_id = parsed_data.get("sensor_id")
            temperature = parsed_data.get("temperature")
            humidity = parsed_data.get("humidity")
    except json.JSONDecodeError:
        pass

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("""INSERT INTO sensor_data (sensor_ts, sensor_id, temperature, humidity, raw_data) 
                   VALUES (?, ?, ?, ?, ?)""", (sensor_ts, sensor_id, temperature, humidity, raw_data))
    conn.commit()
    conn.close()

#--- MQTT CALLBACK FUNKTIOT ---#
def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print("Yhteys MQTT brokeriin muodostettu onnistuneesti.")
        client.subscribe(MQTT_TOPIC)
    else:
        print(f"Yhteyden muodostaminen epäonnistui, koodi: {rc}")

def on_message(client, userdata, msg):
    try:
        data = msg.payload.decode('utf-8')
        if data:
            insert_data(data)
            print(f"Vastaanotettu ja tallennettu data: {data}")
    except Exception as e:
        print(f"Virhe datan vastaanottamisessa: {e}")

#--- MAIN FUNKTIO ---#
def main():
    init_db()

    client = mqtt.Client()
    client.on_connect = on_connect
    client.on_message = on_message

    try:
        client.connect(MQTT_BROKER, MQTT_PORT, 60)
        client.loop_forever()
    except KeyboardInterrupt:
        print("\nPysäytetään ohjelma")
    except Exception as e:
        print(f"Virhe ohjelman suorituksessa: {e}")
    finally:
        client.disconnect()
        client.loop_stop()
        print("Yhteys suljettu.")

if __name__ == "__main__":
    main()
