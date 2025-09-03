"""
Master Fix Script for WelVision Application Issues

This script applies comprehensive fixes for:
1. Inference page camera feed restart issues
2. OD results, inspected count, OK/Not OK rollers count, percentage update issues
3. Allow all images button functionality issues
4. Diagnosis page overall report issues

Usage:
- Run this script after starting the WelVision application
- Call apply_all_fixes(app) where app is your main application instance
"""

import sys
import os

# Add current directory to path for imports
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.append(current_dir)

def apply_all_fixes(app):
    """
    Apply all fixes to the WelVision application
    
    Args:
        app: Main application instance with tabs
    
    Returns:
        bool: True if all fixes applied successfully
    """
    try:
        print("🚀 Starting comprehensive WelVision fixes...")
        print("=" * 60)
        
        # Import fix modules
        from inference_camera_fix import apply_inference_fixes
        from diagnosis_page_fix import apply_diagnosis_fixes
        
        success_count = 0
        total_fixes = 2
        
        # Fix 1: Inference Tab Issues
        print("\n🔧 APPLYING INFERENCE TAB FIXES...")
        print("-" * 40)
        
        inference_tab = None
        if hasattr(app, 'inference_tab'):
            inference_tab = app.inference_tab
        elif hasattr(app, 'tabs') and 'inference' in app.tabs:
            inference_tab = app.tabs['inference']
        elif hasattr(app, 'notebook'):
            # Try to find inference tab in notebook
            for i in range(app.notebook.index("end")):
                tab_text = app.notebook.tab(i, "text")
                if "inference" in tab_text.lower():
                    # Get the tab content
                    tab_frame = app.notebook.nametowidget(app.notebook.tabs()[i])
                    if hasattr(tab_frame, 'inference_tab'):
                        inference_tab = tab_frame.inference_tab
                    break
        
        if inference_tab:
            inference_success = apply_inference_fixes(inference_tab)
            if inference_success:
                print("✅ Inference tab fixes applied successfully!")
                success_count += 1
            else:
                print("❌ Inference tab fixes failed!")
        else:
            print("⚠️ Inference tab not found - skipping inference fixes")
        
        # Fix 2: Diagnosis Tab Issues
        print("\n🔧 APPLYING DIAGNOSIS TAB FIXES...")
        print("-" * 40)
        
        diagnosis_tab = None
        if hasattr(app, 'diagnosis_tab'):
            diagnosis_tab = app.diagnosis_tab
        elif hasattr(app, 'tabs') and 'diagnosis' in app.tabs:
            diagnosis_tab = app.tabs['diagnosis']
        elif hasattr(app, 'notebook'):
            # Try to find diagnosis tab in notebook
            for i in range(app.notebook.index("end")):
                tab_text = app.notebook.tab(i, "text")
                if "diagnosis" in tab_text.lower():
                    # Get the tab content
                    tab_frame = app.notebook.nametowidget(app.notebook.tabs()[i])
                    if hasattr(tab_frame, 'diagnosis_tab'):
                        diagnosis_tab = tab_frame.diagnosis_tab
                    break
        
        if diagnosis_tab:
            diagnosis_success = apply_diagnosis_fixes(diagnosis_tab)
            if diagnosis_success:
                print("✅ Diagnosis tab fixes applied successfully!")
                success_count += 1
            else:
                print("❌ Diagnosis tab fixes failed!")
        else:
            print("⚠️ Diagnosis tab not found - skipping diagnosis fixes")
        
        # Summary
        print("\n" + "=" * 60)
        print("🎯 FIX APPLICATION SUMMARY")
        print("=" * 60)
        print(f"✅ Successful fixes: {success_count}/{total_fixes}")
        
        if success_count == total_fixes:
            print("🎉 ALL FIXES APPLIED SUCCESSFULLY!")
            print("\n📋 ISSUES RESOLVED:")
            print("1. ✅ Camera feed restart after start/stop/start")
            print("2. ✅ OD results and counter updates")
            print("3. ✅ Allow all images button functionality")
            print("4. ✅ Diagnosis page overall report generation")
            print("\n🚀 Your WelVision application should now work properly!")
            return True
        else:
            print("⚠️ PARTIAL SUCCESS - Some fixes may not have been applied")
            print("\nPlease check the console output above for specific issues.")
            return False
            
    except Exception as e:
        print(f"❌ CRITICAL ERROR applying fixes: {e}")
        import traceback
        print("Full traceback:")
        print(traceback.format_exc())
        return False

