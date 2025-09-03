from snap7 import client
from snap7.type import Areas
PLC_CONFIG = {
    "IP": "172.17.8.17",
    "RACK": 0,
    "SLOT": 1,
    "DB_NUMBER": 86
}
plc = client.Client()

plc.connect(PLC_CONFIG["IP"], PLC_CONFIG["RACK"], PLC_CONFIG["SLOT"])

while True:

    data = plc.read_area(Areas.DB, PLC_CONFIG["DB_NUMBER"], 0, 4)
    print(data)
