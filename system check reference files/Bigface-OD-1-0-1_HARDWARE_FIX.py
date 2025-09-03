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
    HARDWARE FIX VERSION: Swaps accept/reject bits for both BF and OD.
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

            # Handle commands from other processes - HARDWARE FIX VERSION
            while not command_queue.empty():
                try:
                    command, params = command_queue.get_nowait()
                    print(f"\n🔧 PLC COMMUNICATION (HARDWARE FIX): Received command '{command}'")
                    
                    if command == 'accept_bigface':
                        print(f"🔵 BF ACCEPT (HW FIX): Triggering byte=1, bit=1 (SWAPPED)")
                        trigger_accept_slot(plc_client, db_number, byte_index=1, bool_index=1)
                    elif command == 'reject_bigface':
                        print(f"🔵 BF REJECT (HW FIX): Triggering byte=1, bit=0 (SWAPPED)")
                        trigger_reject_slot(plc_client, db_number, byte_index=1, bool_index=0)
                    elif command == 'accept_od':
                        print(f"🟠 OD ACCEPT (HW FIX): Triggering byte=1, bit=3 (SWAPPED)")
                        trigger_accept_slot(plc_client, db_number, byte_index=1, bool_index=3)
                    elif command == 'reject_od':
                        print(f"🟠 OD REJECT (HW FIX): Triggering byte=1, bit=2 (SWAPPED)")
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
    Uses 1-0-1 alternating pattern: Accept-Reject-Accept-Reject...
    HARDWARE FIX VERSION: Enhanced debugging with swapped bit notifications.
    """
    detected_bigface = False

    while True:
        bigface_triggered = shared_data.get('bigface', False)

        if bigface_triggered and not detected_bigface:
            detected_bigface = True
            roller_count.value += 1
            print(f"\n🔵 BIGFACE DEBUG (HW FIX) - Roller #{roller_count.value} detected at Bigface.")

            # 1-0-1 Pattern: Odd numbers = Accept (1,3,5...), Even numbers = Reject (2,4,6...)
            modulo_result = roller_count.value % 2
            is_odd = modulo_result == 1
            
            print(f"🧮 BF MATH CHECK: {roller_count.value} % 2 = {modulo_result}")
            print(f"🔢 BF IS ODD: {is_odd}")
            
            if is_odd:
                print(f"✅ BF DECISION: Roller #{roller_count.value} (ODD) -> ACCEPT")
                print(f"📤 BF SENDING: ('accept_bigface', None) [WILL USE BIT 1 - SWAPPED]")
                command_queue.put(('accept_bigface', None))
                print(f"✅ BF COMMAND SENT")
            else:
                print(f"❌ BF DECISION: Roller #{roller_count.value} (EVEN) -> REJECT")
                print(f"📤 BF SENDING: ('reject_bigface', None) [WILL USE BIT 0 - SWAPPED]")
                command_queue.put(('reject_bigface', None))
                print(f"✅ BF COMMAND SENT")
            
            print(f"🔄 BF SUMMARY: Roller {roller_count.value} -> {'ACCEPT' if is_odd else 'REJECT'}")
            print(f"🔧 HW FIX: Using {'bit 1' if is_odd else 'bit 0'} (swapped from normal)")
            print("-" * 60)

        elif not bigface_triggered:
            detected_bigface = False

        time.sleep(0.05)  # Adjust the delay as needed

def od_slot_control(command_queue, shared_data, roller_count_od):
    """
    Controls the OD slot based on sensor input.
    Uses 1-0-1 pattern (Accept-Reject-Accept pattern).
    HARDWARE FIX VERSION: Enhanced debugging with swapped bit notifications.
    """
    detected_od = False

    while True:
        od_triggered = shared_data.get('od', False)

        if od_triggered and not detected_od:
            detected_od = True
            roller_count_od.value += 1
            print(f"\n🟠 OD DEBUG (HW FIX) - Roller #{roller_count_od.value} detected at OD.")
            
            # Decide to accept or reject based on roller_count (1-0-1 pattern)
            modulo_result = roller_count_od.value % 2
            is_odd = modulo_result == 1
            
            print(f"🧮 OD MATH CHECK: {roller_count_od.value} % 2 = {modulo_result}")
            print(f"🔢 OD IS ODD: {is_odd}")
            
            if is_odd:
                print(f"✅ OD DECISION: Roller #{roller_count_od.value} (ODD) -> ACCEPT")
                print(f"📤 OD SENDING: ('accept_od', None) [WILL USE BIT 3 - SWAPPED]")
                command_queue.put(('accept_od', None))
                print(f"✅ OD COMMAND SENT")
            else:
                print(f"❌ OD DECISION: Roller #{roller_count_od.value} (EVEN) -> REJECT")
                print(f"📤 OD SENDING: ('reject_od', None) [WILL USE BIT 2 - SWAPPED]")
                command_queue.put(('reject_od', None))
                print(f"✅ OD COMMAND SENT")
            
            print(f"🔄 OD SUMMARY: Roller {roller_count_od.value} -> {'ACCEPT' if is_odd else 'REJECT'}")
            print(f"🔧 HW FIX: Using {'bit 3' if is_odd else 'bit 2'} (swapped from normal)")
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

    print("🔧 HARDWARE FIX VERSION - Bigface-OD-1-0-1 (Alternate Both)")
    print("🔄 This version swaps ALL accept/reject bits to address potential hardware wiring issues")
    print("🔵 BF Accept commands will use bit 1 (instead of bit 0)")
    print("🔵 BF Reject commands will use bit 0 (instead of bit 1)")
    print("🟠 OD Accept commands will use bit 3 (instead of bit 2)")
    print("🟠 OD Reject commands will use bit 2 (instead of bit 3)")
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