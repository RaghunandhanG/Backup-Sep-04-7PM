#!/usr/bin/env python3
"""
🔧 Threshold Name Mapping Utilities - Slug Method Implementation

This module provides standardized utilities for converting between 
GUI display names and database slug formats for threshold names.

Key Features:
- Consistent bidirectional mapping (GUI ↔ Database)
- Case-insensitive matching
- Support for space-included defect names
- Automatic slug generation for new defects
- Fallback mechanisms for edge cases
"""

import re
from typing import Dict, Optional, Set


class ThresholdNameMapper:
    """
    Utility class for handling threshold name mapping between GUI and Database.
    Uses slug method for consistent, case-insensitive threshold name handling.
    """
    
    # Known mappings for existing defect types
    KNOWN_MAPPINGS = {
        # OD Defects
        'Rust': 'rust',
        'Dent': 'dent', 
        'Damage': 'damage',
        'Spherical Mark': 'spherical_mark',
        'Flat Line': 'flat_line',
        'Damage On End': 'damage_on_end',
        'Damage on End': 'damage_on_end',  # Handle lowercase "on"
        'Roller': 'roller',
        
        # BF Defects
        'Black Head': 'black_head',
        
        # Special fields
        'Model Confidence': 'model_confidence',
        'model_confidence': 'model_confidence'
    }
    
    # Reverse mapping for quick lookup
    REVERSE_MAPPINGS = {v: k for k, v in KNOWN_MAPPINGS.items()}
    
    @classmethod
    def to_slug(cls, display_name: str) -> str:
        """
        Convert GUI display name to database slug format.
        
        Args:
            display_name: User-friendly display name (e.g., "Damage On End")
            
        Returns:
            Database slug format (e.g., "damage_on_end")
            
        Examples:
            >>> to_slug("Damage On End")
            "damage_on_end"
            >>> to_slug("Black Head")
            "black_head"
            >>> to_slug("New Defect Type")
            "new_defect_type"
        """
        if not display_name:
            return ""
            
        # Check known mappings first
        if display_name in cls.KNOWN_MAPPINGS:
            return cls.KNOWN_MAPPINGS[display_name]
        
        # Generate slug automatically for unknown defects
        slug = (display_name.lower()
                .replace(' ', '_')
                .replace('-', '_')
                .replace('(', '')
                .replace(')', '')
                .strip('_'))
        
        # Clean up multiple underscores
        slug = re.sub(r'_+', '_', slug)
        
        return slug
    
    @classmethod
    def from_slug(cls, slug: str) -> str:
        """
        Convert database slug to GUI display format.
        
        Args:
            slug: Database slug format (e.g., "damage_on_end")
            
        Returns:
            User-friendly display name (e.g., "Damage On End")
            
        Examples:
            >>> from_slug("damage_on_end")
            "Damage On End"
            >>> from_slug("black_head")
            "Black Head"
            >>> from_slug("new_defect_type")
            "New Defect Type"
        """
        if not slug:
            return ""
            
        # Check reverse mappings first
        if slug in cls.REVERSE_MAPPINGS:
            return cls.REVERSE_MAPPINGS[slug]
        
        # Generate display name automatically for unknown slugs
        display_name = (slug.replace('_', ' ')
                       .title()
                       .strip())
        
        return display_name
    
    @classmethod
    def normalize_name(cls, name: str) -> str:
        """
        Normalize any threshold name to consistent slug format.
        This is the primary method for ensuring consistency.
        
        Args:
            name: Any threshold name format
            
        Returns:
            Normalized slug format
        """
        return cls.to_slug(name)
    
    @classmethod
    def find_matching_threshold(cls, target_name: str, threshold_dict: Dict[str, float]) -> Optional[tuple]:
        """
        Find matching threshold using case-insensitive slug-based matching.
        Implements the matching logic to resolve the exact issues seen in backend.
        
        Args:
            target_name: The name to find (from model detection)
            threshold_dict: Dictionary of threshold_name -> threshold_value
            
        Returns:
            Tuple of (matched_key, threshold_value) or None if not found
            
        Examples:
            >>> thresholds = {"Damage On End": 75, "Flat Line": 50}
            >>> find_matching_threshold("damage_on_end", thresholds)
            ("Damage On End", 75)
            >>> find_matching_threshold("FLAT_LINE", thresholds)
            ("Flat Line", 50)
        """
        if not target_name or not threshold_dict:
            return None
        
        # Normalize target name to slug
        target_slug = cls.to_slug(target_name)
        
        # Try exact slug matches first
        for key, value in threshold_dict.items():
            key_slug = cls.to_slug(key)
            if key_slug == target_slug:
                return (key, value)
        
        # Try case-insensitive matches
        for key, value in threshold_dict.items():
            if key.lower() == target_name.lower():
                return (key, value)
        
        # Try underscore/space variations
        target_variations = [
            target_name,
            target_name.replace('_', ' '),
            target_name.replace(' ', '_'),
            target_name.title(),
            target_name.lower(),
            target_name.upper()
        ]
        
        for variation in target_variations:
            for key, value in threshold_dict.items():
                if key.lower() == variation.lower():
                    return (key, value)
        
        return None
    
    @classmethod
    def convert_gui_to_db_format(cls, gui_thresholds: Dict[str, float]) -> Dict[str, float]:
        """
        Convert GUI threshold dictionary to database format.
        
        Args:
            gui_thresholds: GUI format {"Damage On End": 75, "Black Head": 50}
            
        Returns:
            Database format {"damage_on_end": 75, "black_head": 50}
        """
        db_format = {}
        
        for display_name, value in gui_thresholds.items():
            slug = cls.to_slug(display_name)
            db_format[slug] = value
        
        return db_format
    
    @classmethod
    def convert_db_to_gui_format(cls, db_thresholds: Dict[str, float]) -> Dict[str, float]:
        """
        Convert database threshold dictionary to GUI format.
        
        Args:
            db_thresholds: Database format {"damage_on_end": 75, "black_head": 50}
            
        Returns:
            GUI format {"Damage On End": 75, "Black Head": 50}
        """
        gui_format = {}
        
        for slug, value in db_thresholds.items():
            display_name = cls.from_slug(slug)
            gui_format[display_name] = value
        
        return gui_format
    
    @classmethod
    def get_all_known_display_names(cls) -> Set[str]:
        """Get all known display names for validation."""
        return set(cls.KNOWN_MAPPINGS.keys())
    
    @classmethod
    def get_all_known_slugs(cls) -> Set[str]:
        """Get all known database slugs for validation."""
        return set(cls.KNOWN_MAPPINGS.values())
    
    @classmethod
    def is_known_defect(cls, name: str) -> bool:
        """Check if a defect name is in the known mappings."""
        return name in cls.KNOWN_MAPPINGS or name in cls.REVERSE_MAPPINGS
    
    @classmethod
    def add_dynamic_mapping(cls, display_name: str, slug: str = None):
        """
        Add a new dynamic mapping for unknown defects.
        
        Args:
            display_name: GUI display name
            slug: Optional database slug (auto-generated if not provided)
        """
        if slug is None:
            slug = cls.to_slug(display_name)
        
        cls.KNOWN_MAPPINGS[display_name] = slug
        cls.REVERSE_MAPPINGS[slug] = display_name
        
        print(f"🆕 Added dynamic threshold mapping: '{display_name}' ↔ '{slug}'")


