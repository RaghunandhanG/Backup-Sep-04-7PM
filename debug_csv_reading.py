#!/usr/bin/env python3
"""
Debug CSV reading to see what values are being read
"""

import pandas as pd
import json

# Test BF CSV reading
print("🔧 DEBUGGING CSV READING")
print("=" * 50)

bf_csv_path = r"session_tracking\bigface\bf_roller_tracking.csv"
od_csv_path = r"session_tracking\od\od_roller_tracking.csv"

print("📂 Testing BF CSV reading:")
if True:  # os.path.exists(bf_csv_path):
    df = pd.read_csv(bf_csv_path)
    print(f"   📊 Columns: {list(df.columns)}")
    print(f"   📊 Shape: {df.shape}")
    
    for idx, row in df.iterrows():
        print(f"\n   📋 Row {idx}:")
        for col in df.columns:
            print(f"      {col}: '{row[col]}' (type: {type(row[col])})")
        
        # Test defects_detected parsing
        defects_value = row['defects_detected']
        print(f"      🔍 Testing defects_detected: '{defects_value}'")
        try:
            defects = json.loads(defects_value)
            print(f"      ✅ Parsed as: {defects}")
        except json.JSONDecodeError as e:
            print(f"      ❌ JSON parse error: {e}")
        except Exception as e:
            print(f"      ❌ Other error: {e}")

print("\n📂 Testing OD CSV reading:")
if True:  # os.path.exists(od_csv_path):
    df = pd.read_csv(od_csv_path)
    print(f"   📊 Columns: {list(df.columns)}")
    print(f"   📊 Shape: {df.shape}")
    
    for idx, row in df.iterrows():
        print(f"\n   📋 Row {idx}:")
        for col in df.columns:
            print(f"      {col}: '{row[col]}' (type: {type(row[col])})")
        
        # Test defects_detected parsing
        defects_value = row['defects_detected']
        print(f"      🔍 Testing defects_detected: '{defects_value}'")
        try:
            defects = json.loads(defects_value)
            print(f"      ✅ Parsed as: {defects}")
        except json.JSONDecodeError as e:
            print(f"      ❌ JSON parse error: {e}")
        except Exception as e:
            print(f"      ❌ Other error: {e}")
