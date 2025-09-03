"""
Comprehensive Roller Classification Logic System
Integrates head classification with defect detection to make Accept/Reject decisions.

Decision Logic Table:
High/Down Head | Defect Detected | Outcome
Yes            | No              | Reject
Yes            | Yes             | Reject
No             | No              | Accept
No             | Yes             | Reject

This system provides real-time frame-by-frame classification for BigFace inspection.
"""

import json
import os
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime

@dataclass
class ClassificationResult:
    """Result of the roller classification process"""
    roller_id: int
    distance_pixels: float
    head_type: str  # "High Head", "Down Head", "Normal"
    defects_detected: List[str]
    has_defects: bool
    has_head_defect: bool  # True if High Head or Down Head
    final_decision: str  # "ACCEPT" or "REJECT"
    decision_reason: str  # Human-readable reason for the decision
    timestamp: datetime
    confidence_score: float
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for database storage"""
        return {
            'roller_id': self.roller_id,
            'distance_pixels': self.distance_pixels,
            'head_type': self.head_type,
            'defects_detected': self.defects_detected,
            'has_defects': self.has_defects,
            'has_head_defect': self.has_head_defect,
            'final_decision': self.final_decision,
            'decision_reason': self.decision_reason,
            'timestamp': self.timestamp.isoformat(),
            'confidence_score': self.confidence_score
        }

class RollerClassificationEngine:
    """
    Comprehensive roller classification engine that integrates:
    - Distance-based head classification
    - AI model defect detection
    - Decision logic table
    - Configurable parameters
    """
    
    def __init__(self, config_file: str = "roller_classification_config.json"):
        """
        Initialize the classification engine
        
        Args:
            config_file: Path to configuration file
        """
        self.config_file = config_file
        self.min_distance = 40.0  # mm - configurable
        self.max_distance = 50.0  # mm - configurable
        self.pixel_to_mm = 0.2645833333  # Conversion factor
        
        # Load configuration
        self.load_config()
        
        # Track classification history
        self.classification_history = []
        
    def load_config(self):
        """Load configuration from JSON file"""
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r') as f:
                    config = json.load(f)
                    self.min_distance = config.get('min_distance', 40.0)
                    self.max_distance = config.get('max_distance', 50.0)
                    self.pixel_to_mm = config.get('pixel_to_mm', 0.2645833333)
                    print(f"✅ Loaded classification config: min={self.min_distance}mm, max={self.max_distance}mm")
            else:
                self.create_default_config()
        except Exception as e:
            print(f"❌ Error loading classification config: {e}")
            self.create_default_config()
    
    def create_default_config(self):
        """Create default configuration file"""
        try:
            config = {
                'min_distance': self.min_distance,
                'max_distance': self.max_distance,
                'pixel_to_mm': self.pixel_to_mm,
                'created_at': datetime.now().isoformat(),
                'version': '1.0'
            }
            with open(self.config_file, 'w') as f:
                json.dump(config, f, indent=4)
            print(f"✅ Created default classification config: {self.config_file}")
        except Exception as e:
            print(f"❌ Error creating default config: {e}")
    
    def update_config(self, min_distance: float, max_distance: float):
        """Update configuration parameters"""
        self.min_distance = min_distance
        self.max_distance = max_distance
        
        try:
            config = {
                'min_distance': min_distance,
                'max_distance': max_distance,
                'pixel_to_mm': self.pixel_to_mm,
                'updated_at': datetime.now().isoformat(),
                'version': '1.0'
            }
            with open(self.config_file, 'w') as f:
                json.dump(config, f, indent=4)
            print(f"✅ Updated classification config: min={min_distance}mm, max={max_distance}mm")
        except Exception as e:
            print(f"❌ Error updating config: {e}")
    
    def classify_head_type(self, distance_pixels: float) -> str:
        """
        Classify head type based on distance
        
        Args:
            distance_pixels: Distance between circles in millimeters
            
        Returns:
            Head type: "High Head", "Down Head", or "Normal"
        """
        if distance_pixels < self.min_distance:
            return "High Head"
        elif distance_pixels > self.max_distance:
            return "Down Head"
        else:
            return "Normal"
    
    def is_head_defective(self, head_type: str) -> bool:
        """Check if head type is defective"""
        return head_type in ["High Head", "Down Head"]
    
    def process_defect_detections(self, detections: List[Dict]) -> Tuple[List[str], bool]:
        """
        Process YOLO defect detections
        
        Args:
            detections: List of detection dictionaries with 'class_name' and 'confidence'
            
        Returns:
            Tuple of (defect_names, has_defects)
        """
        defect_names = []
        has_defects = False
        
        for detection in detections:
            class_name = detection.get('class_name', '').lower()
            confidence = detection.get('confidence', 0.0)
            
            # Filter out roller class and low confidence detections
            if class_name != 'roller' and confidence > 0.25:  # Configurable threshold
                defect_names.append(class_name)
                has_defects = True
        
        return defect_names, has_defects
    
    def make_classification_decision(self, roller_id: int, distance_pixels: float, 
                                  detections: List[Dict], confidence_score: float = 0.0) -> ClassificationResult:
        """
        Make comprehensive classification decision based on head type and defects
        
        Decision Logic Table:
        High/Down Head | Defect Detected | Outcome
        Yes            | No              | Reject
        Yes            | Yes             | Reject
        No             | No              | Accept
        No             | Yes             | Reject
        
        Args:
            roller_id: Unique identifier for the roller
            distance_pixels: Distance measurement for head classification
            detections: List of defect detections
            confidence_score: Overall confidence score
            
        Returns:
            ClassificationResult with complete decision information
        """
        # Step 1: Classify head type
        head_type = self.classify_head_type(distance_pixels)
        has_head_defect = self.is_head_defective(head_type)
        
        # Step 2: Process defect detections
        defect_names, has_defects = self.process_defect_detections(detections)
        
        # Step 3: Apply decision logic table
        if has_head_defect:
            # High Head or Down Head detected
            if has_defects:
                # Case: Head defect + Other defects = REJECT
                decision = "REJECT"
                reason = f"Head defect ({head_type}) AND other defects detected: {', '.join(defect_names)}"
            else:
                # Case: Head defect + No other defects = REJECT
                decision = "REJECT"
                reason = f"Head defect detected: {head_type} (distance: {distance_pixels:.2f}mm)"
        else:
            # Normal head
            if has_defects:
                # Case: Normal head + Other defects = REJECT
                decision = "REJECT"
                reason = f"Surface defects detected: {', '.join(defect_names)}"
            else:
                # Case: Normal head + No defects = ACCEPT
                decision = "ACCEPT"
                reason = f"No defects detected (distance: {distance_pixels:.2f}mm within range)"
        
        # Step 4: Create classification result
        result = ClassificationResult(
            roller_id=roller_id,
            distance_pixels=distance_pixels,
            head_type=head_type,
            defects_detected=defect_names,
            has_defects=has_defects,
            has_head_defect=has_head_defect,
            final_decision=decision,
            decision_reason=reason,
            timestamp=datetime.now(),
            confidence_score=confidence_score
        )
        
        # Store in history
        self.classification_history.append(result)
        
        # Log the decision
        print(f"🎯 CLASSIFICATION DECISION - Roller {roller_id}:")
        print(f"   Distance: {distance_pixels:.2f}mm → {head_type}")
        print(f"   Defects: {defect_names if defect_names else 'None'}")
        print(f"   Decision: {decision}")
        print(f"   Reason: {reason}")
        
        return result
    
    def get_classification_statistics(self) -> Dict:
        """Get statistics about classification decisions"""
        if not self.classification_history:
            return {
                'total_classified': 0,
                'total_accepted': 0,
                'total_rejected': 0,
                'acceptance_rate': 0.0,
                'rejection_reasons': {}
            }
        
        total = len(self.classification_history)
        accepted = sum(1 for r in self.classification_history if r.final_decision == "ACCEPT")
        rejected = total - accepted
        
        # Count rejection reasons
        rejection_reasons = {}
        for result in self.classification_history:
            if result.final_decision == "REJECT":
                if result.has_head_defect:
                    key = f"Head Defect ({result.head_type})"
                else:
                    key = "Surface Defects"
                rejection_reasons[key] = rejection_reasons.get(key, 0) + 1
        
        return {
            'total_classified': total,
            'total_accepted': accepted,
            'total_rejected': rejected,
            'acceptance_rate': (accepted / total) * 100 if total > 0 else 0.0,
            'rejection_reasons': rejection_reasons
        }
    
    def clear_history(self):
        """Clear classification history"""
        self.classification_history = []
        print("🔄 Classification history cleared")
    
    def get_recent_classifications(self, count: int = 10) -> List[ClassificationResult]:
        """Get recent classification results"""
        return self.classification_history[-count:] if self.classification_history else []

# Global classification engine instance
classification_engine = RollerClassificationEngine()

def classify_roller(roller_id: int, distance_pixels: float, detections: List[Dict], 
                   confidence_score: float = 0.0) -> ClassificationResult:
    """
    Convenience function for roller classification
    
    Args:
        roller_id: Unique identifier for the roller
        distance_pixels: Distance measurement for head classification
        detections: List of defect detections
        confidence_score: Overall confidence score
        
    Returns:
        ClassificationResult with complete decision information
    """
    return classification_engine.make_classification_decision(
        roller_id, distance_pixels, detections, confidence_score
    )

def update_distance_parameters(min_distance: float, max_distance: float):
    """
    Update distance parameters for classification
    
    Args:
        min_distance: Minimum distance threshold in mm
        max_distance: Maximum distance threshold in mm
    """
    classification_engine.update_config(min_distance, max_distance)

def get_current_parameters() -> Dict:
    """Get current classification parameters"""
    return {
        'min_distance': classification_engine.min_distance,
        'max_distance': classification_engine.max_distance,
        'pixel_to_mm': classification_engine.pixel_to_mm
    } 