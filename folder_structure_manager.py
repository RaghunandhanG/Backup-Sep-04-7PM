"""
Folder Structure Manager for WelVision System
===============================================

This module manages the complete folder structure for the roller inspection system,
including frame storage, reports, tracking data, and other system files.

Folder Structure Overview:
📂 inference/
├── bf/
│   ├── head_frames/
│   └── rejected_bf_frames/
├── od/
│   └── rejected_od_frames/

📂 model_preview/
├── bf_preview/
└── od_preview/

📂 diagnosis_reports/
├── overall/
│   ├── overall_report/
│   ├── status_chart/
│   └── defectwise_chart/
├── bigface/
│   ├── bigface_report/
│   ├── status_chart/
│   └── defectwise_chart/
├── od/
│   ├── od_report/
│   ├── status_chart/
│   └── defectwise_chart/
└── all/
    ├── all_report/
    ├── status_chart/
    └── defectwise_chart/

📂 settings_history/
├── bigface/
├── od/
└── all/

📂 system_report/

📂 session_tracking/
├── bigface/
│   └── bf_roller_tracking.csv
└── od/
    └── od_roller_tracking.csv

Author: WelVision AI Assistant
Created: July 2025
"""

import os
import datetime
from pathlib import Path
import json
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def get_desktop_root_path():
    """Get the desktop root path for all file saving operations"""
    try:
        desktop_path = Path(f"C:\\Users\\{os.getlogin()}\\Desktop")
        if not desktop_path.exists():
            desktop_path.mkdir(parents=True, exist_ok=True)
        return str(desktop_path)
    except Exception as e:
        logger.warning(f"Failed to get desktop path: {e}, using current directory")
        return "."

