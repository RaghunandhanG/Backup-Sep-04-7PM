#!/usr/bin/env python3
"""
Debug the threshold loading issue for head train model
"""

import mysql.connector
import json
import os
import re

def debug_head_model_thresholds():
    """Debug why head train model thresholds are not loading properly"""
    
    conn = mysql.connector.connect(
        host='localhost',
        user='root',
        password='welvision@123',
        database='welvision_db'
    )
    cursor = conn.cursor(dictionary=True)
    
    print("🔍 DEBUGGING HEAD TRAIN MODEL THRESHOLD LOADING")
    print("=" * 70)
    
    # Check what's in bf_threshold_history for head train model
    print("\n1️⃣ Checking bf_threshold_history for head train model:")
    cursor.execute("""
        SELECT model_name, defect_threshold, model_threshold, change_timestamp 
        FROM bf_threshold_history 
        WHERE model_name LIKE '%head%' 
        ORDER BY change_timestamp DESC LIMIT 10
    """)
    
    head_results = cursor.fetchall()
    if head_results:
        for result in head_results:
            print(f"   📋 Model: '{result['model_name']}'")
            print(f"   📊 Defect Thresholds: '{result['defect_threshold']}'")
            print(f"   🎯 Model Confidence: {result['model_threshold']}")
            print(f"   📅 Timestamp: {result['change_timestamp']}")
            print("   " + "-" * 50)
    else:
        print("   ❌ No records found for head train model")
    
    # Check exact model name extraction
    print("\n2️⃣ Testing model name extraction:")
    test_path = r"C:\Users\NBC\Downloads\head train 12 - 4 39 PM.pt"
    model_filename = os.path.basename(test_path)
    extracted_name = os.path.splitext(model_filename)[0]
    print(f"   📂 Full Path: {test_path}")
    print(f"   📄 Filename: {model_filename}")
    print(f"   🎯 Extracted Name: '{extracted_name}'")
    
    # Check if exact match exists
    print(f"\n3️⃣ Checking for exact match in database:")
    cursor.execute("""
        SELECT model_name, defect_threshold, model_threshold 
        FROM bf_threshold_history 
        WHERE model_name = %s 
        ORDER BY change_timestamp DESC LIMIT 1
    """, (extracted_name,))
    
    exact_match = cursor.fetchone()
    if exact_match:
        print(f"   ✅ EXACT MATCH FOUND:")
        print(f"   📋 Model: '{exact_match['model_name']}'")
        print(f"   📊 Defect Thresholds: '{exact_match['defect_threshold']}'")
        print(f"   🎯 Model Confidence: {exact_match['model_threshold']}")
        
        # Parse the defect threshold string
        if exact_match['defect_threshold']:
            print(f"\n4️⃣ Parsing defect threshold string:")
            pattern = r'([^:]+):(\d+)%'
            matches = re.findall(pattern, exact_match['defect_threshold'])
            for defect_name, value in matches:
                defect_name = defect_name.strip()
                print(f"   🔧 '{defect_name}' = {value}%")
    else:
        print(f"   ❌ NO EXACT MATCH FOUND for '{extracted_name}'")
        
        # Show all model names for comparison
        print(f"\n   📋 All BIGFACE model names in database:")
        cursor.execute("SELECT DISTINCT model_name FROM bf_threshold_history ORDER BY model_name")
        all_models = cursor.fetchall()
        for model in all_models:
            print(f"      - '{model['model_name']}'")
    
    # Check current_thresholds fallback
    print(f"\n5️⃣ Checking current_thresholds fallback:")
    cursor.execute("SELECT * FROM current_thresholds WHERE model_type = 'BIGFACE'")
    fallback_result = cursor.fetchone()
    if fallback_result:
        print(f"   📊 Fallback data: {fallback_result['threshold_data']}")
    else:
        print(f"   ❌ No fallback found")
    
    cursor.close()
    conn.close()

if __name__ == "__main__":
    debug_head_model_thresholds()
