#!/usr/bin/env python3
"""
Manual Head Classification Trigger Test Script
This script allows you to manually trigger head classification for immediate testing.
"""

import time
import sys
import os

def trigger_manual_head_classification():
    """
    Manually trigger head classification by setting a flag in shared_data.
    This is useful for testing when the physical sensor offset 2.2 is not available.
    """
    try:
        # This is a simple test - in a real scenario, you would need access to shared_data
        print("🎯 MANUAL HEAD CLASSIFICATION TRIGGER")
        print("=" * 50)
        print("This script simulates triggering the head classification sensor (offset 2.2)")
        print("To use this with the running system:")
        print("1. Make sure the WelVision application is running")
        print("2. In the application, set shared_data['manual_head_classification_trigger'] = True")
        print("3. The head classification processor will trigger immediately")
        print()
        print("💡 ALTERNATIVE TESTING METHODS:")
        print("1. Use BigFace presence sensor (automatically enabled for testing)")
        print("2. Check if sensor offset 2.2 is properly connected")
        print("3. Verify PLC communication is working")
        print()
        
        # Instructions for manual trigger in Python console
        print("🔧 TO MANUALLY TRIGGER FROM PYTHON CONSOLE:")
        print("If you have access to the main application instance:")
        print(">>> app.shared_data['manual_head_classification_trigger'] = True")
        print()
        print("🔍 TO CHECK SENSOR STATES:")
        print(">>> print(f\"BF Presence: {app.shared_data.get('bigface_presence', False)}\")")
        print(">>> print(f\"Head Sensor: {app.shared_data.get('head_classification_sensor', False)}\")")
        print(">>> print(f\"Test Sensor: {app.shared_data.get('head_classification_sensor_test', False)}\")")
        
        return True
        
    except Exception as e:
        print(f"❌ Error in manual trigger: {e}")
        return False

def check_head_classification_config():
    """Check if head classification configuration is properly set up."""
    try:
        print("\n🔧 CHECKING HEAD CLASSIFICATION CONFIGURATION:")
        print("-" * 50)
        
        # Check if head_classification.py exists
        if os.path.exists("head_classification.py"):
            print("✅ head_classification.py exists")
        else:
            print("❌ head_classification.py not found")
            return False
        
        # Check if config file exists
        if os.path.exists("head_classification_config.json"):
            print("✅ head_classification_config.json exists")
            
            # Try to load config
            try:
                import json
                with open("head_classification_config.json", 'r') as f:
                    config = json.load(f)
                    print(f"✅ Config loaded: min={config.get('min_mm')}mm, max={config.get('max_mm')}mm")
            except Exception as e:
                print(f"⚠️ Config file exists but couldn't load: {e}")
        else:
            print("⚠️ head_classification_config.json not found (will use defaults)")
        
        # Try to import HeadClassifier
        try:
            sys.path.append('.')
            from head_classification import HeadClassifier
            classifier = HeadClassifier()
            config = classifier.get_current_config()
            print("✅ HeadClassifier imported successfully")
            print(f"✅ Current thresholds: {config['min_mm']}-{config['max_mm']} mm")
            return True
        except Exception as e:
            print(f"❌ Failed to import HeadClassifier: {e}")
            return False
            
    except Exception as e:
        print(f"❌ Error checking configuration: {e}")
        return False

def main():
    """Main function for the test script."""
    print("🎯 HEAD CLASSIFICATION MANUAL TRIGGER TEST")
    print("=" * 60)
    
    # Check configuration
    config_ok = check_head_classification_config()
    
    # Show manual trigger instructions
    trigger_ok = trigger_manual_head_classification()
    
    if config_ok and trigger_ok:
        print("\n✅ HEAD CLASSIFICATION SYSTEM READY FOR TESTING")
        print("📋 NEXT STEPS:")
        print("1. Run the WelVision application")
        print("2. Go to the Inference tab")
        print("3. Trigger BigFace presence sensor OR use manual trigger")
        print("4. Watch for head classification results in BF feed")
    else:
        print("\n❌ ISSUES DETECTED - Please fix configuration first")

if __name__ == "__main__":
    main() 