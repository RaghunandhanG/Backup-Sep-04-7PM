import time
import snap7
from snap7.util import set_bool, get_bool
from multiprocessing import Process, Manager, Queue
from snap7 import client
from snap7.type import Areas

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
                    print(f"\n🔧 PLC Processing command: '{command}'")
                    
                    if command == 'accept_bigface':
                        print("🟢 Executing BIGFACE ACCEPT command...")
                        trigger_accept_slot(plc_client, db_number, byte_index=1, bool_index=0)
                    elif command == 'reject_bigface':
                        print("🔴 Executing BIGFACE REJECT command...")
                        trigger_reject_slot(plc_client, db_number, byte_index=1, bool_index=1)
                    elif command == 'accept_od':
                        print("🟢 Executing OD ACCEPT command...")
                        # SWAPPED: Was bit 2, now bit 3 (in case wiring is reversed)
                        trigger_accept_slot(plc_client, db_number, byte_index=1, bool_index=3)
                    elif command == 'reject_od':
                        print("🔴 Executing OD REJECT command...")
                        print("⚠️  CRITICAL: This should REJECT the OD roller!")
                        print("🔄 FIXED VERSION: Using bit 2 instead of bit 3 for OD reject")
                        # SWAPPED: Was bit 3, now bit 2 (in case wiring is reversed)
                        trigger_reject_slot(plc_client, db_number, byte_index=1, bool_index=2)
                    else:
                        print(f"❓ Unknown command: {command}")
                except Exception as e:
                    print(f"⚠️ PLC Communication: Error handling command: {e}")
                    
                print("🔄 Command processing completed\n")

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
    Always rejects rollers (All Reject OD pattern).
    """
    detected_od = False

    print("🚀 OD Control: Starting ALL REJECT pattern (FIXED VERSION)")
    print("🔴 OD Pattern: ALL rollers should be REJECTED")
    print("🔧 USING SWAPPED BITS: OD Accept=bit3, OD Reject=bit2")

    while True:
        od_triggered = shared_data.get('od', False)

        if od_triggered and not detected_od:
            detected_od = True
            roller_count_od.value += 1
            
            print(f"\n🎯 ===== OD ROLLER #{roller_count_od.value} DETECTED =====")
            print(f"❌ OD Pattern: ALL REJECT -> Sending REJECT command")
            print(f"🔴 OD Slot: Roller #{roller_count_od.value} -> REJECT (All Reject Pattern)")
            
            # CRITICAL: This should ALWAYS reject for this pattern
            print("📤 Sending 'reject_od' command to PLC...")
            command_queue.put(('reject_od', None))
            print("✅ 'reject_od' command sent to queue")
            print("=" * 50)
        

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

    print("🚀 FIXED VERSION: All Accept BF & All Reject OD")
    print("🔧 Change: Swapped OD accept/reject bits")
    print("   - OD Accept: bit 1.3 (was 1.2)")  
    print("   - OD Reject: bit 1.2 (was 1.3)")
    print("=" * 50)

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