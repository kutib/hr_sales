"""
Setup script to create the hierarchical directory structure for uploads.
Run this once to initialize all supplier/year directories.
"""

from pathlib import Path
import sys

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.utils.directory_utils import initialize_directory_structure

def main():
    base_dir = Path(__file__).parent.parent / "data" / "uploads"
    
    suppliers = [
        "DoorDash",
        "AppFront", 
        "Square",
        "Otter",
        "UberEats",
        "GrubHub",
        "EZCater",
        "Clover"
    ]
    
    years = [2024, 2025, 2026]
    
    print("Creating directory structure...")
    initialize_directory_structure(base_dir, suppliers, years)
    
    print("\n✓ Directory structure created successfully!")
    print(f"\nBase directory: {base_dir}")
    print(f"\nCreated directories for:")
    print(f"  - {len(suppliers)} suppliers")
    print(f"  - {len(years)} years")
    print(f"  - Total: {len(suppliers) * len(years)} directories")
    
    print("\n\nYou can now place your CSV files in the appropriate directories:")
    print("  Example: data/uploads/DoorDash/DoorDash 2024/DD_2024_01.csv")

if __name__ == "__main__":
    main()
