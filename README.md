# Amplitude Event Export Scripts

This repository contains scripts to export events from Amplitude using the Export API.

## Setup

1. **Environment Variables**: Create a `.env` file in the project root with your Amplitude API credentials:

```bash
AMPLITUDE_API_KEY=your_api_key_here
AMPLITUDE_SECRET_KEY=your_secret_key_here
AMPLITUDE_BASE=https://amplitude.com  # Use https://analytics.eu.amplitude.com for EU projects
```

2. **Install Dependencies**: Make sure you have the required Python packages:

```bash
pip install requests python-dotenv pandas openpyxl
```

## Scripts

### 1. `purchase_events_export.py` - Specific Purchase Events Export

This script is specifically designed to export purchase events for a date range.

**Usage:**
```bash
python purchase_events_export.py
```

**Features:**
- Exports all events for August 1-5, 2025 (20250801 to 20250805) by default
- Filters for events with `event_type = "purchase"`
- Supports date ranges (modify the function call in main() for different dates)
- Saves results to:
  - `purchase_events_20250801_to_20250805.json` (full event data)
  - `purchase_events_20250801_to_20250805.csv` (summary in CSV format)

### 2. `excel_formatter.py` - Convert CSV to Formatted Excel

This script converts the CSV output into a professionally formatted Excel spreadsheet with split columns.

**Usage:**
```bash
# Convert a CSV file to Excel
python excel_formatter.py purchase_events_20250801_to_20250805.csv

# Specify custom output file
python excel_formatter.py purchase_events_20250801_to_20250805.csv --output my_purchase_data.xlsx

# Skip summary sheet
python excel_formatter.py purchase_events_20250801_to_20250805.csv --no-summary
```

**Features:**
- Splits JSON columns into individual columns (amount, currency, product_id, etc.)
- Auto-adjusts column widths
- Professional formatting with headers
- Creates a summary sheet with key metrics
- Handles both event properties and user properties

### 3. `run_export_with_excel.py` - All-in-One Export and Format

This script combines the export and Excel formatting in one convenient process.

**Usage:**
```bash
python run_export_with_excel.py
```

**Features:**
- Automatically exports purchase events
- Converts to formatted Excel
- Adds summary sheet
- Provides progress updates
- Shows file information

### 4. `amplitude_export.py` - Flexible Event Export

This script allows you to export any events for any date with optional filtering.

**Usage Examples:**

```bash
# Export purchase events for August 6, 2025
python amplitude_export.py --start-date 20250806 --event-type purchase

# Export all events for August 6, 2025
python amplitude_export.py --start-date 20250806

# Export purchase events for a date range (Aug 5-7, 2025)
python amplitude_export.py --start-date 20250805 --end-date 20250807 --event-type purchase

# Export with custom output prefix
python amplitude_export.py --start-date 20250806 --event-type purchase --output-prefix my_purchase_data
```

**Command Line Arguments:**
- `--start-date` or `-s`: Start date in YYYYMMDD format (default: 20250806)
- `--end-date` or `-e`: End date in YYYYMMDD format (optional, defaults to start-date)
- `--event-type` or `-t`: Event type to filter for (optional)
- `--output-prefix` or `-o`: Prefix for output files (default: amplitude_events)

## Output Files

Both scripts generate two types of output files:

1. **JSON File**: Contains the complete event data with all properties
2. **CSV File**: Contains a summary with key fields:
   - event_type
   - user_id
   - event_time
   - event_properties (JSON string)
   - user_properties (JSON string)
   - platform
   - device_id
   - amplitude_id

## Important Notes

1. **Data Availability**: Export API data is available within 2 hours of server receipt
2. **Size Limits**: Maximum export size is 4GB. For larger datasets, use Amazon S3 export
3. **Time Format**: Use YYYYMMDDTHH format (e.g., 20250806T00 to 20250806T23 for full day)
4. **Authentication**: Uses Basic Auth with your API key and secret key

## Error Handling

The scripts handle common Amplitude API errors:
- **400**: File size too large (>4GB)
- **404**: No data available for the time range
- **504**: Timeout due to large data amount

## Example Output

```
Exporting purchase events for 20250806
Time range: 20250806T00 to 20250806T23
URL: https://amplitude.com/api/2/export
Response status: 200
Processing file: 20250806T00.json
Event #1:
  Event Type: purchase
  User ID: user123
  Event Time: 2025-08-06T10:30:00Z
  Event Properties: {'amount': 99.99, 'currency': 'USD'}

Total events processed: 15000
Filtered events found: 45
Events saved to: purchase_events_20250806.json
Events summary saved to: purchase_events_20250806.csv

Successfully exported 45 purchase events
``` 

## Funnels Reporting

### 5. `multiple_funnels.py` - Fetch multiple funnels with segments

Fetches Amplitude funnel results for multiple named funnels and optional segments, and writes a tidy CSV you can pivot or post-process.

Dependencies: `requests`, `python-dotenv`.

Environment variables (in `.env`):
```bash
AMPLITUDE_API_KEY=your_api_key_here
AMPLITUDE_SECRET_KEY=your_secret_key_here
```

What it does:
- Defines multiple funnels (each a sequence of events or event+filters)
- Optionally defines multiple audience segments
- Calls Amplitude `/api/2/funnels` for each funnel
- Appends rows to a CSV with per-step users, step conversion rate, and final conversion rate

Run:
```bash
python multiple_funnels.py
```

Output:
- `amplitude_funnels_<YYYYMMDD>_<YYYYMMDD>.csv`
  - Columns: `start_date,end_date,funnel_name,segment_index,segment_label,step_index,step_label,users_at_step,step_conversion_rate,final_conversion_rate`

Customize:
- Edit the `funnels` dict to set your funnel steps (strings or dicts with filters)
- Edit `segments_named` to add or remove segments
- Change `start_date` / `end_date` near the bottom of the file

### 6. `transform_output_format.py` - Pivot funnel CSVs into per-funnel sheets

Reads the CSV from `multiple_funnels.py` and produces:
- One CSV per funnel under `funnel_steps_output/`
- An optional combined CSV with all funnels stacked

Dependencies: `pandas`.

Run:
```bash
python transform_output_format.py
```

Input assumptions:
- `IN_CSV` points to the output from `multiple_funnels.py` (update the constant if needed)

Output:
- Per-funnel files in `funnel_steps_output/`
- Combined file named like `funnel_steps_<YYYYMMDD>_<YYYYMMDD>.csv`

## Push these two files to the cloud

Below are a few options. Pick one and run the commands in your terminal from the project root (`/Users/hipvan/Desktop/Ohouse`).

### Option A: New GitHub repository (requires GitHub CLI `gh` and `git`)
```bash
cd /Users/hipvan/Desktop/Ohouse
git init
git add multiple_funnels.py transform_output_format.py README.md
git commit -m "Add multiple_funnels and transform_output_format with docs"
gh repo create amplitude-funnels-tools --private --source=. --remote=origin --push
```

### Option B: GitHub Gist with both files (quick share)
```bash
cd /Users/hipvan/Desktop/Ohouse
gh gist create multiple_funnels.py transform_output_format.py -d "Amplitude funnels and transform scripts" -p
```

### Option C: Amazon S3 (requires AWS CLI configured)
```bash
aws s3 cp /Users/hipvan/Desktop/Ohouse/multiple_funnels.py s3://<your-bucket>/ohouse/
aws s3 cp /Users/hipvan/Desktop/Ohouse/transform_output_format.py s3://<your-bucket>/ohouse/
```

If you prefer Google Drive or another destination, let me know and I can provide exact commands.