"""
Utility functions for WelVision Application
Contains CSV initialization and other shared utilities
"""

import csv
import os
from config import CSV_FILES, CSV_HEADERS

def initialize_bigface_database():
    """
    Initializes the BigFace database tables for inspection data (CSV removed).
    """
    from backend import initialize_bigface_database as init_bf_db
    return init_bf_db()

def initialize_od_database():
    """
    Initializes the OD database tables for inspection data (CSV removed).
    """
    from backend import initialize_od_database as init_od_db
    return init_od_db()

def initialize_all_database():
    """
    Initializes all database tables for the application (CSV removed).
    """
    initialize_bigface_database()
    initialize_od_database()
