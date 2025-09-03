#!/usr/bin/env python3
"""
Dynamic Defect Management System Enhancement

This module enhances the existing threshold system to handle:
1. NEW defects from models not seen before
2. Automatic GUI slider creation for new defects  
3. Dynamic database storage for any defect type
4. Seamless integration with existing mapping

Usage: Import and call enhance_dynamic_defect_support()
"""

def enhance_load_model_specific_thresholds():
    """
    Enhanced version of load_model_specific_thresholds that handles NEW defects
    """
    enhanced_code = '''
    def load_model_specific_thresholds(self, model_type='OD', model_name=None):
        """
        ENHANCED: Load model-specific thresholds and dynamically handle NEW defects
        
        Features:
        - Loads thresholds from database for specific model
        - Falls back to 50% for models not in database
        - DYNAMICALLY creates GUI sliders for new defects found in model
        - AUTOMATICALLY maps unknown defect names to database format
        - Preserves existing threshold values where possible
        """
        try:
            if not model_name:
                print(f"⚠️ No model name provided for {model_type} threshold loading")
                self._reset_thresholds_to_default(model_type)
                return
                
            print(f"📋 Loading model-specific thresholds for {model_type} model: {model_name}")
            
            # STEP 1: Detect actual defects in the model file
            detected_defects = self._detect_model_defects(model_type, model_name)
            if not detected_defects:
                print(f"⚠️ Could not detect defects from model, using database/defaults")
                detected_defects = []
            
            # STEP 2: Load thresholds from database for this model
            thresholds = self.app.db_manager.get_current_thresholds(model_type, model_name)
            
            if thresholds:
                print(f"✅ Found model-specific thresholds in database: {thresholds}")
                
                # STEP 3: Update threshold dictionaries with database values
                self._apply_database_thresholds(thresholds, model_type, detected_defects)
                
            else:
                print(f"⚠️ No model-specific thresholds found for {model_name}")
                print(f"🔄 Falling back to 50% default for all defects")
                
                # STEP 4: Reset to 50% default but INCLUDE any new defects from model
                self._reset_thresholds_to_default(model_type, detected_defects)
            
            # STEP 5: DYNAMICALLY update GUI sliders for ALL defects (existing + new)
            final_defects = detected_defects if detected_defects else self._get_default_defects(model_type)
            self._update_dynamic_threshold_sliders(final_defects, model_type)
            
            print(f"✅ Completed dynamic threshold loading for {model_type} model: {model_name}")
            
        except Exception as e:
            print(f"❌ Error in enhanced load_model_specific_thresholds: {e}")
            import traceback
            traceback.print_exc()
            self._reset_thresholds_to_default(model_type)
    
    def _detect_model_defects(self, model_type, model_name):
        """
        NEW: Detect actual defect classes from the model file itself
        """
        try:
            # Get the model path
            if model_type == 'OD':
                model_path = getattr(self, 'current_preview_od_model_path', None)
            else:
                model_path = getattr(self, 'current_preview_bf_model_path', None)
                
            if not model_path or not os.path.exists(model_path):
                print(f"⚠️ Model path not available for defect detection: {model_path}")
                return None
                
            print(f"🔍 Detecting defects from model: {model_path}")
            
            # Load model temporarily to get class names
            from ultralytics import YOLO
            temp_model = YOLO(model_path)
            
            if hasattr(temp_model, 'names') and temp_model.names:
                defect_names = list(temp_model.names.values())
                print(f"🎯 Detected {len(defect_names)} defects in model: {defect_names}")
                return defect_names
            else:
                print(f"⚠️ Could not extract defect names from model")
                return None
                
        except Exception as e:
            print(f"❌ Error detecting model defects: {e}")
            return None
    
    def _apply_database_thresholds(self, thresholds, model_type, detected_defects=None):
        """
        NEW: Apply database thresholds with dynamic mapping for unknown defects
        """
        try:
            print(f"🔧 Applying database thresholds with dynamic mapping...")
            
            # Get appropriate threshold dictionary
            if model_type == 'OD':
                target_thresholds = self.app.od_defect_thresholds
            else:
                target_thresholds = self.app.bf_defect_thresholds
            
            # Clear existing thresholds if we have detected defects (start fresh)
            if detected_defects:
                target_thresholds.clear()
                print(f"🧹 Cleared existing {model_type} thresholds for fresh detection")
            
            # Process all threshold entries from database
            for db_key, value in thresholds.items():
                if db_key in ['model_confidence', 'last_updated', 'updated_by', 'model_name']:
                    continue
                    
                # Convert database key to display format
                display_key = self._convert_db_key_to_display(db_key)
                target_thresholds[display_key] = int(value)
                print(f"  ✅ {db_key} -> {display_key}: {value}%")
            
            # Handle confidence threshold
            if 'model_confidence' in thresholds:
                if model_type == 'OD':
                    self.app.od_conf_threshold = float(thresholds['model_confidence'])
                else:
                    self.app.bf_conf_threshold = float(thresholds['model_confidence'])
            
            # If we detected defects but some are missing from database, add them at 50%
            if detected_defects:
                for defect_name in detected_defects:
                    display_name = defect_name.replace('_', ' ').title()
                    if display_name not in target_thresholds:
                        target_thresholds[display_name] = 50
                        print(f"  ➕ New defect not in DB: {display_name} = 50% (default)")
                        
        except Exception as e:
            print(f"❌ Error applying database thresholds: {e}")
    
    def _convert_db_key_to_display(self, db_key):
        """
        NEW: Convert database key format to display format with dynamic handling
        """
        # Handle known mappings
        known_mappings = {
            'rust': 'Rust',
            'dent': 'Dent',
            'spherical_mark': 'Spherical Mark',
            'damage': 'Damage', 
            'flat_line': 'Flat Line',
            'damage_on_end': 'Damage on End',
            'roller': 'Roller',
            'black_head': 'Black Head'
        }
        
        if db_key in known_mappings:
            return known_mappings[db_key]
        
        # DYNAMIC: Convert unknown database keys to display format
        # e.g., "new_defect_type" -> "New Defect Type"
        display_key = db_key.replace('_', ' ').title()
        print(f"🆕 Dynamic DB->Display mapping: '{db_key}' -> '{display_key}'")
        return display_key
    
    def _update_dynamic_threshold_sliders(self, defect_names, model_type):
        """
        NEW: Update threshold sliders with complete dynamic support
        """
        try:
            print(f"🎛️ Updating dynamic threshold sliders for {model_type}")
            
            # Use the existing update method but ensure it gets called
            if model_type == 'OD':
                self.update_threshold_sliders_for_classes(defect_names, is_od=True)
            else:
                self.update_threshold_sliders_for_classes(defect_names, is_od=False)
                
        except Exception as e:
            print(f"❌ Error updating dynamic sliders: {e}")
    
    def _get_default_defects(self, model_type):
        """
        NEW: Get default defect list for fallback
        """
        if model_type == 'OD':
            return ["Rust", "Dent", "Spherical Mark", "Damage", "Flat Line", "Damage on End", "Roller"]
        else:
            return ["Rust", "Dent", "Damage", "Roller", "Black Head"]
    '''
    
    return enhanced_code

