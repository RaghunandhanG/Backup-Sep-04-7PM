#!/usr/bin/env python3
"""
Simple test to check database connection and active models
"""

import sys
sys.path.append('.')

try:
    from database import DatabaseManager
    
    print("🔧 Testing Database Connection and Active Models")
    print("=" * 50)
    
    # Initialize database
    db_manager = DatabaseManager()
    if not db_manager.connect():
        print("❌ Failed to connect to database")
        exit(1)
    
    print("✅ Database connected successfully")
    
    # Test active models
    print("\n🎯 Testing Active Model Retrieval...")
    
    active_bf = db_manager.get_active_bigface_model()
    if active_bf:
        print(f"✅ Active BigFace Model: {active_bf['model_name']}")
        print(f"   📂 Path: {active_bf['model_path']}")
    else:
        print("⚠️ No active BigFace model found")
    
    active_od = db_manager.get_active_od_model()
    if active_od:
        print(f"✅ Active OD Model: {active_od['model_name']}")
        print(f"   📂 Path: {active_od['model_path']}")
    else:
        print("⚠️ No active OD model found")
    
    print("\n✅ Test completed!")
    
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()