class FolderStructureManager:
    """Manages all folder structures for the WelVision system"""
    
    def __init__(self, base_path="."):
        """Initialize the folder structure manager
        
        Args:
            base_path (str): Base directory for all folder structures
        """
        self.base_path = Path(base_path)
        self.folder_config = self._get_folder_config()
        
    def _get_folder_config(self):
        """Define the complete folder structure configuration"""
        return {
            # Inference frame storage
            "inference": {
                "bf": {
                    "head_frames": "inference/bf/head_frames",
                    "rejected_bf_frames": "inference/bf/rejected_bf_frames"
                },
                "od": {
                    "rejected_od_frames": "inference/od/rejected_od_frames"
                }
            },
            
            # Model preview frames
            "model_preview": {
                "bf_preview": "model_preview/bf_preview",
                "od_preview": "model_preview/od_preview"
            },
            
            # Diagnosis reports and charts
            "diagnosis_reports": {
                "overall": {
                    "overall_report": "diagnosis_reports/overall/overall_report",
                    "status_chart": "diagnosis_reports/overall/status_chart",
                    "defectwise_chart": "diagnosis_reports/overall/defectwise_chart"
                },
                "bigface": {
                    "bigface_report": "diagnosis_reports/bigface/bigface_report",
                    "status_chart": "diagnosis_reports/bigface/status_chart",
                    "defectwise_chart": "diagnosis_reports/bigface/defectwise_chart"
                },
                "od": {
                    "od_report": "diagnosis_reports/od/od_report",
                    "status_chart": "diagnosis_reports/od/status_chart",
                    "defectwise_chart": "diagnosis_reports/od/defectwise_chart"
                },
                "all": {
                    "all_report": "diagnosis_reports/all/all_report",
                    "status_chart": "diagnosis_reports/all/status_chart",
                    "defectwise_chart": "diagnosis_reports/all/defectwise_chart"
                }
            },
            
            # Settings history exports
            "settings_history": {
                "bigface": "settings_history/bigface",
                "od": "settings_history/od",
                "all": "settings_history/all"
            },
            
            # System reports
            "system_report": "system_report",
            
            # Allow All Images folder structure
            "all_frames": {
                "all_bf_frames": "all_frames/all_bf_frames",
                "all_od_frames": "all_frames/all_od_frames"
            },
            
            # Session tracking CSV files
            "session_tracking": {
                "bigface": "session_tracking/bigface",
                "od": "session_tracking/od"
            }
        }
    
    def create_all_folders(self):
        """Create all folders in the structure"""
        created_folders = []
        
        def create_folder_recursive(config, parent_path=""):
            for key, value in config.items():
                if isinstance(value, dict):
                    create_folder_recursive(value, parent_path)
                else:
                    folder_path = self.base_path / value
                    if not folder_path.exists():
                        folder_path.mkdir(parents=True, exist_ok=True)
                        created_folders.append(str(folder_path))
                        logger.info(f"✅ Created folder: {folder_path}")
                    else:
                        logger.info(f"📁 Folder exists: {folder_path}")
        
        create_folder_recursive(self.folder_config)
        return created_folders
    
    def get_folder_path(self, category, subcategory=None, sub_subcategory=None):
        """Get the path for a specific folder
        
        Args:
            category (str): Main category (e.g., 'inference', 'diagnosis_reports')
            subcategory (str): Subcategory (e.g., 'bf', 'overall')
            sub_subcategory (str): Sub-subcategory (e.g., 'head_frames', 'status_chart')
            
        Returns:
            Path: Full path to the requested folder
        """
        try:
            config = self.folder_config[category]
            
            if subcategory:
                config = config[subcategory]
                
            if sub_subcategory:
                config = config[sub_subcategory]
            
            if isinstance(config, str):
                return self.base_path / config
            else:
                raise ValueError(f"Invalid folder path specification")
                
        except KeyError as e:
            raise ValueError(f"Invalid folder specification: {e}")
    
    def get_frame_save_path(self, model_type, frame_type, timestamp=None, frame_number=None):
        """Generate frame save path with timestamp and frame number
        
        Args:
            model_type (str): 'bf' or 'od'
            frame_type (str): Frame type (no longer used)
            timestamp (str): Optional timestamp (will generate if not provided)
            frame_number (int): Optional frame number
            
        Returns:
            str: Complete file path for frame saving
        """
        if not timestamp:
            timestamp = datetime.datetime.now().strftime("%d-%m-%Y-%H-%M-%S-%f")[:-3]
        
        # These frame types are no longer supported
        removed_frame_types = ['head_frames', 'rejected_bf_frames', 'rejected_od_frames']
        if frame_type in removed_frame_types:
            raise ValueError(f"Frame type '{frame_type}' has been removed and is no longer supported")
        
        # Map frame types to folder categories (currently empty - add new ones here if needed)
        folder_mapping = {
        }
        
        if frame_type not in folder_mapping:
            raise ValueError(f"Invalid frame type: {frame_type}")
        
        folder_path = self.get_folder_path(*folder_mapping[frame_type])
        
        # Ensure folder exists
        folder_path.mkdir(parents=True, exist_ok=True)
        
        # Generate filename
        if frame_number:
            filename = f"{timestamp}_{frame_number}.jpg"
        else:
            filename = f"{timestamp}.jpg"
        
        return str(folder_path / filename)
    
    def get_chart_save_path(self, report_type, chart_type, component_type=None, timestamp=None):
        """Generate chart save path for diagnosis reports
        
        Args:
            report_type (str): 'overall', 'bigface', 'od', 'all'
            chart_type (str): 'status_chart', 'defectwise_chart'
            component_type (str): Optional component type for filename
            timestamp (str): Optional timestamp
            
        Returns:
            str: Complete file path for chart saving
        """
        if not timestamp:
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        
        folder_path = self.get_folder_path('diagnosis_reports', report_type, chart_type)
        folder_path.mkdir(parents=True, exist_ok=True)
        
        # Generate filename
        if component_type:
            filename = f"{chart_type}_{report_type}_{component_type}_{timestamp}.png"
        else:
            filename = f"{chart_type}_{report_type}_{timestamp}.png"
        
        return str(folder_path / filename)
    
    def get_settings_export_path(self, model_type, timestamp=None, date_range=None):
        """Generate settings export path
        
        Args:
            model_type (str): 'BigFace', 'OD', 'All'
            timestamp (str): Optional timestamp
            date_range (str): Optional date range string
            
        Returns:
            str: Complete file path for settings export
        """
        if not timestamp:
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Map model types to folder names
        model_folder_map = {
            "BigFace": "bigface",
            "OD": "od", 
            "All": "all"
        }
        
        folder_name = model_folder_map.get(model_type, "all")
        folder_path = self.get_folder_path('settings_history', folder_name)
        folder_path.mkdir(parents=True, exist_ok=True)
        
        # Generate filename
        model_suffix = f"_{model_type}" if model_type != "All" else "_All"
        if date_range:
            filename = f"threshold_history{model_suffix}_{date_range}_{timestamp}.xlsx"
        else:
            filename = f"threshold_history{model_suffix}_{timestamp}.xlsx"
        
        return str(folder_path / filename)
    
    def get_system_report_path(self, timestamp=None):
        """Generate system report path
        
        Args:
            timestamp (str): Optional timestamp
            
        Returns:
            str: Complete file path for system report
        """
        if not timestamp:
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        
        folder_path = self.get_folder_path('system_report')
        folder_path.mkdir(parents=True, exist_ok=True)
        
        filename = f"WELVISION_System_Report_{timestamp}.txt"
        return str(folder_path / filename)
    
    def get_session_tracking_path(self, model_type):
        """Get session tracking CSV file path
        
        Args:
            model_type (str): 'bigface' or 'od'
            
        Returns:
            str: Complete file path for session tracking CSV
        """
        folder_path = self.get_folder_path('session_tracking', model_type.lower())
        folder_path.mkdir(parents=True, exist_ok=True)
        
        # Use consistent naming: bf_roller_tracking.csv and od_roller_tracking.csv
        if model_type.lower() == 'bigface':
            filename = "bf_roller_tracking.csv"
        else:
            filename = f"{model_type.lower()}_roller_tracking.csv"
        return str(folder_path / filename)
    
    def get_model_preview_path(self, model_type, timestamp=None, frame_number=None):
        """Generate model preview frame save path
        
        Args:
            model_type (str): 'bf' or 'od'
            timestamp (str): Optional timestamp
            frame_number (int): Optional frame number
            
        Returns:
            str: Complete file path for model preview frame
        """
        if not timestamp:
            timestamp = datetime.datetime.now().strftime("%d-%m-%Y-%H-%M-%S-%f")[:-3]
        
        folder_path = self.get_folder_path('model_preview', f"{model_type}_preview")
        folder_path.mkdir(parents=True, exist_ok=True)
        
        # Generate filename
        if frame_number:
            filename = f"{model_type}_preview_{timestamp}_{frame_number}.jpg"
        else:
            filename = f"{model_type}_preview_{timestamp}.jpg"
        
        return str(folder_path / filename)
    
    def cleanup_old_files(self, category, subcategory=None, max_files=1000, file_extension=None):
        """Clean up old files in a folder (FIFO - First In, First Out)
        
        Args:
            category (str): Folder category
            subcategory (str): Folder subcategory (can be nested like 'bf/rejected_bf_frames')
            max_files (int): Maximum number of files to keep
            file_extension (str): Optional file extension filter (e.g., '.jpg', '.png')
        """
        try:
            # Handle nested subcategory paths like 'bf/rejected_bf_frames'
            if subcategory and '/' in subcategory:
                # Split the subcategory into parts
                parts = subcategory.split('/')
                if len(parts) == 2:
                    folder_path = self.get_folder_path(category, parts[0], parts[1])
                else:
                    # For more complex paths, construct manually
                    config = self.folder_config[category]
                    for part in parts:
                        config = config[part]
                    folder_path = self.base_path / config
            elif subcategory:
                folder_path = self.get_folder_path(category, subcategory)
            else:
                folder_path = self.get_folder_path(category)
            
            if not folder_path.exists():
                return
            
            # Get all files in the folder
            if file_extension:
                files = list(folder_path.glob(f"*{file_extension}"))
            else:
                files = [f for f in folder_path.iterdir() if f.is_file()]
            
            # Sort by modification time (oldest first)
            files.sort(key=lambda x: x.stat().st_mtime)
            
            # Remove excess files
            if len(files) > max_files:
                files_to_remove = files[:-max_files]
                for file_path in files_to_remove:
                    try:
                        file_path.unlink()
                        logger.info(f"🗑️ Removed old file: {file_path}")
                    except Exception as e:
                        logger.error(f"❌ Error removing file {file_path}: {e}")
                
                logger.info(f"🧹 Cleaned up {len(files_to_remove)} old files from {folder_path}")
        
        except Exception as e:
            logger.error(f"❌ Error during cleanup of {category}/{subcategory if subcategory else ''}: {e}")
    
    def get_folder_info(self):
        """Get information about all folders in the structure
        
        Returns:
            dict: Information about folder structure
        """
        info = {
            "total_folders": 0,
            "existing_folders": 0,
            "missing_folders": 0,
            "folder_details": {}
        }
        
        def check_folder_recursive(config, parent_path=""):
            for key, value in config.items():
                if isinstance(value, dict):
                    check_folder_recursive(value, parent_path)
                else:
                    folder_path = self.base_path / value
                    info["total_folders"] += 1
                    
                    if folder_path.exists():
                        info["existing_folders"] += 1
                        # Count files in folder
                        file_count = len([f for f in folder_path.iterdir() if f.is_file()])
                        info["folder_details"][str(folder_path)] = {
                            "exists": True,
                            "file_count": file_count
                        }
                    else:
                        info["missing_folders"] += 1
                        info["folder_details"][str(folder_path)] = {
                            "exists": False,
                            "file_count": 0
                        }
        
        check_folder_recursive(self.folder_config)
        return info
    
    def export_folder_structure(self, output_file="folder_structure.json"):
        """Export the folder structure configuration to a JSON file
        
        Args:
            output_file (str): Output file path
        """
        try:
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(self.folder_config, f, indent=2, ensure_ascii=False)
            logger.info(f"✅ Folder structure exported to: {output_file}")
        except Exception as e:
            logger.error(f"❌ Error exporting folder structure: {e}")

