#!/usr/bin/env python3
"""
Automatic CSV Sync Script
=========================

Lightweight script that can be called from the inspection process
to automatically sync new data to the database.

Usage:
    python auto_csv_sync.py
    python auto_csv_sync.py --od-only      # Sync only OD data
    python auto_csv_sync.py --bf-only      # Sync only BigFace data
"""

import sys
import os
from csv_database_integration import CSVDatabaseIntegrator

def quick_sync(sync_type='all'):
    """
    Quick synchronization for real-time updates
    
    Args:
        sync_type: 'all', 'od', 'bf', 'defects', 'sessions', 'predictions'
    """
    integrator = CSVDatabaseIntegrator()
    
    if not integrator.connect_database():
        print("❌ Database connection failed")
        return False
    
    try:
        if sync_type in ['all', 'defects']:
            integrator.sync_defect_logs()
        
        if sync_type in ['all', 'sessions']:
            integrator.sync_inspection_sessions()
        
        if sync_type in ['all', 'predictions']:
            integrator.sync_predictions()
        
        if sync_type == 'od':
            if os.path.exists('od_defects_log.csv'):
                integrator._sync_od_defects()
            if os.path.exists('od_inspection_sessions.csv'):
                integrator._sync_od_sessions()
            if os.path.exists('od_predictions.csv'):
                integrator._sync_od_predictions()
        
        if sync_type == 'bf':
            if os.path.exists('bigface_defects_log.csv'):
                integrator._sync_bf_defects()
            if os.path.exists('bf_inspection_sessions.csv'):
                integrator._sync_bf_sessions()
            if os.path.exists('bf_predictions.csv'):
                integrator._sync_bf_predictions()
        
        return True
    
    except Exception as e:
        print(f"❌ Quick sync failed: {e}")
        return False
    
    finally:
        if integrator.db_manager.connection and integrator.db_manager.connection.is_connected():
            integrator.db_manager.disconnect()

def main():
    """Main function for command line usage"""
    if len(sys.argv) > 1:
        if sys.argv[1] == "--od-only":
            quick_sync('od')
        elif sys.argv[1] == "--bf-only":
            quick_sync('bf')
        elif sys.argv[1] == "--defects-only":
            quick_sync('defects')
        elif sys.argv[1] == "--sessions-only":
            quick_sync('sessions')
        elif sys.argv[1] == "--predictions-only":
            quick_sync('predictions')
        else:
            print("❌ Unknown option. Available: --od-only, --bf-only, --defects-only, --sessions-only, --predictions-only")
    else:
        quick_sync('all')

if __name__ == "__main__":
    main() 