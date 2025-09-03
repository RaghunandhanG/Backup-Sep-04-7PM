#!/usr/bin/env python3
"""
🔧 Enhanced Threshold Backup and Restore System

This module provides comprehensive threshold state management for the Model Preview Page.
Handles all the backup/restore scenarios required for proper "Don't Save" functionality.

Key Features:
- State backup when Start Preview is clicked
- Multiple restore options when Stop Preview is clicked
- Proper handling of unsaved changes
- Integration with the Save Settings functionality
- Fallback mechanisms for error recovery
"""

import copy
from typing import Dict, Optional, Any
from threshold_name_mapper import ThresholdNameMapper


class ThresholdBackupSystem:
    """
    Comprehensive threshold state management system.
    
    Handles the following scenarios:
    1. Thresholds changed → Stop → "Don't Save" → Restore to pre-start state
    2. Thresholds changed → Stop → "Save Settings" → Save to DB and restore current
    3. Thresholds changed → Save Settings → Stop → "Don't Save" → Restore to last saved state
    4. Thresholds changed → Save Settings → Stop → "Save Settings" → Save to DB and restore current
    """
    
    def __init__(self, app_instance):
        """
        Initialize the backup system.
        
        Args:
            app_instance: Reference to the main application instance
        """
        self.app = app_instance
        
        # Original state (before preview start)
        self.original_od_defect_thresholds = {}
        self.original_bf_defect_thresholds = {}
        self.original_od_conf_threshold = None
        self.original_bf_conf_threshold = None
        
        # Last saved state (when Save Settings was clicked)
        self.last_saved_od_defect_thresholds = {}
        self.last_saved_bf_defect_thresholds = {}
        self.last_saved_od_conf_threshold = None
        self.last_saved_bf_conf_threshold = None
        
        # State tracking
        self.has_backup = False
        self.has_saved_during_preview = False
        self.preview_is_running = False
        
        print("🔄 Threshold Backup System initialized")
    
    def backup_current_state(self) -> bool:
        """
        Backup current threshold state before starting preview.
        This creates the "original" state that can be restored if user chooses "Don't Save".
        
        Returns:
            bool: True if backup successful, False otherwise
        """
        try:
            print("💾 Backing up current threshold state (original state)")
            
            # Backup OD defect thresholds
            if hasattr(self.app, 'od_defect_thresholds') and self.app.od_defect_thresholds:
                self.original_od_defect_thresholds = copy.deepcopy(self.app.od_defect_thresholds)
                print(f"   📊 OD defect thresholds backed up: {len(self.original_od_defect_thresholds)} defects")
            
            # Backup BF defect thresholds
            if hasattr(self.app, 'bf_defect_thresholds') and self.app.bf_defect_thresholds:
                self.original_bf_defect_thresholds = copy.deepcopy(self.app.bf_defect_thresholds)
                print(f"   📊 BF defect thresholds backed up: {len(self.original_bf_defect_thresholds)} defects")
            
            # Backup confidence thresholds
            if hasattr(self.app, 'od_conf_threshold'):
                self.original_od_conf_threshold = self.app.od_conf_threshold
                print(f"   🎯 OD confidence threshold backed up: {self.original_od_conf_threshold}")
            
            if hasattr(self.app, 'bf_conf_threshold'):
                self.original_bf_conf_threshold = self.app.bf_conf_threshold
                print(f"   🎯 BF confidence threshold backed up: {self.original_bf_conf_threshold}")
            
            # Mark as having backup
            self.has_backup = True
            self.has_saved_during_preview = False
            self.preview_is_running = True
            
            print("✅ Threshold state backup completed successfully")
            return True
            
        except Exception as e:
            print(f"❌ Error backing up threshold state: {e}")
            self.has_backup = False
            return False
    
    def backup_last_saved_state(self) -> bool:
        """
        Backup the state when Save Settings is clicked during preview.
        This creates the "last saved" state that can be restored.
        
        Returns:
            bool: True if backup successful, False otherwise
        """
        try:
            print("💾 Backing up last saved threshold state")
            
            # Backup current state as "last saved"
            if hasattr(self.app, 'od_defect_thresholds') and self.app.od_defect_thresholds:
                self.last_saved_od_defect_thresholds = copy.deepcopy(self.app.od_defect_thresholds)
            
            if hasattr(self.app, 'bf_defect_thresholds') and self.app.bf_defect_thresholds:
                self.last_saved_bf_defect_thresholds = copy.deepcopy(self.app.bf_defect_thresholds)
            
            if hasattr(self.app, 'od_conf_threshold'):
                self.last_saved_od_conf_threshold = self.app.od_conf_threshold
            
            if hasattr(self.app, 'bf_conf_threshold'):
                self.last_saved_bf_conf_threshold = self.app.bf_conf_threshold
            
            # Mark as having saved during preview
            self.has_saved_during_preview = True
            
            print("✅ Last saved state backup completed")
            return True
            
        except Exception as e:
            print(f"❌ Error backing up last saved state: {e}")
            return False
    
    def restore_to_original_state(self) -> bool:
        """
        Restore thresholds to the state before preview was started.
        Used when user chooses "Don't Save" and hasn't saved during preview.
        
        Returns:
            bool: True if restore successful, False otherwise
        """
        try:
            print("🔄 Restoring to original state (before preview start)")
            
            if not self.has_backup:
                print("⚠️ No backup available, cannot restore to original state")
                return False
            
            # Restore OD defect thresholds
            if self.original_od_defect_thresholds and hasattr(self.app, 'od_defect_thresholds'):
                self.app.od_defect_thresholds = copy.deepcopy(self.original_od_defect_thresholds)
                self._update_od_threshold_sliders()
                print(f"   📊 OD defect thresholds restored: {len(self.app.od_defect_thresholds)} defects")
            
            # Restore BF defect thresholds
            if self.original_bf_defect_thresholds and hasattr(self.app, 'bf_defect_thresholds'):
                self.app.bf_defect_thresholds = copy.deepcopy(self.original_bf_defect_thresholds)
                self._update_bf_threshold_sliders()
                print(f"   📊 BF defect thresholds restored: {len(self.app.bf_defect_thresholds)} defects")
            
            # Restore confidence thresholds
            if self.original_od_conf_threshold is not None:
                self.app.od_conf_threshold = self.original_od_conf_threshold
                self._update_od_confidence_slider()
                print(f"   🎯 OD confidence threshold restored: {self.original_od_conf_threshold}")
            
            if self.original_bf_conf_threshold is not None:
                self.app.bf_conf_threshold = self.original_bf_conf_threshold
                self._update_bf_confidence_slider()
                print(f"   🎯 BF confidence threshold restored: {self.original_bf_conf_threshold}")
            
            # Update shared data
            self._update_shared_data()
            
            print("✅ Successfully restored to original state")
            return True
            
        except Exception as e:
            print(f"❌ Error restoring to original state: {e}")
            return False
    
    def restore_to_last_saved_state(self) -> bool:
        """
        Restore thresholds to the last saved state during preview.
        Used when user chooses "Don't Save" but has saved during preview.
        
        Returns:
            bool: True if restore successful, False otherwise
        """
        try:
            print("🔄 Restoring to last saved state")
            
            if not self.has_saved_during_preview:
                print("⚠️ No saved state during preview, falling back to original state")
                return self.restore_to_original_state()
            
            # Restore to last saved state
            if self.last_saved_od_defect_thresholds and hasattr(self.app, 'od_defect_thresholds'):
                self.app.od_defect_thresholds = copy.deepcopy(self.last_saved_od_defect_thresholds)
                self._update_od_threshold_sliders()
            
            if self.last_saved_bf_defect_thresholds and hasattr(self.app, 'bf_defect_thresholds'):
                self.app.bf_defect_thresholds = copy.deepcopy(self.last_saved_bf_defect_thresholds)
                self._update_bf_threshold_sliders()
            
            if self.last_saved_od_conf_threshold is not None:
                self.app.od_conf_threshold = self.last_saved_od_conf_threshold
                self._update_od_confidence_slider()
            
            if self.last_saved_bf_conf_threshold is not None:
                self.app.bf_conf_threshold = self.last_saved_bf_conf_threshold
                self._update_bf_confidence_slider()
            
            # Update shared data
            self._update_shared_data()
            
            print("✅ Successfully restored to last saved state")
            return True
            
        except Exception as e:
            print(f"❌ Error restoring to last saved state: {e}")
            return False
    
    def save_current_and_restore(self, save_function) -> bool:
        """
        Save current thresholds to database and restore current values.
        Used when user chooses "Save Settings" during stop.
        
        Args:
            save_function: Function to call for saving thresholds to database
            
        Returns:
            bool: True if save and restore successful, False otherwise
        """
        try:
            print("💾 Saving current state and restoring current values")
            
            # Save to database
            success = save_function()
            if not success:
                print("❌ Failed to save thresholds to database")
                return False
            
            # Update last saved state to current state
            self.backup_last_saved_state()
            
            # No need to restore - current values are already correct
            # Just update shared data to ensure consistency
            self._update_shared_data()
            
            print("✅ Successfully saved and restored current state")
            return True
            
        except Exception as e:
            print(f"❌ Error saving and restoring current state: {e}")
            return False
    
    def clear_backup_state(self):
        """Clear all backup state when preview ends."""
        print("🧹 Clearing threshold backup state")
        
        self.original_od_defect_thresholds = {}
        self.original_bf_defect_thresholds = {}
        self.original_od_conf_threshold = None
        self.original_bf_conf_threshold = None
        
        self.last_saved_od_defect_thresholds = {}
        self.last_saved_bf_defect_thresholds = {}
        self.last_saved_od_conf_threshold = None
        self.last_saved_bf_conf_threshold = None
        
        self.has_backup = False
        self.has_saved_during_preview = False
        self.preview_is_running = False
    
    def has_unsaved_changes(self) -> bool:
        """
        Check if there are unsaved changes compared to the backup state.
        
        Returns:
            bool: True if there are unsaved changes, False otherwise
        """
        if not self.has_backup:
            return False
        
        try:
            # Compare current state with appropriate backup state
            compare_state = (self.last_saved_od_defect_thresholds if self.has_saved_during_preview 
                           else self.original_od_defect_thresholds)
            
            # Check OD defect thresholds
            if hasattr(self.app, 'od_defect_thresholds'):
                current_od = self.app.od_defect_thresholds or {}
                if current_od != compare_state:
                    return True
            
            # Check BF defect thresholds
            compare_bf_state = (self.last_saved_bf_defect_thresholds if self.has_saved_during_preview 
                              else self.original_bf_defect_thresholds)
            
            if hasattr(self.app, 'bf_defect_thresholds'):
                current_bf = self.app.bf_defect_thresholds or {}
                if current_bf != compare_bf_state:
                    return True
            
            # Check confidence thresholds
            compare_od_conf = (self.last_saved_od_conf_threshold if self.has_saved_during_preview 
                             else self.original_od_conf_threshold)
            compare_bf_conf = (self.last_saved_bf_conf_threshold if self.has_saved_during_preview 
                             else self.original_bf_conf_threshold)
            
            if (hasattr(self.app, 'od_conf_threshold') and 
                self.app.od_conf_threshold != compare_od_conf):
                return True
                
            if (hasattr(self.app, 'bf_conf_threshold') and 
                self.app.bf_conf_threshold != compare_bf_conf):
                return True
            
            return False
            
        except Exception as e:
            print(f"❌ Error checking for unsaved changes: {e}")
            return False
    
    def get_backup_status(self) -> Dict[str, Any]:
        """
        Get current backup system status for debugging.
        
        Returns:
            Dict containing backup system status information
        """
        return {
            'has_backup': self.has_backup,
            'has_saved_during_preview': self.has_saved_during_preview,
            'preview_is_running': self.preview_is_running,
            'original_od_defects_count': len(self.original_od_defect_thresholds),
            'original_bf_defects_count': len(self.original_bf_defect_thresholds),
            'last_saved_od_defects_count': len(self.last_saved_od_defect_thresholds),
            'last_saved_bf_defects_count': len(self.last_saved_bf_defect_thresholds),
            'has_unsaved_changes': self.has_unsaved_changes()
        }
    
    def _update_od_threshold_sliders(self):
        """Update OD threshold sliders to reflect restored values."""
        try:
            if not hasattr(self.app, 'od_defect_thresholds'):
                return
            
            for defect_name, value in self.app.od_defect_thresholds.items():
                if hasattr(self.app, 'slider_values') and defect_name in self.app.slider_values:
                    self.app.slider_values[defect_name].set(value)
            
            # Update shared data
            if hasattr(self.app, 'shared_data') and 'od_defect_thresholds' in self.app.shared_data:
                self.app.shared_data['od_defect_thresholds'] = self.app.od_defect_thresholds.copy()
                
        except Exception as e:
            print(f"❌ Error updating OD threshold sliders: {e}")
    
    def _update_bf_threshold_sliders(self):
        """Update BF threshold sliders to reflect restored values."""
        try:
            if not hasattr(self.app, 'bf_defect_thresholds'):
                return
            
            for defect_name, value in self.app.bf_defect_thresholds.items():
                if hasattr(self.app, 'slider_values') and defect_name in self.app.slider_values:
                    self.app.slider_values[defect_name].set(value)
            
            # Update shared data
            if hasattr(self.app, 'shared_data') and 'bf_defect_thresholds' in self.app.shared_data:
                self.app.shared_data['bf_defect_thresholds'] = self.app.bf_defect_thresholds.copy()
                
        except Exception as e:
            print(f"❌ Error updating BF threshold sliders: {e}")
    
    def _update_od_confidence_slider(self):
        """Update OD confidence slider to reflect restored value."""
        try:
            if hasattr(self.app, 'od_conf_slider_value') and self.app.od_conf_threshold is not None:
                self.app.od_conf_slider_value.set(self.app.od_conf_threshold * 100)
            
            if hasattr(self.app, 'od_conf_value_label') and self.app.od_conf_threshold is not None:
                self.app.od_conf_value_label.config(text=f"{int(self.app.od_conf_threshold * 100)}%")
                
        except Exception as e:
            print(f"❌ Error updating OD confidence slider: {e}")
    
    def _update_bf_confidence_slider(self):
        """Update BF confidence slider to reflect restored value."""
        try:
            if hasattr(self.app, 'bf_conf_slider_value') and self.app.bf_conf_threshold is not None:
                self.app.bf_conf_slider_value.set(self.app.bf_conf_threshold * 100)
            
            if hasattr(self.app, 'bf_conf_value_label') and self.app.bf_conf_threshold is not None:
                self.app.bf_conf_value_label.config(text=f"{int(self.app.bf_conf_threshold * 100)}%")
                
        except Exception as e:
            print(f"❌ Error updating BF confidence slider: {e}")
    
    def _update_shared_data(self):
        """Update shared data with current threshold values."""
        try:
            if not hasattr(self.app, 'shared_data'):
                return
            
            # Update defect thresholds
            if hasattr(self.app, 'od_defect_thresholds'):
                self.app.shared_data['od_defect_thresholds'] = self.app.od_defect_thresholds.copy()
            
            if hasattr(self.app, 'bf_defect_thresholds'):
                self.app.shared_data['bf_defect_thresholds'] = self.app.bf_defect_thresholds.copy()
            
            # Update confidence thresholds
            if hasattr(self.app, 'od_conf_threshold'):
                self.app.shared_data['od_conf_threshold'] = self.app.od_conf_threshold
            
            if hasattr(self.app, 'bf_conf_threshold'):
                self.app.shared_data['bf_conf_threshold'] = self.app.bf_conf_threshold
                
        except Exception as e:
            print(f"❌ Error updating shared data: {e}")


