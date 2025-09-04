import snap7
from snap7.util import get_bool
import time

PLC_IP = "172.17.8.17"
RACK = 0
SLOT = 1
DB_NUMBER = 86

def read_bf_presence_sensor():
    plc = snap7.client.Client()
    try:
        plc.connect(PLC_IP, RACK, SLOT)
        p = False

        print("✅ Connected to PLC")
        c = 0
        while True:
            try:
                data = plc.db_read(DB_NUMBER, 0, 3)
                bf_presence = get_bool(data, 0, 1)
                if not p and bf_presence:
                    c += 1
                    print(f"BigFace Presence Sensor: {'ON' if bf_presence else 'OFF'}, {c}")
                p = bf_presence
            except KeyboardInterrupt:
                print("\n🛑 Keyboard interrupt received. Exiting loop.")
                break
    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        plc.disconnect()
        print("🔌 Disconnected from PLC")

if __name__ == "__main__":
    read_bf_presence_sensor()