# Convenience functions for easy usage
def to_slug(display_name: str) -> str:
    """Convert display name to database slug format."""
    return ThresholdNameMapper.to_slug(display_name)

def from_slug(slug: str) -> str:
    """Convert database slug to display format."""
    return ThresholdNameMapper.from_slug(slug)

def normalize_threshold_name(name: str) -> str:
    """Normalize threshold name to consistent format."""
    return ThresholdNameMapper.normalize_name(name)

def find_matching_threshold(target_name: str, threshold_dict: Dict[str, float]) -> Optional[tuple]:
    """Find matching threshold using case-insensitive slug-based matching."""
    return ThresholdNameMapper.find_matching_threshold(target_name, threshold_dict)

def convert_gui_to_db(gui_thresholds: Dict[str, float]) -> Dict[str, float]:
    """Convert GUI threshold dictionary to database format."""
    return ThresholdNameMapper.convert_gui_to_db_format(gui_thresholds)

def convert_db_to_gui(db_thresholds: Dict[str, float]) -> Dict[str, float]:
    """Convert database threshold dictionary to GUI format."""
    return ThresholdNameMapper.convert_db_to_gui_format(db_thresholds)


# Test functions
def test_threshold_mapping():
    """Test the threshold mapping utilities."""
    print("🧪 Testing Threshold Name Mapping Utilities")
    print("=" * 60)
    
    # Test cases that match the exact issues seen
    test_cases = [
        # Case from error logs
        ("roller", {"Roller": 0}),
        ("damage_on_end", {"Damage On End": 100}),
        ("Flat_line", {"Flat Line": 100}),
        ("Black Head", {"black_head": 50}),
        ("RUST", {"Rust": 75}),
        
        # Edge cases
        ("New Defect Type", {}),  # Should not find match
        ("spherical_mark", {"Spherical Mark": 25}),
    ]
    
    for target, thresholds in test_cases:
        print(f"\n🔍 Testing: '{target}' in {thresholds}")
        
        result = find_matching_threshold(target, thresholds)
        if result:
            matched_key, value = result
            print(f"   ✅ MATCH FOUND: '{target}' → '{matched_key}' = {value}%")
        else:
            print(f"   ❌ NO MATCH: '{target}' not found in thresholds")
        
        # Show slug conversion
        slug = to_slug(target)
        display = from_slug(slug)
        print(f"   🔄 Slug conversion: '{target}' → '{slug}' → '{display}'")
    
    print(f"\n✅ Threshold mapping test completed!")


if __name__ == "__main__":
    test_threshold_mapping()
