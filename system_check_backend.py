"""
System Check Backend Module - Enhanced Pattern Management

This module provides PLC communication and control logic for the system check functionality.
It implements different testing modes (All Accept, All Reject, Alternate) for both OD and BigFace
inspection systems with proper pattern switching and process management.

Key Features:
- Proper pattern switching with process cleanup
- All pattern combinations support (9 total combinations)
- Enhanced thread management and error handling
- Real-time pattern application without restart

Author: WelVision System
Date: 2025-01-14
Version: 2.0 - Enhanced Pattern Management
"""

import time
import threading
from queue import Queue, Empty
from typing import Dict, Any, Optional, Callable
import logging
from multiprocessing import Manager

# Configure logging for system check operations
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

try:
    import snap7
    from snap7.util import set_bool, get_bool
    from snap7 import client
    from snap7.type import Areas
    from plc_signal_logger import plc_logger  # Import PLC signal logger
    SNAP7_AVAILABLE = True
except ImportError:
    logger.warning("snap7 library not available. PLC communication will be simulated.")
    SNAP7_AVAILABLE = False


class PatternProcessManager:
    """
    Manages individual pattern processes with proper lifecycle control.
    
    Each pattern combination gets its own process manager to ensure clean
    switching between patterns without interference.
    """
    
    def __init__(self, pattern_name: str, od_mode: str, bf_mode: str):
        """
        Initialize pattern process manager.
        
        Args:
            pattern_name: Descriptive name for the pattern
            od_mode: OD inspection mode ('all_accept', 'all_reject', 'alternate', 'disabled')
            bf_mode: BF inspection mode ('all_accept', 'all_reject', 'alternate', 'disabled')
        """
        self.pattern_name = pattern_name
        self.od_mode = od_mode
        self.bf_mode = bf_mode
        self.processes = {}
        self.is_active = False
        
        # Pattern-specific counters
        self.od_counter = 0
        self.bf_counter = 0
        self.counter_lock = threading.Lock()
        
        logger.info(f"🔧 Pattern Manager '{pattern_name}' initialized: OD={od_mode}, BF={bf_mode}")
    
    def start_pattern_processes(self, shared_data, command_queue, shutdown_event, plc_ready_event):
        """
        Start processes for this specific pattern combination.
        
        Args:
            shared_data: Shared data dictionary for sensor states
            command_queue: Queue for PLC commands
            shutdown_event: Event to signal shutdown
            plc_ready_event: Event indicating PLC readiness
        """
        try:
            if self.is_active:
                logger.warning(f"⚠️ Pattern '{self.pattern_name}' already active")
                return True
            
            logger.info(f"🚀 Starting pattern processes for '{self.pattern_name}'")
            
            # Start OD control process if enabled
            if self.od_mode != 'disabled':
                od_thread = threading.Thread(
                    target=self._od_pattern_control,
                    args=(shared_data, command_queue, shutdown_event, plc_ready_event),
                    daemon=True,
                    name=f"OD-{self.pattern_name}"
                )
                od_thread.start()
                self.processes['od_control'] = od_thread
                logger.info(f"✅ OD control started for pattern '{self.pattern_name}' - Mode: {self.od_mode}")
            
            # Start BF control process if enabled  
            if self.bf_mode != 'disabled':
                bf_thread = threading.Thread(
                    target=self._bf_pattern_control,
                    args=(shared_data, command_queue, shutdown_event, plc_ready_event),
                    daemon=True,
                    name=f"BF-{self.pattern_name}"
                )
                bf_thread.start()
                self.processes['bf_control'] = bf_thread
                logger.info(f"✅ BF control started for pattern '{self.pattern_name}' - Mode: {self.bf_mode}")
            
            self.is_active = True
            logger.info(f"🎯 Pattern '{self.pattern_name}' fully activated")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error starting pattern processes for '{self.pattern_name}': {e}")
            self.stop_pattern_processes()
            return False
    
    def stop_pattern_processes(self):
        """
        Stop all processes for this pattern.
        """
        try:
            if not self.is_active:
                return
            
            logger.info(f"🛑 Stopping pattern processes for '{self.pattern_name}'")
            
            # Stop all processes
            for process_name, process in self.processes.items():
                if process and process.is_alive():
                    logger.info(f"🔄 Stopping {process_name} for pattern '{self.pattern_name}'")
                    # Processes will stop when shutdown_event is set by parent
            
            # Clear processes dict
            self.processes.clear()
            self.is_active = False
            
            logger.info(f"✅ Pattern '{self.pattern_name}' processes stopped")
            
        except Exception as e:
            logger.error(f"❌ Error stopping pattern processes for '{self.pattern_name}': {e}")
    
    def _od_pattern_control(self, shared_data, command_queue, shutdown_event, plc_ready_event):
        """
        OD control logic specific to this pattern.
        
        Args:
            shared_data: Shared sensor data
            command_queue: PLC command queue
            shutdown_event: Shutdown coordination event
            plc_ready_event: PLC ready event
        """
        try:
            detected_od = False
            logger.info(f"🔍 OD Control [{self.pattern_name}]: Starting in {self.od_mode} mode")
            
            # Wait for PLC to be ready
            if not plc_ready_event.wait(timeout=10.0):
                logger.error(f"❌ OD Control [{self.pattern_name}]: Timeout waiting for PLC ready")
                return
            
            logger.info(f"✅ OD Control [{self.pattern_name}]: PLC ready - Starting control logic")
            
            while not shutdown_event.is_set():
                try:
                    # Get sensor state safely
                    od_triggered = shared_data.get('od_presence', False)
                    
                    if od_triggered and not detected_od:
                        detected_od = True
                        
                        with self.counter_lock:
                            self.od_counter += 1
                            counter_value = self.od_counter
                        
                        logger.info(f"🔍 OD [{self.pattern_name}]: Roller #{counter_value} detected")
                        
                        # Apply pattern-specific logic
                        self._apply_od_pattern_logic(command_queue, counter_value)
                    
                    elif not od_triggered:
                        detected_od = False
                    
                    time.sleep(0.05)  # 50ms cycle time
                    
                except Exception as e:
                    logger.error(f"❌ OD Control [{self.pattern_name}] error: {e}")
                    break
                    
        except Exception as e:
            logger.error(f"❌ OD Control [{self.pattern_name}]: Unexpected error: {e}")
        finally:
            logger.info(f"🔄 OD Control [{self.pattern_name}]: Thread ending")
    
    def _bf_pattern_control(self, shared_data, command_queue, shutdown_event, plc_ready_event):
        """
        BF control logic specific to this pattern.
        
        Args:
            shared_data: Shared sensor data
            command_queue: PLC command queue
            shutdown_event: Shutdown coordination event
            plc_ready_event: PLC ready event
        """
        try:
            detected_bf = False
            logger.info(f"🔍 BF Control [{self.pattern_name}]: Starting in {self.bf_mode} mode")
            
            # Wait for PLC to be ready
            if not plc_ready_event.wait(timeout=10.0):
                logger.error(f"❌ BF Control [{self.pattern_name}]: Timeout waiting for PLC ready")
                return
            
            logger.info(f"✅ BF Control [{self.pattern_name}]: PLC ready - Starting control logic")
            
            while not shutdown_event.is_set():
                try:
                    # Get sensor state safely
                    bf_triggered = shared_data.get('bigface', False)
                    
                    if bf_triggered and not detected_bf:
                        detected_bf = True
                        
                        with self.counter_lock:
                            self.bf_counter += 1
                            counter_value = self.bf_counter
                        
                        logger.info(f"🔍 BF [{self.pattern_name}]: Roller #{counter_value} detected")
                        
                        # Apply pattern-specific logic
                        self._apply_bf_pattern_logic(command_queue, counter_value)
                    
                    elif not bf_triggered:
                        detected_bf = False
                    
                    time.sleep(0.05)  # 50ms cycle time
                    
                except Exception as e:
                    logger.error(f"❌ BF Control [{self.pattern_name}] error: {e}")
                    break
                    
        except Exception as e:
            logger.error(f"❌ BF Control [{self.pattern_name}]: Unexpected error: {e}")
        finally:
            logger.info(f"🔄 BF Control [{self.pattern_name}]: Thread ending")
    
    def _apply_od_pattern_logic(self, command_queue, counter_value):
        """
        Apply OD pattern-specific decision logic.
        
        Args:
            command_queue: PLC command queue
            counter_value: Current roller counter value
            
        Returns:
            str: Decision made ('ACCEPT' or 'REJECT')
        """
        if self.od_mode == 'all_accept':
            logger.info(f"✅ OD [{self.pattern_name}]: ACCEPT (all accept mode)")
            command_queue.put(('accept_od', None))
            return 'ACCEPT'
        elif self.od_mode == 'all_reject':
            logger.info(f"❌ OD [{self.pattern_name}]: REJECT (all reject mode)")
            command_queue.put(('reject_od', None))
            return 'REJECT'
        elif self.od_mode == 'alternate':
            if counter_value % 2 == 1:
                logger.info(f"✅ OD [{self.pattern_name}]: ACCEPT (alternate #{counter_value})")
                command_queue.put(('accept_od', None))
                return 'ACCEPT'
            else:
                logger.info(f"❌ OD [{self.pattern_name}]: REJECT (alternate #{counter_value})")
                command_queue.put(('reject_od', None))
                return 'REJECT'
        return 'UNKNOWN'
    
    def _apply_bf_pattern_logic(self, command_queue, counter_value):
        """
        Apply BF pattern-specific decision logic.
        
        Args:
            command_queue: PLC command queue
            counter_value: Current roller counter value
            
        Returns:
            str: Decision made ('ACCEPT' or 'REJECT')
        """
        if self.bf_mode == 'all_accept':
            logger.info(f"✅ BF [{self.pattern_name}]: ACCEPT (all accept mode)")
            command_queue.put(('accept_bigface', None))
            return 'ACCEPT'
        elif self.bf_mode == 'all_reject':
            logger.info(f"❌ BF [{self.pattern_name}]: REJECT (all reject mode)")
            command_queue.put(('reject_bigface', None))
            return 'REJECT'
        elif self.bf_mode == 'alternate':
            if counter_value % 2 == 1:
                logger.info(f"✅ BF [{self.pattern_name}]: ACCEPT (alternate #{counter_value})")
                command_queue.put(('accept_bigface', None))
                return 'ACCEPT'
            else:
                logger.info(f"❌ BF [{self.pattern_name}]: REJECT (alternate #{counter_value})")
                command_queue.put(('reject_bigface', None))
                return 'REJECT'
        return 'UNKNOWN'
    
    def get_pattern_status(self):
        """Get current status of this pattern manager."""
        return {
            'pattern_name': self.pattern_name,
            'od_mode': self.od_mode,
            'bf_mode': self.bf_mode,
            'is_active': self.is_active,
            'active_processes': list(self.processes.keys()),
            'od_counter': self.od_counter,
            'bf_counter': self.bf_counter
        }


