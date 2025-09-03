import snap7
from snap7.util import get_bool, set_bool
from snap7.types import Areas
import time
from multiprocessing import Process, Manager, Queue
import sys

# -------------------------
# PLC Communication Process
# -------------------------
def plc_communication(plc_ip, rack, slot, db_number, command_queue, shared_data):
    """
    Handles all PLC communication: reading sensor statuses and executing commands.
    """
    plc_client = snap7.client.Client()
    try:
        plc_client.connect(plc_ip, rack, slot)
        print("PLC Communication: Connected to PLC.")
    except Exception as e:
        print(f"PLC Communication: Connection error: {e} ⚠️")
        return

    try:
        while True:
            # Read sensor statuses
            try:
                data = plc_client.read_area(Areas.DB, db_number, 0, 1)  # Adjust byte length as needed
                # BF Accpt/Reject is used as BF Presence and BF Presence Sensor Position is changed
                # Bigface sensor at byte=0, bit=2 (Updated from bit 1)
                bigface_status = get_bool(data, byte_index=0, bool_index=2)
                # OD sensor at byte=0, bit=0 (Updated from bit 2)
                od_status = get_bool(data, byte_index=0, bool_index=0)

                # Update shared data
                shared_data['bigface'] = bigface_status
                shared_data['od'] = od_status

                # Debug prints
                # print(f"PLC Communication: Bigface: {bigface_status}, OD: {od_status}")

            except Exception as e:
                print(f"PLC Communication: Error reading sensors: {e} ⚠️")

            # Handle commands from other processes
            while not command_queue.empty():
                try:
                    command, params = command_queue.get_nowait()
                    print(f"\n🔧 PLC COMMUNICATION: Received command '{command}'")
                    
                    if command == 'accept_bigface':
                        print(f"🔹 BIGFACE ACCEPT: Triggering byte=1, bit=0")
                        trigger_accept_slot(plc_client, db_number, byte_index=1, bool_index=0)
                    elif command == 'reject_bigface':
                        print(f"🔹 BIGFACE REJECT: Triggering byte=1, bit=1")
                        trigger_reject_slot(plc_client, db_number, byte_index=1, bool_index=1)
                    elif command == 'accept_od':
                        print(f"✅ OD ACCEPT (HARDWARE FIX): Triggering byte=1, bit=3 (SWAPPED)")
                        trigger_accept_slot(plc_client, db_number, byte_index=1, bool_index=3)
                    elif command == 'reject_od':
                        print(f"❌ OD REJECT (HARDWARE FIX): Triggering byte=1, bit=2 (SWAPPED)")
                        trigger_reject_slot(plc_client, db_number, byte_index=1, bool_index=2)
                    else:
                        print(f"PLC Communication: Unknown command: {command}")
                except Exception as e:
                    print(f"PLC Communication: Error handling command: {e} ⚠️")

            time.sleep(0.05)  # Adjust the delay as needed

    except KeyboardInterrupt:
        print("PLC Communication: KeyboardInterrupt received. Disconnecting PLC.")
    finally:
        plc_client.disconnect()
        print("PLC Communication: Disconnected from PLC.")

# -------------------------
# Slot Control Processes
# -------------------------
def bigface_slot_control(command_queue, shared_data, roller_count):
    """
    Controls the Bigface slot based on sensor input.
    """
    detected_bigface = False

    while True:
        bigface_triggered = shared_data.get('bigface', False)

        if bigface_triggered and not detected_bigface:
            detected_bigface = True
            roller_count.value += 1
            print(f"Bigface Slot: Roller #{roller_count.value} detected at Bigface.")

            print("Bigface Slot: Triggering ACCEPT slot.")
            command_queue.put(('accept_bigface', None))
            

        elif not bigface_triggered:
            detected_bigface = False

        time.sleep(0.05)  # Adjust the delay as needed

