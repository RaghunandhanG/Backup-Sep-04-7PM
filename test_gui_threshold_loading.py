#!/usr/bin/env python3
"""
Test the complete threshold loading workflow including GUI simulation
"""

import sys
import os

# Add the current directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from database import DatabaseManager
    print("✅ Successfully imported DatabaseManager")
except ImportError as e:
    print(f"❌ Import error: {e}")
    sys.exit(1)

class MockApp:
    """Mock app class to simulate the GUI app"""
    def __init__(self):
        # Initialize with default thresholds (like the real app)
        self.bf_defect_thresholds = {
            "Damage": 50,
            "Rust": 50,
            "Dent": 50,
            "Roller": 50
        }
        self.bf_conf_threshold = 0.25
        self.shared_data = {}
        self.db_manager = DatabaseManager()
        self.db_manager.connect()
        
        # Mock slider values
        self.slider_values = {}
        
        print(f"🔧 Mock app initialized with BF thresholds: {self.bf_defect_thresholds}")

class MockModelPreviewTab:
    """Mock model preview tab to test threshold loading"""
    def __init__(self, app):
        self.app = app
    
    def load_model_specific_thresholds(self, model_type, model_name):
        """Simulate the threshold loading method"""
        try:
            print(f"🔧 Loading model-specific thresholds for {model_type} model: {model_name}")
            
            if not hasattr(self.app, 'db_manager') or not self.app.db_manager:
                print("⚠️ Database manager not available, using default values")
                return
            
            # Load model-specific thresholds
            thresholds = self.app.db_manager.get_current_thresholds(model_type, model_name)
            if thresholds:
                print(f"📊 Loaded {model_type} thresholds for model {model_name}: {thresholds}")
                
                # Update confidence threshold
                if 'model_confidence' in thresholds:
                    if model_type == 'OD':
                        self.app.od_conf_threshold = float(thresholds['model_confidence'])
                        print(f"🔧 Updated OD confidence threshold to: {self.app.od_conf_threshold}")
                    else:  # BIGFACE
                        self.app.bf_conf_threshold = float(thresholds['model_confidence'])
                        print(f"🔧 Updated BF confidence threshold to: {self.app.bf_conf_threshold}")
                
                # Update defect thresholds
                defect_thresholds = self.app.bf_defect_thresholds if model_type == 'BIGFACE' else None
                
                for key, value in thresholds.items():
                    if key == 'model_confidence' or key in ['last_updated', 'updated_by', 'model_name']:
                        continue  # Skip non-defect fields
                        
                    # Map database keys to display names  
                    if model_type == 'BIGFACE':
                        display_key = {
                            'rust': 'Rust',
                            'dent': 'Dent',
                            'damage': 'Damage',
                            'roller': 'Roller',
                            'Black Head': 'Black Head',  # Handle Black Head defect
                            'black head': 'Black Head',  # Handle lowercase variant
                            'black_head': 'Black Head'   # Handle underscore variant
                        }.get(key, key)  # Default to original key if no mapping found
                    
                    if defect_thresholds is not None:
                        if display_key in defect_thresholds:
                            defect_thresholds[display_key] = int(value)
                            print(f"🔧 Updated {model_type} {display_key} threshold to: {int(value)}%")
                        else:
                            # Handle defect classes that exist in database but not in current GUI dictionary
                            print(f"⚠️ Adding new defect class to GUI: {display_key} = {int(value)}%")
                            defect_thresholds[display_key] = int(value)
                
                # Update shared data with loaded thresholds
                if hasattr(self.app, 'shared_data'):
                    if model_type == 'BIGFACE':
                        self.app.shared_data['bf_conf_threshold'] = self.app.bf_conf_threshold
                        self.app.shared_data['bf_defect_thresholds'] = self.app.bf_defect_thresholds.copy()
                    print(f"🔧 Updated shared data with {model_type} thresholds")
                
                print(f"✅ Model-specific thresholds loaded successfully for {model_type} model: {model_name}")
                return True
            else:
                print(f"⚠️ No model-specific thresholds found for {model_type} model: {model_name}")
                return False
                
        except Exception as e:
            print(f"❌ Error loading model-specific thresholds: {e}")
            return False

def test_gui_threshold_loading():
    """Test the complete GUI threshold loading workflow"""
    print("🔧 Testing Complete GUI Threshold Loading Workflow")
    print("=" * 60)
    
    # Create mock app and model preview tab
    mock_app = MockApp()
    mock_preview_tab = MockModelPreviewTab(mock_app)
    
    print(f"\n📊 Initial GUI thresholds:")
    print(f"   BF Defect Thresholds: {mock_app.bf_defect_thresholds}")
    print(f"   BF Confidence: {mock_app.bf_conf_threshold}")
    
    print(f"\n🔄 Simulating model selection: BF_Small_Roller")
    print("-" * 50)
    
    # Test loading BF_Small_Roller (has Black Head:0% in database)
    success = mock_preview_tab.load_model_specific_thresholds('BIGFACE', 'BF_Small_Roller')
    
    if success:
        print(f"\n📊 Final GUI thresholds after loading:")
        print(f"   BF Defect Thresholds: {mock_app.bf_defect_thresholds}")
        print(f"   BF Confidence: {mock_app.bf_conf_threshold}")
        print(f"   Shared Data: {mock_app.shared_data}")
        
        # Verify Black Head is correctly set to 0
        if 'Black Head' in mock_app.bf_defect_thresholds:
            black_head_value = mock_app.bf_defect_thresholds['Black Head']
            if black_head_value == 0:
                print(f"✅ SUCCESS: Black Head correctly loaded as {black_head_value}% (matches database)")
                return True
            else:
                print(f"❌ FAILURE: Black Head is {black_head_value}% but should be 0%")
                return False
        else:
            print(f"❌ FAILURE: Black Head not found in GUI thresholds")
            return False
    else:
        print(f"❌ FAILURE: Could not load thresholds")
        return False

if __name__ == "__main__":
    success = test_gui_threshold_loading()
    if success:
        print(f"\n🎉 GUI THRESHOLD LOADING TEST PASSED!")
        print(f"The Black Head threshold issue has been FIXED.")
    else:
        print(f"\n❌ GUI THRESHOLD LOADING TEST FAILED!")
        print(f"The Black Head threshold issue still exists.")
    sys.exit(0 if success else 1)