# Create global instance with desktop root path
folder_manager = FolderStructureManager(get_desktop_root_path())

def initialize_folder_structure():
    """Initialize the complete folder structure"""
    logger.info("🚀 Initializing WelVision folder structure...")
    created_folders = folder_manager.create_all_folders()
    
    # Create initial CSV files for session tracking
    try:
        # BigFace tracking CSV
        bf_csv_path = folder_manager.get_session_tracking_path('bigface')
        if not os.path.exists(bf_csv_path):
            with open(bf_csv_path, 'w', encoding='utf-8') as f:
                f.write("roller_type,roller_id,defect_status,defects_detected,date,time,session_id,employee_id,start_time,stop_time\n")
            logger.info(f"✅ Created BF tracking CSV: {bf_csv_path}")
        
        # OD tracking CSV
        od_csv_path = folder_manager.get_session_tracking_path('od')
        if not os.path.exists(od_csv_path):
            with open(od_csv_path, 'w', encoding='utf-8') as f:
                f.write("roller_type,roller_id,defect_status,defects_detected,date,time,session_id,employee_id,start_time,stop_time\n")
            logger.info(f"✅ Created OD tracking CSV: {od_csv_path}")
        
    except Exception as e:
        logger.error(f"❌ Error creating tracking CSV files: {e}")
    
    logger.info(f"✅ Folder structure initialization complete! Created {len(created_folders)} new folders.")
    
    # Show folder info
    info = folder_manager.get_folder_info()
    logger.info(f"📊 Folder Structure Summary:")
    logger.info(f"   Total folders: {info['total_folders']}")
    logger.info(f"   Existing folders: {info['existing_folders']}")
    logger.info(f"   Missing folders: {info['missing_folders']}")
    
    return created_folders

