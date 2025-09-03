#!/usr/bin/env python3
"""
Manual Head Classification Trigger Test Script
This script allows manual triggering of head classification for testing purposes
"""

import time
import sys
import os

def trigger_manual_head_classification():
    """Manually trigger head classification by setting a flag"""
    try:
        # Import required modules
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))
        
        # For this test, we'll create a simple trigger file that the main app can monitor
        trigger_file = "manual_head_classification_trigger.txt"
        
        with open(trigger_file, 'w') as f:
            f.write(f"MANUAL_TRIGGER:{time.time()}")
        
        print("🎯 MANUAL HEAD CLASSIFICATION TRIGGER ACTIVATED!")
        print(f"   - Created trigger file: {trigger_file}")
        print("   - Main application should process this trigger")
        print("   - Check console logs for head classification processing")
        print("   - Look for frames in captured_head_frames/ folder")
        
        return True
        
    except Exception as e:
        print(f"❌ Error creating manual trigger: {e}")
        return False

def test_head_classification_with_shared_data():
    """Test head classification using shared data approach (advanced)"""
    try:
        print("🎯 TESTING: Advanced shared data trigger (requires main app running)")
        
        # This would require the main application to be running with shared_data
        # For now, we'll just show how it would work
        print("   - This test requires the main WelVision app to be running")
        print("   - When implemented, it would set shared_data['manual_head_classification_trigger'] = True")
        print("   - The head classification processor would detect this and process a frame")
        
        return True
        
    except Exception as e:
        print(f"❌ Error with shared data test: {e}")
        return False

def check_head_classification_folder():
    """Check if head classification folder exists and show contents"""
    try:
        head_folder = "captured_head_frames"
        
        if os.path.exists(head_folder):
            files = os.listdir(head_folder)
            print(f"✅ HEAD CLASSIFICATION FOLDER: {head_folder}")
            print(f"   - Found {len(files)} files")
            
            if files:
                print("   - Recent files:")
                # Sort by modification time and show last 5
                files_with_time = [(f, os.path.getmtime(os.path.join(head_folder, f))) for f in files]
                files_with_time.sort(key=lambda x: x[1], reverse=True)
                
                for i, (filename, _) in enumerate(files_with_time[:5]):
                    print(f"     {i+1}. {filename}")
            else:
                print("   - Folder is empty")
        else:
            print(f"⚠️ HEAD CLASSIFICATION FOLDER: {head_folder} does not exist")
            print("   - Folder will be created when head classification runs")
            
        return True
        
    except Exception as e:
        print(f"❌ Error checking folder: {e}")
        return False

def test_head_classification_config():
    """Test head classification configuration"""
    try:
        config_file = "head_classification_config.json"
        
        if os.path.exists(config_file):
            import json
            with open(config_file, 'r') as f:
                config = json.load(f)
            
            print("✅ HEAD CLASSIFICATION CONFIG:")
            print(f"   - Min Distance: {config.get('min_mm')} mm")
            print(f"   - Max Distance: {config.get('max_mm')} mm")
            print(f"   - Roller Type: {config.get('roller_type')}")
            print(f"   - Roller Diameter: {config.get('roller_diameter')} mm")
            print(f"   - Pixel to MM: {config.get('pixel_to_mm')}")
        else:
            print(f"⚠️ HEAD CLASSIFICATION CONFIG: {config_file} not found")
            
        return True
        
    except Exception as e:
        print(f"❌ Error checking config: {e}")
        return False

def main():
    """Main test function"""
    print("🎯 MANUAL HEAD CLASSIFICATION TEST")
    print("=" * 50)
    
    # Check current state
    print("\n📋 CHECKING CURRENT STATE...")
    check_head_classification_folder()
    test_head_classification_config()
    
    # Offer options
    print("\n📋 TEST OPTIONS:")
    print("1. Create manual trigger file")
    print("2. Test advanced shared data trigger (requires main app)")
    print("3. Check folder contents again")
    print("4. Run all tests")
    print("0. Exit")
    
    while True:
        try:
            choice = input("\nEnter your choice (0-4): ").strip()
            
            if choice == "0":
                print("👋 Exiting test script")
                break
            elif choice == "1":
                trigger_manual_head_classification()
            elif choice == "2":
                test_head_classification_with_shared_data()
            elif choice == "3":
                check_head_classification_folder()
            elif choice == "4":
                print("🔄 Running all tests...")
                trigger_manual_head_classification()
                time.sleep(1)
                test_head_classification_with_shared_data()
                time.sleep(1)
                check_head_classification_folder()
            else:
                print("❌ Invalid choice. Please enter 0-4.")
                
        except KeyboardInterrupt:
            print("\n👋 Test interrupted by user")
            break
        except Exception as e:
            print(f"❌ Error: {e}")

if __name__ == "__main__":
    main() 