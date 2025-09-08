#!/usr/bin/env python3
"""
Script to export purchase events from Amplitude and automatically format to Excel.
This combines the export and Excel formatting in one convenient script.
"""

import os
import sys
from purchase_events_export import export_purchase_events
from excel_formatter import format_purchase_events_to_excel, create_summary_sheet

def main():
    """Main function to run export and Excel formatting"""
    
    # Configuration - modify these dates as needed
    start_date = "20250801"
    end_date = "20250805"
    
    print("=" * 60)
    print("AMPLITUDE PURCHASE EVENTS EXPORT & EXCEL FORMATTING")
    print("=" * 60)
    
    try:
        # Step 1: Export purchase events
        print(f"\nStep 1: Exporting purchase events from {start_date} to {end_date}")
        print("-" * 50)
        
        purchase_events = export_purchase_events(start_date, end_date)
        
        if not purchase_events:
            print("No purchase events found or export failed. Exiting.")
            return
        
        print(f"✓ Successfully exported {len(purchase_events)} purchase events")
        
        # Step 2: Convert to formatted Excel
        print(f"\nStep 2: Converting to formatted Excel spreadsheet")
        print("-" * 50)
        
        # Find the CSV file that was created
        csv_filename = f"purchase_events_{start_date}_to_{end_date}.csv"
        
        if not os.path.exists(csv_filename):
            print(f"Error: Expected CSV file not found: {csv_filename}")
            return
        
        # Convert to Excel
        excel_file = format_purchase_events_to_excel(csv_filename)
        
        if excel_file:
            # Add summary sheet
            create_summary_sheet(excel_file)
            
            print(f"\n✓ Excel file created: {excel_file}")
            print(f"✓ Summary sheet added with key metrics")
            
            # Print file sizes for reference
            csv_size = os.path.getsize(csv_filename) / 1024  # KB
            excel_size = os.path.getsize(excel_file) / 1024  # KB
            
            print(f"\nFile Information:")
            print(f"  CSV file: {csv_filename} ({csv_size:.1f} KB)")
            print(f"  Excel file: {excel_file} ({excel_size:.1f} KB)")
            
        else:
            print("Error: Failed to create Excel file")
            
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)
    
    print("\n" + "=" * 60)
    print("PROCESS COMPLETED SUCCESSFULLY!")
    print("=" * 60)
    print(f"\nYou can now open the Excel file to view your purchase events data.")
    print(f"The Excel file contains:")
    print(f"  - Formatted data with split columns")
    print(f"  - Summary sheet with key metrics")
    print(f"  - Auto-adjusted column widths")
    print(f"  - Professional formatting")

if __name__ == "__main__":
    main() 