"""
Diagnosis Page Overall Report Fix

This module fixes the diagnosis page overall report issues by:
1. Ensuring proper data retrieval from database
2. Fixing data aggregation logic
3. Improving report generation reliability
4. Adding data validation and error handling
"""

import tkinter as tk
import tkinter.messagebox as messagebox
from datetime import datetime, timedelta
import pandas as pd
import matplotlib.pyplot as plt
from database import db_manager

class DiagnosisReportFix:
    """Fix class for diagnosis page overall report issues"""
    
    def __init__(self, diagnosis_tab):
        self.diagnosis_tab = diagnosis_tab
        self.app = diagnosis_tab.app if hasattr(diagnosis_tab, 'app') else None
    
    def fix_overall_report_generation(self):
        """Fix the overall report generation with enhanced data handling"""
        print("🔧 Fixing overall report generation...")
        
        def enhanced_generate_report(self, show_popup=False):
            """Enhanced report generation with better error handling and data validation"""
            try:
                print("🔄 Enhanced report generation started")
                
                # Clear existing data
                self.clear_table()
                
                # Get filter values
                report_type = self.report_type_var.get()
                component_type = self.component_type_var.get()
                from_date = self.from_date_var.get()
                to_date = self.to_date_var.get()
                
                print(f"🔍 Generating {report_type} report:")
                print(f"   Component: {component_type}")
                print(f"   Date range: {from_date} to {to_date}")
                
                # Validate date range
                if not self.validate_date_range(from_date, to_date):
                    return
                
                # Get data based on report type with enhanced error handling
                self.current_report_data = []
                
                try:
                    if report_type == "BigFace":
                        self.current_report_data = db_manager.get_bf_report_data(
                            from_date=from_date, to_date=to_date,
                            component_type=component_type, monthly_report=False
                        )
                        print(f"✅ Retrieved {len(self.current_report_data)} BF records")
                        
                    elif report_type == "OD":
                        self.current_report_data = db_manager.get_od_report_data(
                            from_date=from_date, to_date=to_date,
                            component_type=component_type, monthly_report=False
                        )
                        print(f"✅ Retrieved {len(self.current_report_data)} OD records")
                        
                    else:  # Overall
                        print("🔄 Generating Overall report with enhanced logic...")
                        self.current_report_data = self.enhanced_get_overall_report_data(
                            from_date=from_date, to_date=to_date,
                            component_type=component_type
                        )
                        print(f"✅ Retrieved {len(self.current_report_data)} Overall records")
                
                except Exception as data_error:
                    print(f"❌ Error retrieving {report_type} data: {data_error}")
                    messagebox.showerror("Data Error", 
                        f"Error retrieving {report_type} data:\n{data_error}\n\n"
                        "Please check your database connection and try again.")
                    return
                
                # Validate retrieved data
                if not self.current_report_data:
                    print(f"⚠️ No data found for {report_type} report")
                    messagebox.showwarning("No Data Found",
                        f"No {report_type} data found for the selected criteria:\n\n"
                        f"Date range: {from_date} to {to_date}\n"
                        f"Component: {component_type}\n\n"
                        "Try adjusting your filter criteria.")
                    return
                
                # Populate table with validation
                self.populate_table()
                
                # Update charts with error handling
                try:
                    self.update_charts()
                    print("✅ Charts updated successfully")
                except Exception as chart_error:
                    print(f"⚠️ Chart update error: {chart_error}")
                    # Continue without charts
                
                print(f"✅ Enhanced {report_type} report generated with {len(self.current_report_data)} records")
                
                # Show success popup if requested
                if show_popup:
                    messagebox.showinfo("Report Generated",
                        f"✅ {report_type} Report Generated Successfully!\n\n"
                        f"📊 Records found: {len(self.current_report_data)}\n"
                        f"📅 Date range: {from_date} to {to_date}\n"
                        f"🔧 Component: {component_type}\n\n"
                        f"📋 Report is displayed in the table below.\n"
                        f"💾 Use 'Export to Excel' button to save to file.")
                
            except Exception as e:
                print(f"❌ Error in enhanced report generation: {e}")
                messagebox.showerror("Report Generation Error",
                    f"An error occurred while generating the report:\n{e}\n\n"
                    "Please try again or contact support.")
        
        def enhanced_get_overall_report_data(self, from_date, to_date, component_type):
            """Enhanced overall report data retrieval with better BF+OD matching"""
            try:
                print("🔄 Enhanced overall report data retrieval...")
                
                # Get BF and OD data separately
                bf_data = db_manager.get_bf_report_data(
                    from_date=from_date, to_date=to_date,
                    component_type=component_type, monthly_report=False
                )
                
                od_data = db_manager.get_od_report_data(
                    from_date=from_date, to_date=to_date,
                    component_type=component_type, monthly_report=False
                )
                
                print(f"📊 Retrieved BF data: {len(bf_data) if bf_data else 0} records")
                print(f"📊 Retrieved OD data: {len(od_data) if od_data else 0} records")
                
                # If no data, return empty list
                if not bf_data and not od_data:
                    print("⚠️ No BF or OD data available for overall report")
                    return []
                
                # Create overall records by matching BF and OD data
                overall_records = []
                
                # Convert to DataFrames for easier processing
                if bf_data:
                    bf_df = pd.DataFrame(bf_data)
                else:
                    bf_df = pd.DataFrame()
                    
                if od_data:
                    od_df = pd.DataFrame(od_data)
                else:
                    od_df = pd.DataFrame()
                
                # Get unique sessions from both datasets
                sessions = set()
                if not bf_df.empty and 'employee_id' in bf_df.columns and 'report_date' in bf_df.columns:
                    bf_sessions = set(zip(bf_df['employee_id'], bf_df['report_date']))
                    sessions.update(bf_sessions)
                    
                if not od_df.empty and 'employee_id' in od_df.columns and 'report_date' in od_df.columns:
                    od_sessions = set(zip(od_df['employee_id'], od_df['report_date']))
                    sessions.update(od_sessions)
                
                print(f"📊 Found {len(sessions)} unique sessions for overall report")
                
                # Create overall records for each session
                for employee_id, report_date in sessions:
                    try:
                        overall_record = self.create_overall_record(
                            employee_id, report_date, bf_df, od_df, component_type
                        )
                        if overall_record:
                            overall_records.append(overall_record)
                    except Exception as record_error:
                        print(f"⚠️ Error creating overall record for {employee_id}, {report_date}: {record_error}")
                        continue
                
                print(f"✅ Created {len(overall_records)} overall records")
                return overall_records
                
            except Exception as e:
                print(f"❌ Error in enhanced overall report data retrieval: {e}")
                return []
        
        def create_overall_record(self, employee_id, report_date, bf_df, od_df, component_type):
            """Create a single overall record by combining BF and OD data"""
            try:
                # Get BF data for this session
                bf_record = None
                if not bf_df.empty:
                    bf_mask = (bf_df['employee_id'] == employee_id) & (bf_df['report_date'] == report_date)
                    if component_type and component_type != "All":
                        bf_mask = bf_mask & (bf_df['component_type'] == component_type)
                    bf_matches = bf_df[bf_mask]
                    if not bf_matches.empty:
                        bf_record = bf_matches.iloc[0].to_dict()
                
                # Get OD data for this session
                od_record = None
                if not od_df.empty:
                    od_mask = (od_df['employee_id'] == employee_id) & (od_df['report_date'] == report_date)
                    if component_type and component_type != "All":
                        od_mask = od_mask & (od_df['component_type'] == component_type)
                    od_matches = od_df[od_mask]
                    if not od_matches.empty:
                        od_record = od_matches.iloc[0].to_dict()
                
                # Skip if no data for this session
                if not bf_record and not od_record:
                    return None
                
                # Create combined overall record
                overall_record = {
                    'component_type': component_type if component_type and component_type != "All" else (
                        bf_record.get('component_type', '') if bf_record else 
                        od_record.get('component_type', '') if od_record else 'Unknown'
                    ),
                    'employee_id': employee_id,
                    'report_date': report_date,
                    'start_time': (bf_record.get('start_time', '') if bf_record else 
                                 od_record.get('start_time', '') if od_record else ''),
                    'end_time': (bf_record.get('end_time', '') if bf_record else 
                               od_record.get('end_time', '') if od_record else ''),
                }
                
                # Calculate overall statistics
                bf_inspected = bf_record.get('bf_inspected', 0) if bf_record else 0
                bf_accepted = bf_record.get('bf_accepted', 0) if bf_record else 0
                bf_rejected = bf_record.get('bf_rejected', 0) if bf_record else 0
                
                od_inspected = od_record.get('od_inspected', 0) if od_record else 0
                od_accepted = od_record.get('od_accepted', 0) if od_record else 0
                od_rejected = od_record.get('od_rejected', 0) if od_record else 0
                
                # Overall calculations
                overall_inspected = max(bf_inspected, od_inspected)  # Use max as overall represents complete process
                overall_accepted = od_accepted  # Final acceptance comes from OD stage
                overall_rejected = bf_rejected + od_rejected  # Total rejections from both stages
                
                # Calculate acceptance rate
                acceptance_rate = 0
                if overall_inspected > 0:
                    acceptance_rate = (overall_accepted / overall_inspected) * 100
                
                # Add calculated fields
                overall_record.update({
                    'overall_inspected': overall_inspected,
                    'overall_accepted': overall_accepted,
                    'overall_rejected': overall_rejected,
                    'acceptance_rate': round(acceptance_rate, 1),
                    'bf_inspected': bf_inspected,
                    'bf_accepted': bf_accepted,
                    'bf_rejected': bf_rejected,
                    'od_inspected': od_inspected,
                    'od_accepted': od_accepted,
                    'od_rejected': od_rejected
                })
                
                return overall_record
                
            except Exception as e:
                print(f"❌ Error creating overall record: {e}")
                return None
        
        def validate_date_range(self, from_date, to_date):
            """Validate the date range is reasonable"""
            try:
                from_dt = datetime.strptime(from_date, "%Y-%m-%d")
                to_dt = datetime.strptime(to_date, "%Y-%m-%d")
                
                if from_dt > to_dt:
                    messagebox.showerror("Invalid Date Range",
                        "From date cannot be after To date.\n\n"
                        "Please adjust your date selection.")
                    return False
                
                # Check if date range is too large (more than 1 year)
                if (to_dt - from_dt).days > 365:
                    result = messagebox.askyesno("Large Date Range",
                        "The selected date range is more than 1 year.\n"
                        "This may take a long time to process.\n\n"
                        "Do you want to continue?")
                    return result
                
                return True
                
            except ValueError as e:
                messagebox.showerror("Invalid Date Format",
                    f"Invalid date format: {e}\n\n"
                    "Please use YYYY-MM-DD format.")
                return False
        
        # Replace methods in diagnosis tab
        self.diagnosis_tab.enhanced_generate_report = enhanced_generate_report.__get__(self.diagnosis_tab)
        self.diagnosis_tab.enhanced_get_overall_report_data = enhanced_get_overall_report_data.__get__(self.diagnosis_tab)
        self.diagnosis_tab.create_overall_record = create_overall_record.__get__(self.diagnosis_tab)
        self.diagnosis_tab.validate_date_range = validate_date_range.__get__(self.diagnosis_tab)
        
        print("✅ Overall report generation fix applied")
    
    def fix_chart_updates(self):
        """Fix chart update issues in diagnosis page"""
        print("🔧 Fixing chart update issues...")
        
        def enhanced_update_charts(self):
            """Enhanced chart updates with better error handling"""
            try:
                print("🔄 Enhanced chart update started")
                
                # Get current filter values
                report_type = self.report_type_var.get()
                component_type = self.component_type_var.get()
                from_date = self.from_date_var.get()
                to_date = self.to_date_var.get()
                
                # Update Status Chart with error handling
                try:
                    self.enhanced_update_status_chart(report_type, from_date, to_date, component_type)
                    print("✅ Status chart updated")
                except Exception as status_error:
                    print(f"⚠️ Status chart update error: {status_error}")
                
                # Update Defectwise Chart with error handling
                try:
                    self.enhanced_update_defectwise_chart(report_type, from_date, to_date, component_type)
                    print("✅ Defectwise chart updated")
                except Exception as defect_error:
                    print(f"⚠️ Defectwise chart update error: {defect_error}")
                
                print("✅ Enhanced chart updates completed")
                
            except Exception as e:
                print(f"❌ Error in enhanced chart updates: {e}")
        
        def enhanced_update_status_chart(self, report_type, from_date, to_date, component_type):
            """Enhanced status chart with better data handling"""
            try:
                # Clear previous chart
                if hasattr(self, 'status_figure'):
                    self.status_figure.clear()
                
                # Get status data with error handling
                try:
                    status_data = db_manager.get_status_chart_data(
                        report_type=report_type,
                        from_date=from_date,
                        to_date=to_date,
                        component_type=component_type if component_type != "All" else None
                    )
                except Exception as data_error:
                    print(f"⚠️ Error getting status chart data: {data_error}")
                    status_data = None
                
                if not status_data:
                    # Show empty chart message
                    if hasattr(self, 'status_figure'):
                        ax = self.status_figure.add_subplot(111)
                        ax.text(0.5, 0.5, 'No status data available\nfor the selected criteria', 
                               ha='center', va='center', transform=ax.transAxes, fontsize=12)
                        ax.set_title(f'{report_type} Status Chart - No Data')
                        if hasattr(self, 'status_canvas'):
                            self.status_canvas.draw()
                    return
                
                # Create enhanced status chart
                if hasattr(self, 'status_figure'):
                    ax = self.status_figure.add_subplot(111)
                    
                    # Prepare data for plotting
                    categories = list(status_data.keys())
                    values = list(status_data.values())
                    
                    # Create bar chart with enhanced styling
                    colors = ['#28a745', '#dc3545', '#ffc107'][:len(categories)]
                    bars = ax.bar(categories, values, color=colors)
                    
                    # Add value labels on bars
                    for bar in bars:
                        height = bar.get_height()
                        ax.text(bar.get_x() + bar.get_width()/2., height,
                               f'{int(height)}', ha='center', va='bottom')
                    
                    ax.set_title(f'{report_type} Status Chart')
                    ax.set_ylabel('Count')
                    
                    # Rotate labels if needed
                    if len(max(categories, key=len)) > 8:
                        ax.tick_params(axis='x', rotation=45)
                    
                    self.status_figure.tight_layout()
                    if hasattr(self, 'status_canvas'):
                        self.status_canvas.draw()
                
            except Exception as e:
                print(f"❌ Error in enhanced status chart update: {e}")
        
        def enhanced_update_defectwise_chart(self, report_type, from_date, to_date, component_type):
            """Enhanced defectwise chart with better data handling"""
            try:
                # Clear previous chart
                if hasattr(self, 'defectwise_figure'):
                    self.defectwise_figure.clear()
                
                # Get defectwise data with error handling
                try:
                    defect_data = db_manager.get_defectwise_chart_data(
                        report_type=report_type,
                        from_date=from_date,
                        to_date=to_date,
                        component_type=component_type if component_type != "All" else None
                    )
                except Exception as data_error:
                    print(f"⚠️ Error getting defectwise chart data: {data_error}")
                    defect_data = None
                
                if not defect_data:
                    # Show empty chart message
                    if hasattr(self, 'defectwise_figure'):
                        ax = self.defectwise_figure.add_subplot(111)
                        ax.text(0.5, 0.5, 'No defect data available\nfor the selected criteria',
                               ha='center', va='center', transform=ax.transAxes, fontsize=12)
                        ax.set_title(f'{report_type} Defectwise Chart - No Data')
                        if hasattr(self, 'defectwise_canvas'):
                            self.defectwise_canvas.draw()
                    return
                
                # Create enhanced defectwise chart
                if hasattr(self, 'defectwise_figure'):
                    ax = self.defectwise_figure.add_subplot(111)
                    
                    # Prepare data for plotting
                    defect_types = list(defect_data.keys())
                    counts = list(defect_data.values())
                    
                    # Filter out zero values
                    non_zero_data = [(defect, count) for defect, count in zip(defect_types, counts) if count > 0]
                    
                    if non_zero_data:
                        defect_types, counts = zip(*non_zero_data)
                        
                        # Create bar chart with enhanced styling
                        colors = plt.cm.Set3(range(len(defect_types)))
                        bars = ax.bar(defect_types, counts, color=colors)
                        
                        # Add value labels on bars
                        for bar in bars:
                            height = bar.get_height()
                            ax.text(bar.get_x() + bar.get_width()/2., height,
                                   f'{int(height)}', ha='center', va='bottom')
                        
                        ax.set_title(f'{report_type} Defectwise Chart')
                        ax.set_ylabel('Count')
                        
                        # Rotate labels if needed
                        if len(max(defect_types, key=len)) > 8:
                            ax.tick_params(axis='x', rotation=45)
                    else:
                        ax.text(0.5, 0.5, 'No defects found\nfor the selected criteria',
                               ha='center', va='center', transform=ax.transAxes, fontsize=12)
                        ax.set_title(f'{report_type} Defectwise Chart - No Defects')
                    
                    self.defectwise_figure.tight_layout()
                    if hasattr(self, 'defectwise_canvas'):
                        self.defectwise_canvas.draw()
                
            except Exception as e:
                print(f"❌ Error in enhanced defectwise chart update: {e}")
        
        # Replace methods in diagnosis tab
        self.diagnosis_tab.enhanced_update_charts = enhanced_update_charts.__get__(self.diagnosis_tab)
        self.diagnosis_tab.enhanced_update_status_chart = enhanced_update_status_chart.__get__(self.diagnosis_tab)
        self.diagnosis_tab.enhanced_update_defectwise_chart = enhanced_update_defectwise_chart.__get__(self.diagnosis_tab)
        
        print("✅ Chart update fix applied")
    
    def fix_table_population(self):
        """Fix table population issues in diagnosis page"""
        print("🔧 Fixing table population issues...")
        
        def enhanced_populate_table(self):
            """Enhanced table population with better data handling and validation"""
            try:
                print("🔄 Enhanced table population started")
                
                if not self.current_report_data:
                    print("ℹ️ No data to display in table")
                    return
                
                # Get column configuration for current report type
                report_type = self.report_type_var.get()
                columns_config = self.report_columns.get(report_type, self.report_columns.get("Overall", []))
                
                if not columns_config:
                    print(f"❌ No column configuration found for report type: {report_type}")
                    return
                
                column_keys = [col[1] for col in columns_config]
                
                print(f"📊 Populating table with {len(self.current_report_data)} records")
                print(f"📋 Using columns: {[col[0] for col in columns_config]}")
                
                # Clear existing items
                if hasattr(self, 'report_tree'):
                    for item in self.report_tree.get_children():
                        self.report_tree.delete(item)
                
                # Insert data into table with enhanced formatting
                success_count = 0
                error_count = 0
                
                for record_idx, record in enumerate(self.current_report_data):
                    try:
                        # Format values for display
                        values = []
                        for col_key in column_keys:
                            value = record.get(col_key, '')
                            formatted_value = self.format_table_value(col_key, value)
                            values.append(formatted_value)
                        
                        # Insert row into table
                        if hasattr(self, 'report_tree'):
                            self.report_tree.insert('', 'end', values=values)
                        success_count += 1
                        
                    except Exception as row_error:
                        print(f"⚠️ Error formatting row {record_idx}: {row_error}")
                        error_count += 1
                        continue
                
                print(f"✅ Table populated: {success_count} successful, {error_count} errors")
                
                # Update scroll regions if needed
                if hasattr(self, 'update_chart_scroll_regions'):
                    try:
                        self.update_chart_scroll_regions()
                    except:
                        pass
                
            except Exception as e:
                print(f"❌ Error in enhanced table population: {e}")
        
        def format_table_value(self, column_key, value):
            """Format individual table values based on column type"""
            try:
                if value is None or value == '':
                    return '0' if column_key in ['acceptance_rate'] else ''
                
                # Format specific field types
                if column_key == 'acceptance_rate' and value:
                    try:
                        rate = float(value)
                        return f"{rate:.1f}%"
                    except (ValueError, TypeError):
                        return "0.0%"
                
                elif column_key in ['report_date'] and value:
                    if hasattr(value, 'strftime'):
                        return value.strftime('%Y-%m-%d')
                    else:
                        return str(value)
                
                elif column_key in ['start_time', 'end_time'] and value:
                    if hasattr(value, 'strftime'):
                        return value.strftime('%H:%M:%S')
                    else:
                        return str(value)
                
                else:
                    # Default formatting
                    return str(value) if value is not None else '0'
                    
            except Exception as e:
                print(f"⚠️ Error formatting value for {column_key}: {e}")
                return str(value) if value is not None else ''
        
        # Replace methods in diagnosis tab
        self.diagnosis_tab.enhanced_populate_table = enhanced_populate_table.__get__(self.diagnosis_tab)
        self.diagnosis_tab.format_table_value = format_table_value.__get__(self.diagnosis_tab)
        
        print("✅ Table population fix applied")
    
    def apply_all_diagnosis_fixes(self):
        """Apply all fixes to the diagnosis page"""
        print("🔧 Applying all diagnosis page fixes...")
        
        try:
            # Fix 1: Overall report generation
            self.fix_overall_report_generation()
            
            # Fix 2: Chart updates
            self.fix_chart_updates()
            
            # Fix 3: Table population
            self.fix_table_population()
            
            print("✅ All diagnosis page fixes applied successfully!")
            print("\n📋 SUMMARY OF DIAGNOSIS FIXES:")
            print("1. ✅ Enhanced overall report generation with better BF+OD matching")
            print("2. ✅ Improved chart updates with error handling")
            print("3. ✅ Fixed table population with better data formatting")
            print("\n🎯 Diagnosis page overall report should now work properly!")
            
            return True
            
        except Exception as e:
            print(f"❌ Error applying diagnosis fixes: {e}")
            return False

# Helper function to apply fixes to existing diagnosis tab
def apply_diagnosis_fixes(diagnosis_tab):
    """Apply all fixes to an existing diagnosis tab instance"""
    try:
        fix_manager = DiagnosisReportFix(diagnosis_tab)
        return fix_manager.apply_all_diagnosis_fixes()
    except Exception as e:
        print(f"❌ Error applying diagnosis fixes: {e}")
        return False

if __name__ == "__main__":
    print("Diagnosis Page Fix Module Loaded")
    print("Use apply_diagnosis_fixes(diagnosis_tab) to apply fixes")
