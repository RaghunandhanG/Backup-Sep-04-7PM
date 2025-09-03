"""
PLC Signal Logger Module

This module provides comprehensive logging functionality for all PLC signals
being sent to and received from the Siemens S7 PLC using python-snap7.

Features:
- Logs all PLC read/write operations with timestamps
- Displays byte and bool index information
- Shows signal names and descriptions
- Provides clear terminal output formatting
- Tracks signal state changes

Author: WelVision System
Date: 2025-01-14
"""

import time
import logging
from datetime import datetime
from typing import Dict, Any, Optional, Union
from snap7.type import Areas
from snap7.util import set_bool, get_bool


class PLCSignalLogger:
    """
    Comprehensive PLC signal logger that tracks all communication with the PLC.
    
    This class provides detailed logging of all PLC operations including
    read/write operations, signal names, byte/bit locations, and state changes.
    """
    
    def __init__(self, log_to_file: bool = False, log_file_path: str = "plc_signals.log"):
        """
        Initialize the PLC Signal Logger.
        
        Args:
            log_to_file (bool): Whether to log to file in addition to terminal
            log_file_path (str): Path to log file if logging to file
        """
        self.log_to_file = log_to_file
        self.log_file_path = log_file_path
        
        # Signal state tracking for change detection
        self.previous_states = {}
        
        # PLC Memory Map with signal descriptions
        self.signal_map = {
            # Byte 0 - Sensor Input Status (READ ONLY)
            (0, 0): {"name": "BigFace Presence", "description": "BigFace sensor presence detection", "type": "INPUT"},
            (0, 1): {"name": "BigFace Sensor", "description": "BigFace roller detection trigger", "type": "INPUT"},
            (0, 2): {"name": "OD Sensor", "description": "OD roller detection trigger", "type": "INPUT"},
            (0, 3): {"name": "Head Classification Sensor", "description": "Head classification sensor trigger (offset 2.2)", "type": "INPUT"},
            
            # Byte 1 - Control Output Signals (WRITE)
            (1, 0): {"name": "BigFace Accept", "description": "Open BigFace accept slot", "type": "OUTPUT"},
            (1, 1): {"name": "BigFace Reject", "description": "Open BigFace reject slot", "type": "OUTPUT"},
            (1, 2): {"name": "OD Accept", "description": "Open OD accept slot", "type": "OUTPUT"},
            (1, 3): {"name": "OD Reject", "description": "Open OD reject slot", "type": "OUTPUT"},
            (1, 4): {"name": "OD Presence", "description": "OD sensor presence detection", "type": "INPUT"},
            (1, 6): {"name": "Lights Signal", "description": "System lights control", "type": "OUTPUT"},
            (1, 7): {"name": "Application Ready", "description": "System ready indicator", "type": "OUTPUT"},
        }
        
        # Setup file logging if requested
        if self.log_to_file:
            logging.basicConfig(
                filename=self.log_file_path,
                level=logging.INFO,
                format='%(asctime)s - %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            )
    
    def _get_timestamp(self) -> str:
        """Get formatted timestamp for logging."""
        return datetime.now().strftime("%H:%M:%S.%f")[:-3]
    
    def _get_signal_info(self, byte_index: int, bool_index: int) -> Dict[str, str]:
        """
        Get signal information from the memory map.
        
        Args:
            byte_index (int): Byte index in PLC memory
            bool_index (int): Bool index within the byte
            
        Returns:
            dict: Signal information including name, description, and type
        """
        return self.signal_map.get((byte_index, bool_index), {
            "name": f"Unknown Signal",
            "description": f"Unmapped signal at Byte {byte_index}, Bit {bool_index}",
            "type": "UNKNOWN"
        })
    
    def _format_terminal_output(self, operation: str, signal_info: Dict[str, str], 
                               byte_index: int, bool_index: int, value: Any = None,
                               additional_info: str = "") -> str:
        """
        Format output for terminal display.
        
        Args:
            operation (str): Type of operation (READ/WRITE/CONNECT/etc.)
            signal_info (dict): Signal information from memory map
            byte_index (int): Byte index
            bool_index (int): Bool index
            value (Any): Signal value (for read/write operations)
            additional_info (str): Additional information to display
            
        Returns:
            str: Formatted log message
        """
        timestamp = self._get_timestamp()
        signal_name = signal_info["name"]
        signal_type = signal_info["type"]
        description = signal_info["description"]
        
        # Choose appropriate emoji based on operation and signal type
        if operation == "READ":
            emoji = "📥" if signal_type == "INPUT" else "📖"
        elif operation == "WRITE":
            emoji = "📤" if signal_type == "OUTPUT" else "✍️"
        elif operation == "CONNECT":
            emoji = "🔗"
        elif operation == "DISCONNECT":
            emoji = "🔌"
        elif operation == "ERROR":
            emoji = "❌"
        else:
            emoji = "📡"
        
        # Format value display
        value_display = ""
        if value is not None:
            if isinstance(value, bool):
                value_display = f"→ {'TRUE' if value else 'FALSE'}"
            else:
                value_display = f"→ {value}"
        
        # Create formatted message
        message = (
            f"{emoji} [{timestamp}] PLC {operation}: "
            f"{signal_name} | "
            f"Byte:{byte_index} Bit:{bool_index} | "
            f"{description} {value_display}"
        )
        
        if additional_info:
            message += f" | {additional_info}"
        
        return message
    
    def _log_message(self, message: str):
        """
        Log message to terminal and optionally to file.
        
        Args:
            message (str): Message to log
        """
        print(message)
        if self.log_to_file:
            logging.info(message.replace("📥", "").replace("📤", "").replace("🔗", "")
                        .replace("🔌", "").replace("❌", "").replace("📡", "")
                        .replace("📖", "").replace("✍️", "").strip())
    
    def log_connection(self, plc_ip: str, rack: int, slot: int, db_number: int, success: bool = True):
        """
        Log PLC connection event.
        
        Args:
            plc_ip (str): PLC IP address
            rack (int): PLC rack number
            slot (int): PLC slot number
            db_number (int): Database number
            success (bool): Whether connection was successful
        """
        timestamp = self._get_timestamp()
        
        if success:
            message = (
                f"🔗 [{timestamp}] PLC CONNECTION: Successfully connected to "
                f"PLC {plc_ip} (Rack:{rack}, Slot:{slot}, DB:{db_number})"
            )
        else:
            message = (
                f"❌ [{timestamp}] PLC CONNECTION FAILED: Could not connect to "
                f"PLC {plc_ip} (Rack:{rack}, Slot:{slot}, DB:{db_number})"
            )
        
        self._log_message(message)
    
    def log_disconnection(self):
        """Log PLC disconnection event."""
        timestamp = self._get_timestamp()
        message = f"🔌 [{timestamp}] PLC DISCONNECTION: PLC connection closed"
        self._log_message(message)
    
    def log_read_operation(self, byte_index: int, bool_index: int, value: bool, 
                          additional_info: str = ""):
        """
        Log a PLC read operation.
        
        Args:
            byte_index (int): Byte index that was read
            bool_index (int): Bool index that was read
            value (bool): Value that was read
            additional_info (str): Additional information
        """
        signal_info = self._get_signal_info(byte_index, bool_index)
        
        # Track state changes
        signal_key = (byte_index, bool_index)
        previous_value = self.previous_states.get(signal_key)
        
        if previous_value is not None and previous_value != value:
            state_change = f"CHANGED: {previous_value} → {value}"
            additional_info = f"{additional_info} | {state_change}" if additional_info else state_change
        
        self.previous_states[signal_key] = value
        
        message = self._format_terminal_output(
            "READ", signal_info, byte_index, bool_index, value, additional_info
        )
        self._log_message(message)
    
    def log_write_operation(self, byte_index: int, bool_index: int, value: bool,
                           action: str = "", hold_time: float = 0.0):
        """
        Log a PLC write operation.
        
        Args:
            byte_index (int): Byte index being written
            bool_index (int): Bool index being written
            value (bool): Value being written
            action (str): Action being performed (accept/reject/etc.)
            hold_time (float): How long the signal will be held
        """
        signal_info = self._get_signal_info(byte_index, bool_index)
        
        additional_info = ""
        if action:
            additional_info += f"Action: {action.upper()}"
        if hold_time > 0:
            additional_info += f" | Hold: {hold_time*1000:.0f}ms"
        
        message = self._format_terminal_output(
            "WRITE", signal_info, byte_index, bool_index, value, additional_info
        )
        self._log_message(message)
    
    def log_system_ready_signals(self, lights_on: bool, app_ready: bool):
        """
        Log system ready signals (lights and application ready).
        
        Args:
            lights_on (bool): Whether lights signal is being turned on
            app_ready (bool): Whether application ready signal is being turned on
        """
        timestamp = self._get_timestamp()
        
        lights_status = "ON" if lights_on else "OFF"
        app_status = "ON" if app_ready else "OFF"
        
        message = (
            f"🚦 [{timestamp}] PLC SYSTEM READY: "
            f"Lights {lights_status} (Byte:1 Bit:6) | "
            f"Application Ready {app_status} (Byte:1 Bit:7)"
        )
        self._log_message(message)
    
    def log_sensor_monitoring_start(self):
        """Log the start of sensor monitoring."""
        timestamp = self._get_timestamp()
        message = (
            f"👁️ [{timestamp}] PLC MONITORING: Started continuous sensor monitoring "
            f"(50ms cycle)"
        )
        self._log_message(message)
    
    def log_command_execution(self, command: str, byte_index: int, bool_index: int):
        """
        Log command execution.
        
        Args:
            command (str): Command being executed
            byte_index (int): Target byte index
            bool_index (int): Target bool index
        """
        signal_info = self._get_signal_info(byte_index, bool_index)
        timestamp = self._get_timestamp()
        
        message = (
            f"⚡ [{timestamp}] PLC COMMAND: Executing '{command}' → "
            f"{signal_info['name']} (Byte:{byte_index} Bit:{bool_index})"
        )
        self._log_message(message)
    
    def log_error(self, operation: str, error_message: str, byte_index: int = None, 
                  bool_index: int = None):
        """
        Log PLC communication error.
        
        Args:
            operation (str): Operation that failed
            error_message (str): Error message
            byte_index (int): Byte index if applicable
            bool_index (int): Bool index if applicable
        """
        timestamp = self._get_timestamp()
        
        location_info = ""
        if byte_index is not None and bool_index is not None:
            signal_info = self._get_signal_info(byte_index, bool_index)
            location_info = f" | {signal_info['name']} (Byte:{byte_index} Bit:{bool_index})"
        
        message = (
            f"❌ [{timestamp}] PLC ERROR: {operation} failed - "
            f"{error_message}{location_info}"
        )
        self._log_message(message)
    
    def log_inspection_phase(self, phase: str, details: str = ""):
        """
        Log inspection phase changes.
        
        Args:
            phase (str): Inspection phase (e.g., "BEFORE_PROCESSING", "DURING_PROCESSING")
            details (str): Additional phase details
        """
        timestamp = self._get_timestamp()
        message = f"🔄 [{timestamp}] INSPECTION PHASE: {phase}"
        if details:
            message += f" | {details}"
        self._log_message(message)
    
    def get_signal_summary(self) -> str:
        """
        Get a summary of all monitored signals.
        
        Returns:
            str: Formatted summary of all signals
        """
        summary = "\n" + "="*80 + "\n"
        summary += "PLC SIGNAL SUMMARY\n"
        summary += "="*80 + "\n"
        
        for (byte_idx, bool_idx), info in self.signal_map.items():
            current_state = self.previous_states.get((byte_idx, bool_idx), "Unknown")
            summary += (
                f"Byte:{byte_idx} Bit:{bool_idx} | {info['name']:20} | "
                f"{info['type']:6} | State: {current_state}\n"
            )
        
        summary += "="*80
        return summary


# Global logger instance
plc_logger = PLCSignalLogger(log_to_file=True, log_file_path="plc_signals.log") 