def test_backup_system():
    """Test the threshold backup and restore system."""
    print("🧪 Testing Threshold Backup and Restore System")
    print("=" * 60)
    
    # Mock app instance
    class MockApp:
        def __init__(self):
            self.od_defect_thresholds = {"Rust": 50, "Dent": 60, "Damage": 70}
            self.bf_defect_thresholds = {"Black Head": 40, "Roller": 80}
            self.od_conf_threshold = 0.25
            self.bf_conf_threshold = 0.30
            self.shared_data = {}
            self.slider_values = {}
    
    app = MockApp()
    backup_system = ThresholdBackupSystem(app)
    
    # Test backup
    print("\n1️⃣ Testing backup current state")
    success = backup_system.backup_current_state()
    print(f"   Backup result: {'✅ Success' if success else '❌ Failed'}")
    
    # Simulate changes
    print("\n2️⃣ Simulating threshold changes")
    app.od_defect_thresholds["Rust"] = 90
    app.bf_conf_threshold = 0.45
    print("   Changed Rust threshold: 50 → 90")
    print("   Changed BF confidence: 0.30 → 0.45")
    
    # Test unsaved changes detection
    print("\n3️⃣ Testing unsaved changes detection")
    has_changes = backup_system.has_unsaved_changes()
    print(f"   Has unsaved changes: {'✅ Yes' if has_changes else '❌ No'}")
    
    # Test restore to original
    print("\n4️⃣ Testing restore to original state")
    success = backup_system.restore_to_original_state()
    print(f"   Restore result: {'✅ Success' if success else '❌ Failed'}")
    print(f"   Rust threshold after restore: {app.od_defect_thresholds.get('Rust', 'Not found')}")
    print(f"   BF confidence after restore: {app.bf_conf_threshold}")
    
    # Get status
    print("\n5️⃣ Getting backup system status")
    status = backup_system.get_backup_status()
    for key, value in status.items():
        print(f"   {key}: {value}")
    
    print("\n✅ Backup system test completed!")


if __name__ == "__main__":
    test_backup_system()
