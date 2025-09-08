import os
import json
import requests
import zipfile
import io
import gzip
import argparse
from datetime import datetime, timedelta
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Amplitude API credentials
API_KEY = (os.getenv("AMPLITUDE_API_KEY") or "").strip()
SECRET_KEY = (os.getenv("AMPLITUDE_SECRET_KEY") or "").strip()
BASE_URL = os.getenv("AMPLITUDE_BASE", "https://amplitude.com")

def export_events(start_date, end_date=None, event_type=None, output_prefix="amplitude_events"):
    """
    Export events from Amplitude for a date range and optionally filter by event type.
    
    Args:
        start_date (str): Start date in YYYYMMDD format
        end_date (str): End date in YYYYMMDD format (defaults to start_date if None)
        event_type (str): Optional event type to filter for (e.g., 'purchase')
        output_prefix (str): Prefix for output files
    """
    
    if not API_KEY or not SECRET_KEY:
        raise ValueError("AMPLITUDE_API_KEY and AMPLITUDE_SECRET_KEY must be set in environment variables")
    
    # If end_date is not provided, use start_date (single day)
    if end_date is None:
        end_date = start_date
    
    # Format the date range (start at T00, end at T23)
    start_time = f"{start_date}T00"
    end_time = f"{end_date}T23"
    
    # Construct the export URL
    url = f"{BASE_URL}/api/2/export"
    params = {
        "start": start_time,
        "end": end_time
    }
    
    print(f"Exporting events from {start_date} to {end_date}")
    if event_type:
        print(f"Filtering for event type: {event_type}")
    print(f"Time range: {start_time} to {end_time}")
    print(f"URL: {url}")
    
    # Make the request with Basic Auth
    response = requests.get(
        url,
        params=params,
        auth=(API_KEY, SECRET_KEY),
        timeout=300  # 5 minute timeout for large exports
    )
    
    print(f"Response status: {response.status_code}")
    
    if response.status_code == 200:
        # Parse the zip file
        try:
            with zipfile.ZipFile(io.BytesIO(response.content)) as zip_file:
                filtered_events = []
                total_events = 0
                
                # Process each file in the zip
                for file_name in zip_file.namelist():
                    print(f"Processing file: {file_name}")
                    
                    with zip_file.open(file_name) as file:
                        # Check if file is gzipped
                        if file_name.endswith('.gz'):
                            # Read gzipped content
                            with gzip.open(file, 'rt', encoding='utf-8') as gz_file:
                                for line_num, line in enumerate(gz_file, 1):
                                    try:
                                        # Parse JSON line
                                        event = json.loads(line.strip())
                                        total_events += 1
                                        
                                        # Check if this matches the event type filter
                                        if event_type is None or event.get('event_type') == event_type:
                                            filtered_events.append(event)
                                            
                                            # Print first few events for verification
                                            if len(filtered_events) <= 3:
                                                print(f"Event #{len(filtered_events)}:")
                                                print(f"  Event Type: {event.get('event_type')}")
                                                print(f"  User ID: {event.get('user_id')}")
                                                print(f"  Event Time: {event.get('event_time')}")
                                                print(f"  Event Properties: {event.get('event_properties', {})}")
                                                print()
                                        
                                    except json.JSONDecodeError as e:
                                        print(f"Error parsing JSON on line {line_num}: {e}")
                                        continue
                        else:
                            # Handle non-gzipped files (fallback)
                            for line_num, line in enumerate(file, 1):
                                try:
                                    # Parse JSON line
                                    event = json.loads(line.decode('utf-8'))
                                    total_events += 1
                                    
                                    # Check if this matches the event type filter
                                    if event_type is None or event.get('event_type') == event_type:
                                        filtered_events.append(event)
                                        
                                        # Print first few events for verification
                                        if len(filtered_events) <= 3:
                                            print(f"Event #{len(filtered_events)}:")
                                            print(f"  Event Type: {event.get('event_type')}")
                                            print(f"  User ID: {event.get('user_id')}")
                                            print(f"  Event Time: {event.get('event_time')}")
                                            print(f"  Event Properties: {event.get('event_properties', {})}")
                                            print()
                                    
                                except json.JSONDecodeError as e:
                                    print(f"Error parsing JSON on line {line_num}: {e}")
                                    continue
                
                print(f"\nTotal events processed: {total_events}")
                print(f"Filtered events found: {len(filtered_events)}")
                
                # Save events to a JSON file
                event_type_suffix = f"_{event_type}" if event_type else ""
                date_suffix = f"_{start_date}_to_{end_date}" if start_date != end_date else f"_{start_date}"
                output_filename = f"{output_prefix}{date_suffix}{event_type_suffix}.json"
                with open(output_filename, 'w', encoding='utf-8') as f:
                    json.dump(filtered_events, f, indent=2, ensure_ascii=False)
                
                print(f"Events saved to: {output_filename}")
                
                # Also save a summary CSV
                if filtered_events:
                    csv_filename = f"{output_prefix}{date_suffix}{event_type_suffix}.csv"
                    with open(csv_filename, 'w', encoding='utf-8') as f:
                        # Write CSV header
                        f.write("event_type,user_id,event_time,event_properties,user_properties,platform,device_id,amplitude_id\n")
                        
                        # Write each event
                        for event in filtered_events:
                            event_type_val = event.get('event_type', '')
                            user_id = event.get('user_id', '')
                            event_time = event.get('event_time', '')
                            event_props = json.dumps(event.get('event_properties', {}))
                            user_props = json.dumps(event.get('user_properties', {}))
                            platform = event.get('platform', '')
                            device_id = event.get('device_id', '')
                            amplitude_id = event.get('amplitude_id', '')
                            
                            f.write(f'"{event_type_val}","{user_id}","{event_time}","{event_props}","{user_props}","{platform}","{device_id}","{amplitude_id}"\n')
                    
                    print(f"Events summary saved to: {csv_filename}")
                
                return filtered_events
                
        except zipfile.BadZipFile:
            print("Error: Response is not a valid zip file")
            print(f"Response content: {response.text[:500]}")
            return None
            
    elif response.status_code == 400:
        print("Error: Bad Request - The file size might be too large (>4GB)")
        print(f"Response: {response.text}")
        return None
    elif response.status_code == 404:
        print("Error: No data available for the specified time range")
        return None
    elif response.status_code == 504:
        print("Error: Timeout - The amount of data is too large")
        print("Consider using Amazon S3 export for large datasets")
        return None
    else:
        print(f"Error: {response.status_code} - {response.text}")
        return None

def main():
    """Main function with command line argument parsing"""
    parser = argparse.ArgumentParser(description='Export events from Amplitude')
    parser.add_argument('--start-date', '-s', default='20250806', 
                       help='Start date in YYYYMMDD format (default: 20250806)')
    parser.add_argument('--end-date', '-e', default=None,
                       help='End date in YYYYMMDD format (defaults to start-date if not specified)')
    parser.add_argument('--event-type', '-t', default=None,
                       help='Event type to filter for (e.g., purchase)')
    parser.add_argument('--output-prefix', '-o', default='amplitude_events',
                       help='Prefix for output files (default: amplitude_events)')
    
    args = parser.parse_args()
    
    try:
        # Validate date formats
        datetime.strptime(args.start_date, '%Y%m%d')
        if args.end_date:
            datetime.strptime(args.end_date, '%Y%m%d')
        
        # Export events
        events = export_events(args.start_date, args.end_date, args.event_type, args.output_prefix)
        
        if events:
            print(f"\nSuccessfully exported {len(events)} events")
        else:
            print("No events found or export failed")
            
    except ValueError as e:
        print(f"Error: Invalid date format. Use YYYYMMDD format. {e}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main() 