# Utility functions for easy access
def get_frame_path(model_type, frame_type, timestamp=None, frame_number=None):
    """Get frame save path - utility function"""
    return folder_manager.get_frame_save_path(model_type, frame_type, timestamp, frame_number)

def get_chart_path(report_type, chart_type, component_type=None, timestamp=None):
    """Get chart save path - utility function"""
    return folder_manager.get_chart_save_path(report_type, chart_type, component_type, timestamp)

def get_settings_path(model_type, timestamp=None, date_range=None):
    """Get settings export path - utility function"""
    return folder_manager.get_settings_export_path(model_type, timestamp, date_range)

def get_system_report_path(timestamp=None):
    """Get system report path - utility function"""
    return folder_manager.get_system_report_path(timestamp)

def get_tracking_csv_path(model_type):
    """Get session tracking CSV path - utility function"""
    return folder_manager.get_session_tracking_path(model_type)

def cleanup_rejected_frames(model_type, max_files=1000):
    """Clean up rejected frames - utility function"""
    try:
        if model_type.lower() == 'bf':
            folder_path = folder_manager.get_folder_path('inference', 'bf', 'rejected_bf_frames')
        elif model_type.lower() == 'od':
            folder_path = folder_manager.get_folder_path('inference', 'od', 'rejected_od_frames')
        else:
            logger.error(f"❌ Invalid model type for cleanup: {model_type}")
            return
        
        if not folder_path.exists():
            return
        
        # Get all JPG files in the folder
        files = list(folder_path.glob("*.jpg"))
        
        # Sort by modification time (oldest first)
        files.sort(key=lambda x: x.stat().st_mtime)
        
        # Remove excess files
        if len(files) > max_files:
            files_to_remove = files[:-max_files]
            for file_path in files_to_remove:
                try:
                    file_path.unlink()
                    logger.info(f"🗑️ Removed old rejected frame: {file_path}")
                except Exception as e:
                    logger.error(f"❌ Error removing file {file_path}: {e}")
            
            logger.info(f"🧹 Cleaned up {len(files_to_remove)} old {model_type} rejected frames")
    
    except Exception as e:
        logger.error(f"❌ Error during {model_type} rejected frames cleanup: {e}")