def od_slot_control(command_queue, shared_data, roller_count_od):
    """
    Controls the OD slot based on sensor input.
    Alternating pattern: 1st roller = accept, 2nd roller = reject, 3rd roller = accept, etc.
    HARDWARE FIX VERSION: Uses swapped bits to address potential wiring issues.
    """
    detected_od = False

    while True:
        od_triggered = shared_data.get('od', False)

        if od_triggered and not detected_od:
            detected_od = True
            roller_count_od.value += 1
            print(f"\n🔍 OD SLOT DEBUG (HARDWARE FIX) - Roller #{roller_count_od.value} detected at OD.")
            
            # Alternating pattern: odd numbers (1, 3, 5...) = accept, even numbers (2, 4, 6...) = reject
            modulo_result = roller_count_od.value % 2
            is_odd = modulo_result == 1
            
            print(f"🧮 MATH CHECK: {roller_count_od.value} % 2 = {modulo_result}")
            print(f"🔢 IS ODD: {is_odd}")
            
            if is_odd:  # Odd roller numbers
                print(f"✅ OD DECISION: Roller #{roller_count_od.value} (ODD) -> ACCEPT")
                print(f"📤 SENDING COMMAND: ('accept_od', None) [WILL USE BIT 3 - SWAPPED]")
                command_queue.put(('accept_od', None))
                print(f"✅ COMMAND SENT TO PLC PROCESS")
            else:  # Even roller numbers
                print(f"❌ OD DECISION: Roller #{roller_count_od.value} (EVEN) -> REJECT")
                print(f"📤 SENDING COMMAND: ('reject_od', None) [WILL USE BIT 2 - SWAPPED]")
                command_queue.put(('reject_od', None))
                print(f"✅ COMMAND SENT TO PLC PROCESS")
            
            print(f"🔄 PATTERN SUMMARY: Roller {roller_count_od.value} -> {'ACCEPT' if is_odd else 'REJECT'}")
            print(f"🔧 HARDWARE FIX: Using {'bit 3' if is_odd else 'bit 2'} (swapped from normal)")
            print("-" * 60)
        

        elif not od_triggered:
            detected_od = False

        time.sleep(0.05)  # Adjust the delay as needed

# -------------------------
# PLC Action Functions
# -------------------------
def trigger_accept_slot(plc_client, db_number, byte_index, bool_index):
    """Signal the PLC to accept a roller (e.g., open accept slot)."""
    try:
        print(f"PLC Action: Triggering ACCEPT slot at byte {byte_index}, bit {bool_index}...")
        data = bytearray(2)
        set_bool(data, byte_index=byte_index, bool_index=bool_index, value=True)
        plc_client.write_area(Areas.DB, db_number, 0, data)

        time.sleep(0.1)
        # Reset
        set_bool(data, byte_index=byte_index, bool_index=bool_index, value=False)
        plc_client.write_area(Areas.DB, db_number, 0, data)
        print("PLC Action: Accept slot reset.")
    except Exception as e:
        print(f"PLC Action: Error triggering ACCEPT slot: {e} ⚠️")

def trigger_reject_slot(plc_client, db_number, byte_index, bool_index):
    """Signal the PLC to reject a roller (e.g., open reject slot)."""
    try:
        print(f"PLC Action: Triggering REJECT slot at byte {byte_index}, bit {bool_index}...")
        data = bytearray(2)
        set_bool(data, byte_index=byte_index, bool_index=bool_index, value=True)
        plc_client.write_area(Areas.DB, db_number, 0, data)

        time.sleep(0.1)
        # Reset
        set_bool(data, byte_index=byte_index, bool_index=bool_index, value=False)
        plc_client.write_area(Areas.DB, db_number, 0, data)
        print("PLC Action: Reject slot reset.")
    except Exception as e:
        print(f"PLC Action: Error triggering REJECT slot: {e} ⚠️")

# -------------------------
# Main Function
# -------------------------
def main():
    plc_ip = "172.17.8.17"
    rack = 0
    slot = 1
    db_number = 86  # Adjust based on your PLC configuration

    print("🔧 HARDWARE FIX VERSION - AllAccept-Bigface&OD-1-0-1")
    print("🔄 This version swaps OD accept/reject bits to address potential hardware wiring issues")
    print("✅ OD Accept commands will use bit 3 (instead of bit 2)")
    print("❌ OD Reject commands will use bit 2 (instead of bit 3)")
    print("-" * 80)

    with Manager() as manager:
        # Shared data dictionary
        shared_data = manager.dict()
        shared_data['bigface'] = False
        shared_data['od'] = False

        # Command queue for sending commands to PLC process
        command_queue = Queue()

        # Shared counters
        roller_count_bigface = manager.Value('i', 0)
        roller_count_od = manager.Value('i', 0)

        # Create PLC communication process
        p_plc = Process(target=plc_communication, args=(
            plc_ip, rack, slot, db_number, command_queue, shared_data))
        
        # Create slot control processes
        p_bigface = Process(target=bigface_slot_control, args=(
            command_queue, shared_data, roller_count_bigface))
        p_od = Process(target=od_slot_control, args=(
            command_queue, shared_data, roller_count_od))

        # Start processes
        p_plc.start()
        p_bigface.start()
        p_od.start()

        try:
            # Keep the main process alive to allow child processes to run
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("Main: KeyboardInterrupt received. Terminating processes...")
        finally:
            p_plc.terminate()
            p_bigface.terminate()
            p_od.terminate()
            p_plc.join()
            p_bigface.join()
            p_od.join()
            print("Main: All processes terminated.")

if __name__ == "__main__":
    main() 