class SystemCheckBackend:
    """
    Enhanced backend controller for system check functionality with proper pattern management.
    
    Manages PLC communication, sensor monitoring, and automated testing patterns
    for OD and BigFace inspection systems with seamless pattern switching capability.
    """
    
    # Define all available pattern combinations
    PATTERN_COMBINATIONS = {
        'all_accept_both': ('all_accept', 'all_accept'),
        'all_accept_od_all_reject_bf': ('all_accept', 'all_reject'),
        'all_accept_od_alternate_bf': ('all_accept', 'alternate'),
        'all_reject_od_all_accept_bf': ('all_reject', 'all_accept'),
        'all_reject_both': ('all_reject', 'all_reject'),
        'all_reject_od_alternate_bf': ('all_reject', 'alternate'),
        'alternate_od_all_accept_bf': ('alternate', 'all_accept'),
        'alternate_od_all_reject_bf': ('alternate', 'all_reject'),
        'alternate_both': ('alternate', 'alternate'),
    }
    
    def __init__(self, app_instance):
        """
        Initialize the enhanced system check backend.
        
        Args:
            app_instance: Reference to the main application instance
        """
        self.app = app_instance
        
        # PLC Configuration
        self.plc_config = {
            'ip': "172.17.8.17",
            'rack': 0,
            'slot': 1,
            'db_number': 86
        }
        
        # System state management
        self.manual_mode_active = False
        self.current_pattern_manager = None
        self.current_pattern_key = None
        
        # Core system threads (PLC communication, etc.)
        self.system_threads = {}
        
        # Shared data using thread-safe structures
        self.shared_data = Manager().dict()
        self.data_lock = threading.RLock()  # Reentrant lock for shared data
        
        # Communication using thread-safe queue
        self.command_queue = Queue()
        
        # Shutdown coordination using threading events
        self.shutdown_event = threading.Event()
        self.plc_ready_event = threading.Event()
        
        # Current active modes (for compatibility)
        self.od_mode = 'disabled'
        self.bf_mode = 'disabled'
        
        # Status callback for UI updates
        self.status_callback = None
        
        # Sensor-based counting system
        self.sensor_counts = {
            'bf_presence': 0,
            'bf_accept': 0,
            'bf_reject': 0,
            'od_presence': 0,
            'od_accept': 0,
            'od_reject': 0
        }
        
        # Previous sensor states for edge detection
        self.previous_sensor_states = {
            'bigface_presence': False,
            'od_presence': False,
            'bf_accept_signal': False,
            'bf_reject_signal': False,
            'od_accept_signal': False,
            'od_reject_signal': False
        }
        
        # System check tab reference for counting updates
        self.system_check_tab = None
        
        # Initialize shared data
        self.shared_data.update({
            'bigface_presence': False,
            'bigface': False,
            'od_presence': False,
            'od': False,
            'plc_ready': False,
            'plc_connected': False
        })
        
        logger.info("🔧 System Check Backend v2.0 initialized with enhanced pattern management")
        logger.info(f"📋 Available pattern combinations: {len(self.PATTERN_COMBINATIONS)}")
        for key, (od, bf) in self.PATTERN_COMBINATIONS.items():
            logger.info(f"   • {key}: OD({od}) + BF({bf})")
    
    def set_status_callback(self, callback: Callable[[str, str], None]):
        """
        Set callback function for status updates.
        
        Args:
            callback: Function that takes (component, status) parameters
        """
        self.status_callback = callback
    
    def enable_manual_mode(self) -> bool:
        """
        Enable manual mode and stop normal inspection processes.
        
        Returns:
            bool: True if manual mode was successfully enabled
        """
        try:
            logger.info("🔄 Enabling enhanced manual mode with pattern management...")
            
            # Stop normal inspection processes
            self._stop_normal_inspection()
            
            # Clean up any existing pattern and threads
            self._stop_current_pattern()
            self._stop_all_threads()
            
            # Reset events and shared data
            self.shutdown_event.clear()
            self.plc_ready_event.clear()
            
            with self.data_lock:
                self.shared_data.update({
                    'bigface': False,
                    'od': False,
                    'bigface_presence': False,
                    'od_presence': False,
                    'plc_ready': False,
                })
            
            # Clear command queue
            while not self.command_queue.empty():
                try:
                    self.command_queue.get_nowait()
                except Empty:
                    break
            
            logger.info("✅ System cleaned up - Starting PLC communication")
            
            # Start PLC communication thread FIRST
            self._start_plc_communication()
            
            # Wait for PLC to be ready
            logger.info("⏳ Waiting for PLC initialization...")
            if not self._wait_for_plc_ready():
                logger.error("❌ PLC initialization failed")
                self._stop_all_threads()
                return False
            
            self.manual_mode_active = True
            logger.info("✅ Enhanced manual mode enabled successfully")
            
            if self.status_callback:
                self.status_callback("system", "Enhanced manual mode enabled - Ready for pattern selection")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Error enabling enhanced manual mode: {e}")
            # Clean up on failure
            self._stop_all_threads()
            return False
    
    def disable_manual_mode(self) -> bool:
        """
        Disable manual mode and restore normal inspection processes.
        
        Returns:
            bool: True if manual mode was successfully disabled
        """
        try:
            logger.info("🔄 Disabling enhanced manual mode...")
            
            # Stop current pattern and all threads
            self._stop_current_pattern()
            self._stop_all_threads()
            
            # Reset modes
            self.od_mode = 'disabled'
            self.bf_mode = 'disabled'
            self.current_pattern_key = None
            
            # Restart normal inspection threads
            self._start_normal_inspection()
            
            self.manual_mode_active = False
            logger.info("✅ Enhanced manual mode disabled successfully")
            
            if self.status_callback:
                self.status_callback("system", "Auto mode restored")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Error disabling enhanced manual mode: {e}")
            return False
    
    def apply_pattern_combination(self, pattern_key: str) -> bool:
        """
        Apply a specific pattern combination by key.
        
        Args:
            pattern_key: Key from PATTERN_COMBINATIONS dict
            
        Returns:
            bool: True if pattern was applied successfully
        """
        if not self.manual_mode_active:
            logger.warning("⚠️ Cannot apply pattern: Manual mode not active")
            return False
        
        if pattern_key not in self.PATTERN_COMBINATIONS:
            logger.error(f"❌ Invalid pattern key: {pattern_key}")
            return False
        
        try:
            od_mode, bf_mode = self.PATTERN_COMBINATIONS[pattern_key]
            logger.info(f"🎯 Applying pattern combination '{pattern_key}': OD={od_mode}, BF={bf_mode}")
            
            # Stop current pattern if active
            self._stop_current_pattern()
            
            # Create new pattern manager
            pattern_manager = PatternProcessManager(
                pattern_name=pattern_key,
                od_mode=od_mode, 
                bf_mode=bf_mode
            )
            
            # Start the pattern processes
            success = pattern_manager.start_pattern_processes(
                shared_data=self.shared_data,
                command_queue=self.command_queue,
                shutdown_event=self.shutdown_event,
                plc_ready_event=self.plc_ready_event
            )
            
            if success:
                self.current_pattern_manager = pattern_manager
                self.current_pattern_key = pattern_key
                self.od_mode = od_mode
                self.bf_mode = bf_mode
                
                logger.info(f"✅ Pattern combination '{pattern_key}' applied successfully")
                
                if self.status_callback:
                    self.status_callback("system", f"Pattern '{pattern_key}' active - OD:{od_mode}, BF:{bf_mode}")
                
                return True
            else:
                logger.error(f"❌ Failed to start processes for pattern '{pattern_key}'")
                return False
                
        except Exception as e:
            logger.error(f"❌ Error applying pattern combination '{pattern_key}': {e}")
            return False

    def set_od_mode(self, mode: str) -> bool:
        """
        Set OD inspection mode (legacy compatibility method).
        
        This method is kept for backward compatibility but internally
        manages pattern combinations properly.
        
        Args:
            mode: 'all_accept', 'all_reject', 'alternate', or 'disabled'
            
        Returns:
            bool: True if mode was set successfully
        """
        if not self.manual_mode_active:
            logger.warning("⚠️ Cannot set OD mode: Manual mode not active")
            return False
        
        try:
            # Find appropriate pattern combination
            current_bf = self.bf_mode if self.bf_mode != 'disabled' else 'all_accept'
            
            if mode == 'disabled':
                # Stop current pattern
                self._stop_current_pattern()
                self.od_mode = 'disabled'
                logger.info("✅ OD mode disabled")
            return True
            
            # Find matching pattern combination
            pattern_key = None
            for key, (od, bf) in self.PATTERN_COMBINATIONS.items():
                if od == mode and bf == current_bf:
                    pattern_key = key
                    break
            
            if pattern_key:
                return self.apply_pattern_combination(pattern_key)
            else:
                logger.error(f"❌ No pattern combination found for OD:{mode}, BF:{current_bf}")
                return False
            
        except Exception as e:
            logger.error(f"❌ Error setting OD mode: {e}")
            return False
    
    def set_bf_mode(self, mode: str) -> bool:
        """
        Set BigFace inspection mode (legacy compatibility method).
        
        This method is kept for backward compatibility but internally
        manages pattern combinations properly.
        
        Args:
            mode: 'all_accept', 'all_reject', 'alternate', or 'disabled'
            
        Returns:
            bool: True if mode was set successfully
        """
        if not self.manual_mode_active:
            logger.warning("⚠️ Cannot set BF mode: Manual mode not active")
            return False
        
        try:
            # Find appropriate pattern combination
            current_od = self.od_mode if self.od_mode != 'disabled' else 'all_accept'
            
            if mode == 'disabled':
                # Stop current pattern
                self._stop_current_pattern()
                self.bf_mode = 'disabled'
                logger.info("✅ BF mode disabled")
                return True
            
            # Find matching pattern combination
            pattern_key = None
            for key, (od, bf) in self.PATTERN_COMBINATIONS.items():
                if od == current_od and bf == mode:
                    pattern_key = key
                    break
            
            if pattern_key:
                return self.apply_pattern_combination(pattern_key)
            else:
                logger.error(f"❌ No pattern combination found for OD:{current_od}, BF:{mode}")
                return False
            
        except Exception as e:
            logger.error(f"❌ Error setting BF mode: {e}")
            return False
    
    def apply_pattern(self) -> bool:
        """
        Apply the current pattern combination (legacy compatibility method).
        
        Returns:
            bool: True if pattern was applied successfully
        """
        if not self.manual_mode_active:
            logger.warning("⚠️ Cannot apply pattern: Manual mode not active")
            return False
        
        try:
            if self.current_pattern_key:
                logger.info(f"✅ Pattern '{self.current_pattern_key}' is already active and applied")
                return True
            else:
                logger.warning("⚠️ No pattern selected to apply")
                return False
                
        except Exception as e:
            logger.error(f"❌ Error applying pattern: {e}")
            return False
            
    def _stop_current_pattern(self):
        """
        Stop the currently active pattern processes.
        """
        try:
            if self.current_pattern_manager:
                logger.info(f"🛑 Stopping current pattern: {self.current_pattern_key}")
                
                # Signal shutdown to all pattern processes
                self.shutdown_event.set()
                
                # Stop pattern processes
                self.current_pattern_manager.stop_pattern_processes()
                
                # Wait briefly for clean shutdown
                time.sleep(0.2)
                
                # Clear shutdown event for next pattern
                self.shutdown_event.clear()
                
                self.current_pattern_manager = None
                self.current_pattern_key = None
                
                logger.info("✅ Current pattern stopped successfully")
            
        except Exception as e:
            logger.error(f"❌ Error stopping current pattern: {e}")
    
    def get_system_status(self) -> Dict[str, Any]:
        """
        Get current system status including pattern information.
        
        Returns:
            dict: Enhanced system status information
        """
        status = {
            'manual_mode_active': self.manual_mode_active,
            'current_pattern': self.current_pattern_key,
            'od_mode': self.od_mode,
            'bf_mode': self.bf_mode,
            'sensor_status': dict(self.shared_data) if self.shared_data else {},
            'active_system_threads': list(self.system_threads.keys()),
            'available_patterns': list(self.PATTERN_COMBINATIONS.keys())
        }
        
        if self.current_pattern_manager:
            status['pattern_status'] = self.current_pattern_manager.get_pattern_status()
        
        return status

    def get_available_patterns(self) -> Dict[str, tuple]:
        """
        Get all available pattern combinations.
        
        Returns:
            dict: Dictionary of pattern_key -> (od_mode, bf_mode)
        """
        return self.PATTERN_COMBINATIONS.copy()
    
    def emergency_stop(self) -> bool:
        """
        Emergency stop all processes and return to safe state.
        
        Returns:
            bool: True if emergency stop was successful
        """
        try:
            logger.warning("🚨 EMERGENCY STOP initiated")
            
            # Stop current pattern immediately
            self._stop_current_pattern()
            
            # Stop all threads immediately
            self._stop_all_threads()
            
            # Reset all modes
            self.od_mode = 'disabled'
            self.bf_mode = 'disabled'
            self.manual_mode_active = False
            self.current_pattern_key = None
            
            # Restart normal inspection
            self._start_normal_inspection()
            
            logger.info("✅ Emergency stop completed")
            
            if self.status_callback:
                self.status_callback("system", "Emergency stop - Auto mode restored")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Error during emergency stop: {e}")
            return False
    
    def _stop_normal_inspection(self):
        """Stop normal inspection threads."""
        try:
            if hasattr(self.app, 'inspection_running') and self.app.inspection_running:
                # Stop inspection via the main app
                if hasattr(self.app, 'stop_inspection'):
                    self.app.stop_inspection()
                else:
                    self.app.inspection_running = False
                
                logger.info("🔄 Normal inspection threads stopped")
        except Exception as e:
            logger.error(f"❌ Error stopping normal inspection: {e}")
    
    def _start_normal_inspection(self):
        """Start normal inspection threads."""
        try:
            if hasattr(self.app, 'start_inspection'):
                self.app.start_inspection()
                logger.info("🔄 Normal inspection threads started")
        except Exception as e:
            logger.error(f"❌ Error starting normal inspection: {e}")
    
    def _wait_for_plc_ready(self, timeout: float = 10.0) -> bool:
        """
        Wait for PLC to be ready using threading events.
        
        Args:
            timeout: Maximum time to wait in seconds
            
        Returns:
            bool: True if PLC is ready within timeout
        """
        try:
            # Wait for PLC ready event with timeout
            if self.plc_ready_event.wait(timeout=timeout):
                logger.info("✅ PLC is ready")
                return True
            else:
                logger.error("❌ Timeout waiting for PLC ready")
                return False
                
        except Exception as e:
            logger.error(f"❌ Error waiting for PLC ready: {e}")
            return False
    
    def _start_plc_communication(self):
        """Start PLC communication thread."""
        try:
            if SNAP7_AVAILABLE:
                plc_thread = threading.Thread(
                    target=self._plc_communication_thread,
                    args=(
                        self.plc_config['ip'],
                        self.plc_config['rack'],
                        self.plc_config['slot'],
                        self.plc_config['db_number']
                    ),
                    daemon=True,
                    name="PLC-Communication"
                )
                plc_thread.start()
                self.system_threads['plc_communication'] = plc_thread
                logger.info("✅ PLC communication thread started")
            else:
                # Start simulated PLC communication
                sim_thread = threading.Thread(
                    target=self._simulated_plc_thread,
                    daemon=True,
                    name="PLC-Simulation"
                )
                sim_thread.start()
                self.system_threads['plc_simulation'] = sim_thread
                logger.info("✅ Simulated PLC communication started")
                
        except Exception as e:
            logger.error(f"❌ Error starting PLC communication: {e}")
    
    def _stop_thread(self, thread_name: str):
        """
        Stop a specific thread by name.
        
        Args:
            thread_name: Name of thread to stop
        """
        try:
            if thread_name in self.system_threads:
                thread = self.system_threads[thread_name]
                if thread and thread.is_alive():
                    logger.info(f"🔄 Stopping thread: {thread_name}")
                    # Threads will stop when shutdown_event is set
                del self.system_threads[thread_name]
                logger.info(f"✅ Thread {thread_name} stopped")
        except Exception as e:
            logger.error(f"❌ Error stopping thread {thread_name}: {e}")

    def _stop_all_threads(self):
        """
        Stop all system threads and clean up.
        """
        try:
            logger.info("🛑 Stopping all system threads...")
            
            # Signal shutdown to all threads
            self.shutdown_event.set()
            
            # Wait for threads to stop gracefully
            threads_to_stop = list(self.system_threads.items())
            for thread_name, thread in threads_to_stop:
                if thread and thread.is_alive():
                    logger.info(f"⏳ Waiting for {thread_name} to stop...")
                    thread.join(timeout=2.0)  # Wait up to 2 seconds
                if thread.is_alive():
                        logger.warning(f"⚠️ Thread {thread_name} did not stop gracefully")
            
            # Clear threads dict
            self.system_threads.clear()
            
            # Reset shutdown event for next use
            self.shutdown_event.clear()
            
            logger.info("✅ All system threads stopped")
                    
        except Exception as e:
            logger.error(f"❌ Error stopping all threads: {e}")

    def _simulated_plc_thread(self):
        """
        Simulated PLC thread for testing when snap7 is not available.
        """
        try:
            logger.info("🔄 Starting simulated PLC communication...")
            
            # Simulate PLC connection delay
            time.sleep(1.0)
            
            # Set PLC ready
            with self.data_lock:
                self.shared_data['plc_ready'] = True
                self.shared_data['plc_connected'] = True
            
            self.plc_ready_event.set()
            logger.info("✅ Simulated PLC ready")
            
            # Simulate sensor readings
            counter = 0
            while not self.shutdown_event.is_set():
                try:
                    # Simulate sensor triggers every 2 seconds for testing
                    if counter % 40 == 0:  # Every 2 seconds (40 * 0.05s)
                        with self.data_lock:
                            # Simulate BigFace sensor
                            self.shared_data['bigface'] = True
                            self.shared_data['bigface_presence'] = True
                        
                        # Reset after brief period
                        time.sleep(0.1)
                        with self.data_lock:
                            self.shared_data['bigface'] = False
                            self.shared_data['bigface_presence'] = False
                    
                    if counter % 50 == 0:  # Every 2.5 seconds
                        with self.data_lock:
                            # Simulate OD sensor
                            self.shared_data['od'] = True
                            self.shared_data['od_presence'] = True
                        
                        # Reset after brief period
                        time.sleep(0.1)
                        with self.data_lock:
                            self.shared_data['od'] = False
                            self.shared_data['od_presence'] = False
                    
                    # Process commands from queue
                    try:
                        while not self.command_queue.empty():
                            try:
                                command, params = self.command_queue.get_nowait()
                                logger.info(f"🔧 Simulated PLC: Processing command '{command}'")
                            except Empty:
                                break
                    except Exception as e:
                        logger.error(f"❌ Simulated PLC command processing error: {e}")
                    
                    counter += 1
                    time.sleep(0.05)
                    
                except KeyboardInterrupt:
                    logger.info("🔄 Simulated PLC: KeyboardInterrupt received")
                except Exception as e:
                    logger.error(f"❌ Simulated PLC error: {e}")
        except Exception as e:
            logger.error(f"❌ Simulated PLC fatal error: {e}")
        finally:
            logger.info("🔄 Simulated PLC thread ending")

    def __del__(self):
        """
        Cleanup when backend is destroyed.
        """
        try:
            logger.info("🔄 SystemCheckBackend cleanup starting...")
            self._stop_current_pattern()
            self._stop_all_threads()
            logger.info("✅ SystemCheckBackend cleanup completed")
        except Exception as e:
            logger.error(f"❌ Error during SystemCheckBackend cleanup: {e}")

    def set_system_check_tab_reference(self, system_check_tab):
        """
        Set reference to system check tab for counter updates.
        
        Args:
            system_check_tab: Reference to SystemCheckTab instance
        """
        self.system_check_tab = system_check_tab
        logger.info("✅ System check tab reference set for enhanced counting")

    def update_sensor_counts_from_signals(self, signal_type: str):
        """
        Update sensor-based counts from PLC signals.
        Enhanced for pattern-aware counting.
        
        Args:
            signal_type: Type of signal ('bf_presence', 'bf_accept', 'bf_reject', 'od_presence', 'od_accept', 'od_reject')
        """
        try:
            pattern_info = f"[{self.current_pattern_key}]" if self.current_pattern_key else "[Auto]"
            
            if signal_type in self.sensor_counts:
                self.sensor_counts[signal_type] += 1
                logger.info(f"📊 Sensor Count {pattern_info}: {signal_type} = {self.sensor_counts[signal_type]}")
                
                # Update system check tab if available
                if self.system_check_tab:
                    self._update_system_check_counts(signal_type)
                    
        except Exception as e:
            logger.error(f"❌ Error updating sensor counts: {e}")
    
    def _update_system_check_counts(self, signal_type: str):
        """
        Update system check tab counters based on sequential inspection workflow.
        Enhanced for pattern management support.
        
        Args:
            signal_type: Type of signal that triggered the update
        """
        try:
            pattern_info = f"[{self.current_pattern_key}]" if self.current_pattern_key else "[Auto]"
            
            if signal_type == 'bf_presence':
                # BF presence detected - this is the overall roller count (first inspection stage)
                self.system_check_tab.bf_total_processed += 1
                self.system_check_tab.update_bf_counter()
                logger.info(f"📊 {pattern_info} Roller #{self.system_check_tab.bf_total_processed} entered BF inspection")
                
            elif signal_type == 'bf_accept':
                # BF accept signal - roller passes BF and continues to OD
                self.system_check_tab.bf_total_accepted += 1
                self.system_check_tab.update_bf_counter()
                logger.info(f"📊 {pattern_info} BF Accepted: {self.system_check_tab.bf_total_accepted} (continues to OD inspection)")
                
            elif signal_type == 'bf_reject':
                # BF reject signal - roller is rejected, no OD inspection needed
                self.system_check_tab.bf_total_rejected += 1
                self.system_check_tab.update_bf_counter()
                logger.info(f"📊 {pattern_info} BF Rejected: {self.system_check_tab.bf_total_rejected} (roller discarded, no OD inspection)")
                
            elif signal_type == 'od_presence':
                # OD presence detected - count all physical detections
                self.system_check_tab.od_total_processed += 1
                self.system_check_tab.update_od_counter()
                logger.info(f"📊 {pattern_info} OD Inspection: {self.system_check_tab.od_total_processed} (roller detected)")
                
            elif signal_type == 'od_accept':
                # OD accept signal - final acceptance (BF accepted + OD accepted)
                self.system_check_tab.od_total_accepted += 1
                self.system_check_tab.update_od_counter()
                logger.info(f"📊 {pattern_info} Final ACCEPT: {self.system_check_tab.od_total_accepted} (BF✓ + OD✓)")
                
            elif signal_type == 'od_reject':
                # OD reject signal - final rejection (BF accepted but OD rejected)
                self.system_check_tab.od_total_rejected += 1
                self.system_check_tab.update_od_counter()
                logger.info(f"📊 {pattern_info} Final REJECT: {self.system_check_tab.od_total_rejected} (BF✓ + OD✗)")
            else:
                logger.warning(f"⚠️ Unknown signal type in _update_system_check_counts: {signal_type}")
            
        except Exception as e:
            logger.error(f"❌ Error updating system check counts: {e}")
            import traceback
            logger.error(f"❌ Traceback: {traceback.format_exc()}")

    def get_sensor_counts(self) -> Dict[str, int]:
        """
        Get current sensor-based counts.
        
        Returns:
            dict: Current sensor counts with pattern information
        """
        counts = self.sensor_counts.copy()
        counts['current_pattern'] = self.current_pattern_key
        return counts
    
    def reset_sensor_counts(self):
        """
        Reset all sensor-based counts to zero.
        Enhanced with pattern awareness.
        """
        try:
            pattern_info = f"[{self.current_pattern_key}]" if self.current_pattern_key else "[System]"
            
            # Reset sensor counts
            for key in self.sensor_counts:
                self.sensor_counts[key] = 0
            
            # Reset pattern counters if active
            if self.current_pattern_manager:
                with self.current_pattern_manager.counter_lock:
                    self.current_pattern_manager.od_counter = 0
                    self.current_pattern_manager.bf_counter = 0
            
            logger.info(f"🔄 {pattern_info} All sensor counts reset to zero")
                
        except Exception as e:
            logger.error(f"❌ Error resetting sensor counts: {e}")
    
    def _plc_communication_thread(self, plc_ip: str, rack: int, slot: int, db_number: int):
        """
        PLC communication thread with comprehensive error handling.
        
        Handles reading sensor statuses and executing commands.
        Enhanced for pattern management support.
        """
        plc_client = None
        
        try:
            plc_client = snap7.client.Client()
            try:
                plc_client.connect(plc_ip, rack, slot)
                plc_logger.log_connection(plc_ip, rack, slot, db_number, success=True)
                logger.info("🔗 PLC Communication: Connected to PLC")
                
                # Log system check phase
                plc_logger.log_inspection_phase("SYSTEM_CHECK_INIT", "Enhanced system check mode initialization")
                
                # FIRST: Set system ready signals - Lights ON & Application Ready
                SystemCheckBackend._set_system_ready_signals(plc_client, db_number, True)
                
                # Signal that PLC is ready for pattern processes
                with self.data_lock:
                    self.shared_data['plc_ready'] = True
                    self.shared_data['plc_connected'] = True
                
                self.plc_ready_event.set()
                logger.info("🚦 Enhanced PLC initialization complete - Ready for pattern processes")
                
            except Exception as e:
                plc_logger.log_connection(plc_ip, rack, slot, db_number, success=False)
                plc_logger.log_error("CONNECTION", str(e))
                logger.error(f"❌ PLC Communication: Connection error: {e}")
                return
        
            try:
                while not self.shutdown_event.is_set():
                    # Check for shutdown request first
                    if self.shutdown_event.is_set():
                        logger.info("🔄 PLC Communication: Shutdown requested, stopping gracefully")
                        break
                    
                    # Read sensor statuses
                    try:
                        data = plc_client.read_area(Areas.DB, db_number, 0, 2)  # Read 2 bytes to get all sensors
                        
                        # BF Accpt/Reject is used as BF Presence and BF Presence Sensor Position is changed
                        # Read BigFace presence sensor (byte 0, bit 1) - UPDATED MAPPING
                        bigface_presence = get_bool(data, byte_index=0, bool_index=1)
                        
                        # Read BigFace detection sensor (byte 0, bit 2) - UPDATED MAPPING
                        bigface_status = get_bool(data, byte_index=0, bool_index=2)
                        
                        # Read OD detection sensor (byte 0, bit 0) - UPDATED MAPPING
                        od_status = get_bool(data, byte_index=0, bool_index=0)
                        
                        # Read OD presence sensor (byte 1, bit 4) - UNCHANGED
                        od_presence = get_bool(data, byte_index=1, bool_index=4)
                        
                        # Check for BigFace presence sensor activation and log it
                        with self.data_lock:
                            previous_bf_presence = self.shared_data.get('bigface_presence', False)
                            if bigface_presence and not previous_bf_presence:
                                logger.info("🟢 BF PRESENCE SENSOR ACTIVATED - Roller entering BigFace inspection zone")
                                # Update sensor-based count for BF presence
                                self.update_sensor_counts_from_signals('bf_presence')
                            elif not bigface_presence and previous_bf_presence:
                                logger.info("🔴 BF PRESENCE SENSOR DEACTIVATED - Roller left BigFace inspection zone")
                            
                            # Check for OD presence sensor activation and log it
                            previous_od_presence = self.shared_data.get('od_presence', False)
                            if od_presence and not previous_od_presence:
                                logger.info("🟢 OD PRESENCE SENSOR ACTIVATED - Roller entering OD inspection zone")
                                # Update sensor-based count for OD presence
                                self.update_sensor_counts_from_signals('od_presence')
                            elif not od_presence and previous_od_presence:
                                logger.info("🔴 OD PRESENCE SENSOR DEACTIVATED - Roller left OD inspection zone")
                            
                            # Update shared data
                            self.shared_data.update({
                                'bigface_presence': bigface_presence,
                                'bigface': bigface_status,
                                'od_presence': od_presence,
                                'od': od_status
                            })
                        
                    except Exception as e:
                        logger.error(f"❌ PLC Communication: Error reading sensors: {e}")
                    
                    # Handle commands from pattern processes
                    try:
                        while not self.command_queue.empty():
                            try:
                                command, params = self.command_queue.get_nowait()
                                if command == 'accept_bigface':
                                    self._trigger_accept_slot(plc_client, db_number, byte_index=1, bool_index=0)
                                elif command == 'reject_bigface':
                                    self._trigger_reject_slot(plc_client, db_number, byte_index=1, bool_index=1)
                                elif command == 'accept_od':
                                    self._trigger_accept_slot(plc_client, db_number, byte_index=1, bool_index=2)
                                elif command == 'reject_od':
                                    self._trigger_reject_slot(plc_client, db_number, byte_index=1, bool_index=3)
                                else:
                                    logger.warning(f"⚠️ PLC Communication: Unknown command: {command}")
                            except Empty:
                                break
                            except Exception as e:
                                logger.error(f"❌ PLC Communication: Error handling command: {e}")
                    except:
                        pass
                    
                    time.sleep(0.05)  # 50ms cycle time
                    
            except KeyboardInterrupt:
                logger.info("🔄 PLC Communication: KeyboardInterrupt received")
            finally:
                # Turn off system ready signals before disconnecting
                try:
                    if plc_client:
                        SystemCheckBackend._set_system_ready_signals(plc_client, db_number, False)
                        plc_client.disconnect()
                        logger.info("🔗 PLC Communication: Disconnected from PLC")
                except:
                    pass
                    
        except Exception as e:
            logger.error(f"❌ PLC Communication: Unexpected error: {e}")
        finally:
            # Ensure cleanup even if exceptions occur
            try:
                if plc_client:
                    plc_client.disconnect()
            except:
                pass
            logger.info("🔄 PLC Communication: Thread ending")
    
    def _trigger_accept_slot(self, plc_client, db_number: int, byte_index: int, bool_index: int):
        """
        Signal the PLC to accept a roller (open accept slot).
        Enhanced with pattern-aware logging.
        """
        try:
            pattern_info = f"[{self.current_pattern_key}]" if self.current_pattern_key else "[Unknown]"
            logger.info(f"✅ PLC Action {pattern_info}: Triggering ACCEPT slot at byte {byte_index}, bit {bool_index}")
            
            # Determine component type and update sensor counts
            if byte_index == 1 and bool_index == 0:  # BigFace Accept
                logger.info(f"📊 BF ACCEPT SIGNAL {pattern_info}: Updating sensor counts")
                self.update_sensor_counts_from_signals('bf_accept')
            elif byte_index == 1 and bool_index == 2:  # OD Accept
                logger.info(f"📊 OD ACCEPT SIGNAL {pattern_info}: Updating sensor counts")
                self.update_sensor_counts_from_signals('od_accept')
            
            # Log the accept signal activation
            plc_logger.log_write_operation(byte_index, bool_index, True, "accept", hold_time=0.1)
            
            data = bytearray(2)
            set_bool(data, byte_index=byte_index, bool_index=bool_index, value=True)
            plc_client.write_area(Areas.DB, db_number, 0, data)
            
            time.sleep(0.1)  # Hold signal for 100ms
            
            # Log the signal reset
            plc_logger.log_write_operation(byte_index, bool_index, False, "accept_reset")
            
            # Reset signal
            set_bool(data, byte_index=byte_index, bool_index=bool_index, value=False)
            plc_client.write_area(Areas.DB, db_number, 0, data)
            logger.info(f"✅ PLC Action {pattern_info}: Accept slot reset")
            
        except Exception as e:
            plc_logger.log_error("ACCEPT_SLOT", str(e), byte_index, bool_index)
            logger.error(f"❌ PLC Action: Error triggering ACCEPT slot: {e}")
    
    def _trigger_reject_slot(self, plc_client, db_number: int, byte_index: int, bool_index: int):
        """
        Signal the PLC to reject a roller (open reject slot).
        Enhanced with pattern-aware logging.
        """
        try:
            pattern_info = f"[{self.current_pattern_key}]" if self.current_pattern_key else "[Unknown]"
            logger.info(f"❌ PLC Action {pattern_info}: Triggering REJECT slot at byte {byte_index}, bit {bool_index}")
            
            # Determine component type and update sensor counts
            if byte_index == 1 and bool_index == 1:  # BigFace Reject
                logger.info(f"📊 BF REJECT SIGNAL {pattern_info}: Updating sensor counts")
                self.update_sensor_counts_from_signals('bf_reject')
            elif byte_index == 1 and bool_index == 3:  # OD Reject
                logger.info(f"📊 OD REJECT SIGNAL {pattern_info}: Updating sensor counts")
                self.update_sensor_counts_from_signals('od_reject')
            
            # Log the reject signal activation
            plc_logger.log_write_operation(byte_index, bool_index, True, "reject", hold_time=0.1)
            
            data = bytearray(2)
            set_bool(data, byte_index=byte_index, bool_index=bool_index, value=True)
            plc_client.write_area(Areas.DB, db_number, 0, data)
            
            time.sleep(0.1)  # Hold signal for 100ms
            
            # Log the signal reset
            plc_logger.log_write_operation(byte_index, bool_index, False, "reject_reset")
            
            # Reset signal
            set_bool(data, byte_index=byte_index, bool_index=bool_index, value=False)
            plc_client.write_area(Areas.DB, db_number, 0, data)
            logger.info(f"❌ PLC Action {pattern_info}: Reject slot reset")
            
        except Exception as e:
            plc_logger.log_error("REJECT_SLOT", str(e), byte_index, bool_index)
            logger.error(f"❌ PLC Action: Error triggering REJECT slot: {e}")
    
    @staticmethod
    def _set_system_ready_signals(plc_client, db_number: int, ready_state: bool):
        """
        Set system ready signals in PLC for enhanced pattern management.
        
        Args:
            plc_client: Connected PLC client
            db_number: Database number
            ready_state: True to set ready, False to clear ready
        """
        try:
            if SNAP7_AVAILABLE:
                data = plc_client.read_area(Areas.DB, db_number, 0, 2)
                
                # Log system ready signals
                plc_logger.log_system_ready_signals(lights_on=ready_state, app_ready=ready_state)
                plc_logger.log_write_operation(1, 6, ready_state, "system_ready")
                plc_logger.log_write_operation(1, 7, ready_state, "system_ready")
                
                # Set Lights signal (byte 1, bit 6)
                set_bool(data, byte_index=1, bool_index=6, value=ready_state)
                
                # Set Application Ready signal (byte 1, bit 7)
                set_bool(data, byte_index=1, bool_index=7, value=ready_state)
                
                plc_client.write_area(Areas.DB, db_number, 0, data)
                
                status = "ON" if ready_state else "OFF"
                logger.info(f"✅ Enhanced PLC System Ready: Lights {status} & Application Ready {status}")
            else:
                status = "ON" if ready_state else "OFF"
                plc_logger.log_system_ready_signals(lights_on=ready_state, app_ready=ready_state)
                logger.info(f"🔄 Simulated Enhanced PLC System Ready: Lights {status} & Application Ready {status}")
                
        except Exception as e:
            logger.error(f"❌ Enhanced PLC System Ready: Error setting ready signals: {e}")
    
 