# Utility functions for easy access
def get_frame_path(model_type, frame_type, timestamp=None, frame_number=None):
    """Get frame save path - utility function"""
    return folder_manager.get_frame_save_path(model_type, frame_type, timestamp, frame_number)

def get_chart_path(report_type, chart_type, component_type=None, timestamp=None):
    """Get chart save path - utility function"""
    return folder_manager.get_chart_save_path(report_type, chart_type, component_type, timestamp)

def get_settings_path(model_type, timestamp=None, date_range=None):
    """Get settings export path - utility function"""
    return folder_manager.get_settings_export_path(model_type, timestamp, date_range)

def get_system_report_path(timestamp=None):
    """Get system report path - utility function"""
    return folder_manager.get_system_report_path(timestamp)

def get_tracking_csv_path(model_type):
    """Get session tracking CSV path - utility function"""
    return folder_manager.get_session_tracking_path(model_type)

if __name__ == "__main__":
    # Initialize folder structure when run directly
    initialize_folder_structure()
    
    # Export folder configuration
    folder_manager.export_folder_structure()
    
    # Show folder information
    info = folder_manager.get_folder_info()
    print(f"\n📁 Folder Structure Report:")
    print(f"================================")
    for folder_path, details in info["folder_details"].items():
        status = "✅" if details["exists"] else "❌"
        print(f"{status} {folder_path} (Files: {details['file_count']})")
