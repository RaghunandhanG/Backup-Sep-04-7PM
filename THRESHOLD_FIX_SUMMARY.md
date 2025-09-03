# Model-Specific Threshold Loading Fix

## Problem Identified

The system was loading **default thresholds** instead of **model-specific thresholds** due to the following issues:

### Root Cause Analysis

1. **Hardcoded Model Paths**: `main.py` was using hardcoded paths from `config.py`:
   ```python
   self.model_bigface_path = MODEL_PATHS["BIGFACE"]  # "models/BF_br.pt"
   self.model_od_path = MODEL_PATHS["OD"]            # "models/BF_sr.pt"
   ```

2. **Model Name Mismatch**: The threshold system extracted model names from file paths, but these didn't match the database entries:
   - **Extracted from path**: `BF_BIG_ROLLER_BF_br` (from filename)
   - **Database model name**: `BF_BIG_ROLLER` (stored in `bigface_models` table)
   - **Threshold history**: Contains entries for `BF_BIG_ROLLER`

3. **Lookup Failure**: When searching for thresholds with the wrong model name, the system fell back to generic defaults.

## Solution Implemented

### Fix 1: Dynamic Model Path Loading in main.py

**Before**:
```python
self.model_bigface_path = MODEL_PATHS["BIGFACE"]
self.model_od_path = MODEL_PATHS["OD"]
```

**After**:
```python
# Get active BigFace model from database
active_bf_model = db_manager.get_active_bigface_model()
if active_bf_model and active_bf_model['model_path']:
    self.model_bigface_path = active_bf_model['model_path']
else:
    self.model_bigface_path = MODEL_PATHS["BIGFACE"]  # Fallback

# Get active OD model from database  
active_od_model = db_manager.get_active_od_model()
if active_od_model and active_od_model['model_path']:
    self.model_od_path = active_od_model['model_path']
else:
    self.model_od_path = MODEL_PATHS["OD"]  # Fallback
```

### Fix 2: Database Model Name Lookup in get_thresholds_for_model()

**Before**:
```python
# Extract model name from file path
model_filename = os.path.basename(model_path)
model_name = os.path.splitext(model_filename)[0]  # Wrong name
```

**After**:
```python
# Look up model name in database using model path
if model_type == "BIGFACE":
    cursor.execute("SELECT model_name FROM bigface_models WHERE model_path = %s", (model_path,))
else:  # OD
    cursor.execute("SELECT model_name FROM od_models WHERE model_path = %s", (model_path,))

result = cursor.fetchone()
if result:
    model_name = result['model_name']  # Correct database name
```

## Verification

### Current Active Models:
- **BigFace**: `BF_BIG_ROLLER` (Path: `C:\Users\NBC\Desktop\models\bigface\BF_BIG_ROLLER_BF_br.pt`)
- **OD**: `OD_BIG_ROLLER` (Path: `C:\Users\NBC\Desktop\models\od\OD_BIG_ROLLER_April 11 OD Model...pt`)

### Model-Specific Thresholds Found:
- **BF_BIG_ROLLER**: `Damage:0% Dent:0% Roller:0% Rust:0%`, confidence: `1.0000`
- **OD_BIG_ROLLER**: `Damage:0% Damage On End:0% Dent:0% Flat Line:0% Roller:0% Rust:0% Spherical Mark:0%`, confidence: `0.0100`

## Result

✅ **Model-specific thresholds are now loaded correctly instead of falling back to defaults!**

### Flow Comparison:

**Before (Broken)**:
```
Hardcoded Path → Wrong Model Name → No Match → Default Thresholds (all 50%)
```

**After (Fixed)**:
```
Database Path → Database Model Name → Exact Match → Model-Specific Thresholds (0% values)
```
