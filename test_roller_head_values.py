#!/usr/bin/env python3
"""
Test script to verify High Head/Down Head values are properly retrieved from database
"""

from database import DatabaseManager

def test_roller_head_values():
    """Test if roller head values are properly retrieved"""
    try:
        db = DatabaseManager()
        if not db.connect():
            print("❌ Failed to connect to database")
            return
        
        print("🔍 Testing roller head values retrieval...")
        
        # Check existing roller records
        cursor = db.connection.cursor(dictionary=True)
        cursor.execute("SELECT name, roller_type, min_distance, max_distance FROM roller_informations LIMIT 5")
        results = cursor.fetchall()
        
        print(f"\n📊 Found {len(results)} roller records:")
        for r in results:
            print(f"  • Roller: {r['name']}, Type: {r['roller_type']}, Min: {r['min_distance']}, Max: {r['max_distance']}")
        
        # Test get_roller_by_type method with min_distance and max_distance
        if results:
            test_roller_type = results[0]['roller_type']
            print(f"\n🧪 Testing get_roller_by_type for '{test_roller_type}'...")
            
            roller_info = db.get_roller_by_type(test_roller_type)
            if roller_info:
                print("✅ Successfully retrieved roller info:")
                print(f"  • Name: {roller_info.get('name', 'N/A')}")
                print(f"  • Type: {roller_info.get('roller_type', 'N/A')}")
                print(f"  • Outer Diameter: {roller_info.get('outer_diameter', 'N/A')}mm")
                print(f"  • Dimple Diameter: {roller_info.get('dimple_diameter', 'N/A')}mm")
                print(f"  • Small Diameter: {roller_info.get('small_diameter', 'N/A')}mm")
                print(f"  • Length: {roller_info.get('length', 'N/A')}mm")
                print(f"  • High Head (min_distance): {roller_info.get('min_distance', 'N/A')} pixels")
                print(f"  • Down Head (max_distance): {roller_info.get('max_distance', 'N/A')} pixels")
                
                if 'min_distance' in roller_info and 'max_distance' in roller_info:
                    print("✅ High Head and Down Head values are now available!")
                else:
                    print("❌ High Head and Down Head values are missing from the result")
            else:
                print("❌ No roller info found")
        else:
            print("ℹ️ No roller records found in database")
        
        cursor.close()
        db.close()
        
    except Exception as e:
        print(f"❌ Error testing roller head values: {e}")

if __name__ == "__main__":
    test_roller_head_values()