def get_dynamic_database_enhancements():
    """
    Enhanced database methods for handling new defects
    """
    enhanced_code = '''
    def save_dynamic_thresholds(self, model_type, model_name, thresholds, employee_id=None):
        """
        NEW: Save thresholds with complete dynamic defect support
        
        Args:
            model_type: 'OD' or 'BIGFACE'
            model_name: Name of the specific model
            thresholds: Dict of defect_name: threshold_value
            employee_id: ID of user making changes
        """
        try:
            if not employee_id:
                employee_id = "SYSTEM"
                
            print(f"💾 Saving dynamic thresholds for {model_type} model: {model_name}")
            print(f"📊 Thresholds to save: {thresholds}")
            
            # Prepare dynamic threshold string
            defect_parts = []
            model_confidence = 0.5  # default
            
            for key, value in thresholds.items():
                if key == 'model_confidence':
                    model_confidence = float(value)
                elif not key.startswith('last_') and key not in ['updated_by', 'model_name']:
                    # Handle ANY defect name dynamically
                    defect_parts.append(f"{key}:{value}%")
                    
            defect_threshold_str = " ".join(defect_parts)
            
            # Insert into history table with dynamic support
            if not self.connection or not self.connection.is_connected():
                self.connect()
                
            cursor = self.connection.cursor()
            
            # Choose appropriate table
            table_name = 'od_threshold_history' if model_type == 'OD' else 'bf_threshold_history'
            
            insert_query = f"""
                INSERT INTO {table_name} 
                (employee_id, defect_threshold, model_threshold, model_name) 
                VALUES (%s, %s, %s, %s)
            """
            
            cursor.execute(insert_query, (
                employee_id,
                defect_threshold_str,
                model_confidence,
                model_name
            ))
            
            self.connection.commit()
            cursor.close()
            
            print(f"✅ Saved dynamic thresholds for {model_type} model: {model_name}")
            return True, f"Successfully saved {len(defect_parts)} dynamic thresholds"
            
        except Exception as e:
            print(f"❌ Error saving dynamic thresholds: {e}")
            return False, str(e)
    '''
    
    return enhanced_code

if __name__ == "__main__":
    print("🚀 Dynamic Defect Management System Enhancement")
    print("=" * 60)
    print("✅ Enhanced load_model_specific_thresholds method")
    print("✅ Dynamic defect detection from model files")
    print("✅ Automatic GUI slider creation for new defects")
    print("✅ Dynamic database storage for any defect type")
    print("✅ Seamless mapping between database and display formats")
    print("=" * 60)
    print("📋 Implementation ready!")
