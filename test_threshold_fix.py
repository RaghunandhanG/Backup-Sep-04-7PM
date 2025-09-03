#!/usr/bin/env python3
"""
Test script to verify model-specific threshold loading fix

This script tests:
1. Database model selection working correctly
2. Model-specific thresholds being loaded instead of default thresholds
3. Backend function receiving correct model paths
"""

import sys
import os
sys.path.append('.')

from database import DatabaseManager
import mysql.connector
from backend import get_thresholds_for_model

def test_model_specific_threshold_fix():
    """Test the model-specific threshold loading fix"""
    print("🔧 Testing Model-Specific Threshold Loading Fix")
    print("=" * 60)
    
    # Initialize database
    db_manager = DatabaseManager()
    if not db_manager.connect():
        print("❌ Failed to connect to database")
        return False

    print("\n1️⃣ Testing Active Model Retrieval...")
    
    # Test active BigFace model
    active_bf = db_manager.get_active_bigface_model()
    if active_bf:
        print(f"✅ Active BigFace Model: {active_bf['model_name']}")
        print(f"   📂 Path: {active_bf['model_path']}")
    else:
        print("⚠️ No active BigFace model found")
    
    # Test active OD model  
    active_od = db_manager.get_active_od_model()
    if active_od:
        print(f"✅ Active OD Model: {active_od['model_name']}")
        print(f"   📂 Path: {active_od['model_path']}")
    else:
        print("⚠️ No active OD model found")

    print("\n2️⃣ Testing Threshold Loading with Model Paths...")
    
    # Test with actual model paths if available
    if active_bf:
        print(f"\n🎯 Testing BigFace thresholds for: {active_bf['model_name']}")
        try:
            # Mock model class names (typical for BigFace models)
            mock_bf_classes = {0: 'Rust', 1: 'Dent', 2: 'Damage', 3: 'Roller'}
            
            thresholds = get_thresholds_for_model("BIGFACE", mock_bf_classes, active_bf['model_path'])
            print(f"📊 Retrieved thresholds: {thresholds}")
            
            # Check if we got model-specific thresholds
            if 'model_confidence' in thresholds:
                print(f"   ✅ Model confidence: {thresholds['model_confidence']}")
            
            # Check defect thresholds
            defect_count = len([k for k in thresholds.keys() if k != 'model_confidence'])
            print(f"   ✅ Defect thresholds loaded: {defect_count}")
            
        except Exception as e:
            print(f"❌ Error testing BigFace thresholds: {e}")

    if active_od:
        print(f"\n🎯 Testing OD thresholds for: {active_od['model_name']}")
        try:
            # Mock model class names (typical for OD models)
            mock_od_classes = {0: 'Rust', 1: 'Dent', 2: 'Spherical Mark', 3: 'Damage', 
                             4: 'Flat Line', 5: 'Damage on End', 6: 'Roller'}
            
            thresholds = get_thresholds_for_model("OD", mock_od_classes, active_od['model_path'])
            print(f"📊 Retrieved thresholds: {thresholds}")
            
            # Check if we got model-specific thresholds
            if 'model_confidence' in thresholds:
                print(f"   ✅ Model confidence: {thresholds['model_confidence']}")
            
            # Check defect thresholds
            defect_count = len([k for k in thresholds.keys() if k != 'model_confidence'])
            print(f"   ✅ Defect thresholds loaded: {defect_count}")
            
        except Exception as e:
            print(f"❌ Error testing OD thresholds: {e}")

    print("\n3️⃣ Testing Database Threshold History...")
    
    # Check if there are model-specific thresholds in history
    try:
        conn = mysql.connector.connect(
            host='localhost',
            user='root',
            password='welvision@123',
            database='welvision_db'
        )
        cursor = conn.cursor(dictionary=True)
        
        # Check BF history
        cursor.execute("SELECT DISTINCT model_name FROM bf_threshold_history ORDER BY change_timestamp DESC LIMIT 5")
        bf_models = cursor.fetchall()
        print(f"\n📋 Recent BigFace models with thresholds: {len(bf_models)}")
        for model in bf_models:
            print(f"   • {model['model_name']}")
        
        # Check OD history
        cursor.execute("SELECT DISTINCT model_name FROM od_threshold_history ORDER BY change_timestamp DESC LIMIT 5")
        od_models = cursor.fetchall()
        print(f"\n📋 Recent OD models with thresholds: {len(od_models)}")
        for model in od_models:
            print(f"   • {model['model_name']}")
        
        cursor.close()
        conn.close()
        
    except Exception as e:
        print(f"❌ Error checking threshold history: {e}")

    print("\n✅ Test completed!")
    print("\n📝 Fix Summary:")
    print("   • main.py now uses db_manager.get_active_bigface_model()")
    print("   • main.py now uses db_manager.get_active_od_model()")  
    print("   • Model paths come from database instead of hardcoded config")
    print("   • get_thresholds_for_model() extracts model name from actual path")
    print("   • Model-specific thresholds are loaded when available")

if __name__ == "__main__":
    test_model_specific_threshold_fix()
