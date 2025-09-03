#!/usr/bin/env python3
"""
Test database connectivity for dynamic threshold loading
"""

def test_database_connectivity():
    """Test that we can connect to database and query thresholds"""
    print("🔌 TESTING DATABASE CONNECTIVITY")
    print("=" * 40)
    
    try:
        import mysql.connector
        from config import get_db_config
        
        config = get_db_config()
        print(f"📋 Database config: {config['host']}:{config['port']}/{config['database']}")
        
        connection = mysql.connector.connect(**config)
        cursor = connection.cursor()
        
        # Test query for head train model
        query = """
        SELECT class_name, confidence_threshold 
        FROM bf_threshold_history 
        WHERE model_name = %s 
        ORDER BY id DESC
        """
        
        model_name = 'head train 12 - 4 39 PM'
        print(f"🔍 Querying for model: '{model_name}'")
        
        cursor.execute(query, (model_name,))
        results = cursor.fetchall()
        
        print(f"📊 Found {len(results)} threshold entries:")
        for class_name, confidence_threshold in results:
            print(f"   • {class_name}: {confidence_threshold}%")
        
        cursor.close()
        connection.close()
        
        print(f"✅ Database connectivity: SUCCESS")
        return results
        
    except Exception as e:
        print(f"❌ Database connectivity: FAILED")
        print(f"   Error: {e}")
        return []

def simulate_dynamic_fix():
    """Simulate the dynamic fix logic"""
    print(f"\n🔧 SIMULATING DYNAMIC FIX")
    print("=" * 40)
    
    # Simulate receiving fallback threshold format
    fallback_thresholds = {'threshold': 0.2335, 'model_name': 'head train 12 - 4 39 PM'}
    test_label = 'roller'
    
    print(f"📥 Received fallback format: {fallback_thresholds}")
    print(f"🎯 Looking for threshold for: '{test_label}'")
    
    # Get database results
    db_results = test_database_connectivity()
    
    if db_results:
        # Look for the label
        threshold_value = None
        for class_name, confidence_threshold in db_results:
            if class_name.lower() == test_label.lower():
                threshold_value = confidence_threshold
                print(f"🎉 FOUND: '{test_label}' → {threshold_value}% (from database)")
                break
        
        if threshold_value is None:
            threshold_value = 50
            print(f"⚠️ NOT FOUND: '{test_label}' → using default {threshold_value}%")
    else:
        threshold_value = 50
        print(f"❌ DATABASE FAILED: using fallback {threshold_value}%")
    
    print(f"\n🎯 FINAL RESULT: '{test_label}' will use {threshold_value}% threshold")

if __name__ == "__main__":
    simulate_dynamic_fix()
