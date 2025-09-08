import pandas as pd
import json
import os
import argparse
from datetime import datetime

def format_purchase_events_to_excel(csv_file_path, output_excel_path=None):
    """
    Convert purchase events CSV to a formatted Excel spreadsheet with split columns.
    
    Args:
        csv_file_path (str): Path to the CSV file
        output_excel_path (str): Path for the Excel output file (optional)
    """
    
    if not os.path.exists(csv_file_path):
        print(f"Error: CSV file not found: {csv_file_path}")
        return None
    
    # Read the CSV file
    print(f"Reading CSV file: {csv_file_path}")
    df = pd.read_csv(csv_file_path)
    
    # Create a new DataFrame for formatted data
    formatted_data = []
    
    for index, row in df.iterrows():
        try:
            # Parse JSON strings back to dictionaries
            event_properties = json.loads(row['event_properties']) if pd.notna(row['event_properties']) else {}
            user_properties = json.loads(row['user_properties']) if pd.notna(row['user_properties']) else {}
            
            # Create a new row with expanded data
            new_row = {
                'user_id': row['user_id'],
                'event_time': row['event_time'],
                'platform': row['platform'],
                'device_id': row['device_id'],
                'amplitude_id': row['amplitude_id'],
                
                # Event properties (common purchase fields)
                'amount': event_properties.get('amount', ''),
                'currency': event_properties.get('currency', ''),
                'product_id': event_properties.get('product_id', ''),
                'product_name': event_properties.get('product_name', ''),
                'quantity': event_properties.get('quantity', ''),
                'revenue': event_properties.get('revenue', ''),
                'price': event_properties.get('price', ''),
                'category': event_properties.get('category', ''),
                'subcategory': event_properties.get('subcategory', ''),
                'payment_method': event_properties.get('payment_method', ''),
                'transaction_id': event_properties.get('transaction_id', ''),
                
                # User properties (common user fields)
                'user_type': user_properties.get('user_type', ''),
                'cohort': user_properties.get('cohort', ''),
                'country': user_properties.get('country', ''),
                'city': user_properties.get('city', ''),
                'region': user_properties.get('region', ''),
                'language': user_properties.get('language', ''),
                'subscription_status': user_properties.get('subscription_status', ''),
                'user_segment': user_properties.get('user_segment', ''),
                
                # Additional event properties (as JSON for flexibility)
                'other_event_properties': json.dumps({k: v for k, v in event_properties.items() 
                                                    if k not in ['amount', 'currency', 'product_id', 'product_name', 
                                                                'quantity', 'revenue', 'price', 'category', 'subcategory', 
                                                                'payment_method', 'transaction_id']}, indent=2),
                'other_user_properties': json.dumps({k: v for k, v in user_properties.items() 
                                                   if k not in ['user_type', 'cohort', 'country', 'city', 'region', 
                                                               'language', 'subscription_status', 'user_segment']}, indent=2)
            }
            
            formatted_data.append(new_row)
            
        except json.JSONDecodeError as e:
            print(f"Warning: Could not parse JSON for row {index}: {e}")
            continue
        except Exception as e:
            print(f"Warning: Error processing row {index}: {e}")
            continue
    
    # Create DataFrame from formatted data
    formatted_df = pd.DataFrame(formatted_data)
    
    # Generate output filename if not provided
    if output_excel_path is None:
        base_name = os.path.splitext(csv_file_path)[0]
        output_excel_path = f"{base_name}_formatted.xlsx"
    
    # Create Excel writer with formatting
    with pd.ExcelWriter(output_excel_path, engine='openpyxl') as writer:
        # Write the main data
        formatted_df.to_excel(writer, sheet_name='Purchase Events', index=False)
        
        # Get the workbook and worksheet
        workbook = writer.book
        worksheet = writer.sheets['Purchase Events']
        
        # Auto-adjust column widths
        for column in worksheet.columns:
            max_length = 0
            column_letter = column[0].column_letter
            
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            
            # Set column width (with some padding)
            adjusted_width = min(max_length + 2, 50)  # Cap at 50 characters
            worksheet.column_dimensions[column_letter].width = adjusted_width
        
        # Format headers
        from openpyxl.styles import Font, PatternFill, Alignment
        
        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
        
        for cell in worksheet[1]:
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal="center", vertical="center")
        
        # Add some basic formatting to data cells
        for row in worksheet.iter_rows(min_row=2):
            for cell in row:
                cell.alignment = Alignment(vertical="top", wrap_text=True)
    
    print(f"Formatted Excel file saved to: {output_excel_path}")
    print(f"Total rows processed: {len(formatted_data)}")
    
    return output_excel_path

def create_summary_sheet(excel_file_path):
    """
    Add a summary sheet to the Excel file with key metrics.
    """
    try:
        from openpyxl import load_workbook
        from openpyxl.styles import Font, PatternFill, Alignment
        from openpyxl.chart import BarChart, Reference
        
        # Load the workbook
        wb = load_workbook(excel_file_path)
        
        # Read the data sheet
        df = pd.read_excel(excel_file_path, sheet_name='Purchase Events')
        
        # Create summary sheet
        if 'Summary' in wb.sheetnames:
            wb.remove(wb['Summary'])
        
        ws_summary = wb.create_sheet('Summary', 0)
        
        # Add summary statistics
        summary_data = [
            ['Metric', 'Value'],
            ['Total Purchase Events', len(df)],
            ['Unique Users', df['user_id'].nunique()],
            ['Date Range', f"{df['event_time'].min()} to {df['event_time'].max()}"],
            ['Platforms', ', '.join(df['platform'].unique())],
            ['', ''],
            ['Revenue by Currency', ''],
        ]
        
        # Add revenue summary if amount column exists
        if 'amount' in df.columns and 'currency' in df.columns:
            revenue_summary = df.groupby('currency')['amount'].agg(['sum', 'count']).reset_index()
            for _, row in revenue_summary.iterrows():
                summary_data.append([f"{row['currency']} Revenue", f"{row['sum']:.2f} ({row['count']} transactions)"])
        
        # Write summary data
        for row_idx, row_data in enumerate(summary_data, 1):
            for col_idx, value in enumerate(row_data, 1):
                cell = ws_summary.cell(row=row_idx, column=col_idx, value=value)
                if row_idx == 1:  # Header row
                    cell.font = Font(bold=True)
                    cell.fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
                    cell.font = Font(bold=True, color="FFFFFF")
        
        # Auto-adjust column widths
        for column in ws_summary.columns:
            max_length = 0
            column_letter = column[0].column_letter
            
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            
            adjusted_width = min(max_length + 2, 50)
            ws_summary.column_dimensions[column_letter].width = adjusted_width
        
        # Save the workbook
        wb.save(excel_file_path)
        print(f"Summary sheet added to: {excel_file_path}")
        
    except Exception as e:
        print(f"Warning: Could not create summary sheet: {e}")

def main():
    """Main function with command line argument parsing"""
    parser = argparse.ArgumentParser(description='Convert purchase events CSV to formatted Excel')
    parser.add_argument('csv_file', help='Path to the CSV file to convert')
    parser.add_argument('--output', '-o', help='Output Excel file path (optional)')
    parser.add_argument('--no-summary', action='store_true', help='Skip creating summary sheet')
    
    args = parser.parse_args()
    
    try:
        # Convert CSV to formatted Excel
        excel_file = format_purchase_events_to_excel(args.csv_file, args.output)
        
        if excel_file and not args.no_summary:
            # Add summary sheet
            create_summary_sheet(excel_file)
        
        print(f"\nConversion completed successfully!")
        
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main() 