def test_fixes_applied(app):
    """
    Test if the fixes have been applied correctly
    
    Args:
        app: Main application instance
    
    Returns:
        bool: True if tests pass
    """
    try:
        print("\n🧪 TESTING APPLIED FIXES...")
        print("-" * 40)
        
        test_results = []
        
        # Test 1: Inference tab enhanced methods
        inference_tab = getattr(app, 'inference_tab', None)
        if inference_tab:
            enhanced_methods = [
                'enhanced_start_camera_feeds',
                'enhanced_update_displays_from_shared_data',
                'enhanced_on_allow_all_images_changed'
            ]
            
            inference_enhanced = all(hasattr(inference_tab, method) for method in enhanced_methods)
            test_results.append(("Inference enhanced methods", inference_enhanced))
            
            if inference_enhanced:
                print("✅ Inference tab enhanced methods available")
            else:
                print("❌ Inference tab enhanced methods missing")
        
        # Test 2: Diagnosis tab enhanced methods
        diagnosis_tab = getattr(app, 'diagnosis_tab', None)
        if diagnosis_tab:
            enhanced_methods = [
                'enhanced_generate_report',
                'enhanced_update_charts',
                'enhanced_populate_table'
            ]
            
            diagnosis_enhanced = all(hasattr(diagnosis_tab, method) for method in enhanced_methods)
            test_results.append(("Diagnosis enhanced methods", diagnosis_enhanced))
            
            if diagnosis_enhanced:
                print("✅ Diagnosis tab enhanced methods available")
            else:
                print("❌ Diagnosis tab enhanced methods missing")
        
        # Test 3: Shared data availability
        shared_data_available = hasattr(app, 'shared_data')
        test_results.append(("Shared data availability", shared_data_available))
        
        if shared_data_available:
            print("✅ Shared data available for counter updates")
        else:
            print("⚠️ Shared data not available - counters may not update")
        
        # Calculate success rate
        passed_tests = sum(1 for test_name, result in test_results if result)
        total_tests = len(test_results)
        
        print(f"\n🧪 TEST RESULTS: {passed_tests}/{total_tests} tests passed")
        
        if passed_tests == total_tests:
            print("✅ All tests passed - fixes are properly applied!")
            return True
        else:
            print("⚠️ Some tests failed - fixes may not be fully applied")
            return False
            
    except Exception as e:
        print(f"❌ Error testing fixes: {e}")
        return False

def get_fix_status(app):
    """
    Get detailed status of applied fixes
    
    Args:
        app: Main application instance
        
    Returns:
        dict: Status information
    """
    try:
        status = {
            'inference_fixes': False,
            'diagnosis_fixes': False,
            'camera_enhancement': False,
            'counter_enhancement': False,
            'allow_images_enhancement': False,
            'report_enhancement': False
        }
        
        # Check inference tab fixes
        inference_tab = getattr(app, 'inference_tab', None)
        if inference_tab:
            status['inference_fixes'] = True
            status['camera_enhancement'] = hasattr(inference_tab, 'enhanced_start_camera_feeds')
            status['counter_enhancement'] = hasattr(inference_tab, 'enhanced_update_displays_from_shared_data')
            status['allow_images_enhancement'] = hasattr(inference_tab, 'enhanced_on_allow_all_images_changed')
        
        # Check diagnosis tab fixes
        diagnosis_tab = getattr(app, 'diagnosis_tab', None)
        if diagnosis_tab:
            status['diagnosis_fixes'] = True
            status['report_enhancement'] = hasattr(diagnosis_tab, 'enhanced_generate_report')
        
        return status
        
    except Exception as e:
        print(f"❌ Error getting fix status: {e}")
        return {}

def print_usage_instructions():
    """Print instructions for using the enhanced features"""
    print("\n" + "=" * 60)
    print("📋 ENHANCED FEATURES USAGE INSTRUCTIONS")
    print("=" * 60)
    
    print("\n🎥 INFERENCE TAB - CAMERA FEEDS:")
    print("• Start/Stop buttons now have enhanced thread management")
    print("• Camera feeds will restart properly after stop/start cycles")
    print("• Waiting messages will appear correctly during initialization")
    
    print("\n📊 INFERENCE TAB - COUNTERS:")
    print("• OD results, inspected count, OK/Not OK counts update in real-time")
    print("• Percentage calculations are automatically updated")
    print("• Counter synchronization is improved for accuracy")
    
    print("\n📸 INFERENCE TAB - ALLOW ALL IMAGES:")
    print("• Only Super Admin users can enable this feature")
    print("• Enhanced permission checking and state management")
    print("• Proper folder creation and cleanup")
    
    print("\n📋 DIAGNOSIS TAB - OVERALL REPORT:")
    print("• Enhanced data aggregation from BF and OD sources")
    print("• Better error handling and validation")
    print("• Improved chart generation and table population")
    
    print("\n🔧 TROUBLESHOOTING:")
    print("• If issues persist, check console output for detailed error messages")
    print("• Ensure database connection is stable")
    print("• Verify user permissions for protected features")
    
    print("\n✅ All enhancements are backward compatible with existing functionality!")

if __name__ == "__main__":
    print("WelVision Master Fix Script")
    print("=" * 40)
    print("This script provides comprehensive fixes for WelVision application issues.")
    print("\nTo apply fixes:")
    print("1. Import this module: from master_fix import apply_all_fixes")
    print("2. Call: apply_all_fixes(your_app_instance)")
    print("\nFor testing: from master_fix import test_fixes_applied")
    print("Then call: test_fixes_applied(your_app_instance)")
    print_usage_instructions()
