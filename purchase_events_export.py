import os
import json
import requests
import zipfile
import io
import gzip
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Amplitude API credentials
API_KEY = (os.getenv("AMPLITUDE_API_KEY") or "").strip()
SECRET_KEY = (os.getenv("AMPLITUDE_SECRET_KEY") or "").strip()
BASE_URL = os.getenv("AMPLITUDE_BASE", "https://amplitude.com")

def export_purchase_events(start_time="20250731T00", end_time="20250804T00"):
    """
    Export purchase events from Amplitude for a date range.
    
    Args:
        start_date (str): Start date in YYYYMMDD format (default: 20250805 for Aug 5, 2025)
        end_date (str): End date in YYYYMMDD format (default: 20250805 for Aug 5, 2025)
    """
    
    if not API_KEY or not SECRET_KEY:
        raise ValueError("AMPLITUDE_API_KEY and AMPLITUDE_SECRET_KEY must be set in environment variables")
    
    
    # Construct the export URL
    url = f"{BASE_URL}/api/2/export"
    params = {
        "start": start_time,
        "end": end_time
    }
    
    print(f"Exporting purchase events from {start_time} to {end_time}")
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
                purchase_events = []
                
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
                                        
                                        # Check if this is a purchase event
                                        if event.get('event_type') == 'purchase':
                                            purchase_events.append(event)
                                            
                                            # Print first few purchase events for verification
                                            if len(purchase_events) <= 5:
                                                print(f"Purchase event #{len(purchase_events)}:")
                                                print(f"  User ID: {event.get('user_id')}")
                                                print(f"  Event Time: {event.get('event_time')}")
                                                print(f"  Event Properties: {event.get('event_properties', {})}")
                                                print(f"  User Properties: {event.get('user_properties', {})}")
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
                                    
                                    # Check if this is a purchase event
                                    if event.get('event_type') == 'purchase':
                                        purchase_events.append(event)
                                        
                                        # Print first few purchase events for verification
                                        if len(purchase_events) <= 5:
                                            print(f"Purchase event #{len(purchase_events)}:")
                                            print(f"  User ID: {event.get('user_id')}")
                                            print(f"  Event Time: {event.get('event_time')}")
                                            print(f"  Event Properties: {event.get('event_properties', {})}")
                                            print(f"  User Properties: {event.get('user_properties', {})}")
                                            print()
                                    
                                except json.JSONDecodeError as e:
                                    print(f"Error parsing JSON on line {line_num}: {e}")
                                    continue
                
                print(f"\nTotal purchase events found: {len(purchase_events)}")
                
                # Save purchase events to a JSON file
                output_filename = f"purchase_events_{start_time}_to_{end_time}.json"
                with open(output_filename, 'w', encoding='utf-8') as f:
                    json.dump(purchase_events, f, indent=2, ensure_ascii=False)
                
                print(f"Purchase events saved to: {output_filename}")
                
                # Also save a summary CSV
                if purchase_events:
                    csv_filename = f"purchase_events_{start_time}_to_{end_time}.csv"
                    with open(csv_filename, 'w', encoding='utf-8') as f:
                        # Write CSV header
                        f.write("user_id,event_time,event_properties,user_properties,platform,device_id,amplitude_id\n")
                        
                        # Write each purchase event
                        for event in purchase_events:
                            user_id = event.get('user_id', '')
                            event_time = event.get('event_time', '')
                            event_props = json.dumps(event.get('event_properties', {}))
                            user_props = json.dumps(event.get('user_properties', {}))
                            platform = event.get('platform', '')
                            device_id = event.get('device_id', '')
                            amplitude_id = event.get('amplitude_id', '')
                            
                            f.write(f'"{user_id}","{event_time}","{event_props}","{user_props}","{platform}","{device_id}","{amplitude_id}"\n')
                    
                    print(f"Purchase events summary saved to: {csv_filename}")
                
                return purchase_events
                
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
    """Main function to run the purchase events export"""
    try:
        # Export purchase events for August 5, 2025 (you can modify these dates)
        purchase_events = export_purchase_events("20250731T16", "20250804T16")
        
        if purchase_events:
            print(f"\nSuccessfully exported {len(purchase_events)} purchase events")
        else:
            print("No purchase events found or export failed")
            
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main() 