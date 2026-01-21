# Council Meeting Protocol Search Engine

A Python tool for searching council meeting protocol PDFs from the Hof HaCarmel planning committee website.

## Overview

This tool automates the process of:
1. Searching for council meetings within a date range
2. Downloading protocol PDFs
3. Extracting text (with OCR support for scanned documents)
4. Searching for specific strings within the protocols
5. Exporting results to CSV/Excel with context snippets

## Features

- **Automated Web Scraping**: Uses Selenium to interact with the council website
- **Hebrew Text Support**: Full UTF-8 encoding and Hebrew text normalization
- **PDF Processing**: Extracts text from PDFs with OCR fallback for scanned documents
- **Parallel Processing**: Processes multiple PDFs simultaneously for better performance
- **Flexible Output**: Export results to CSV or Excel format
- **Context Extraction**: Shows text before and after each match
- **Date Range Chunking**: Automatically splits searches into yearly chunks
- **Manual CAPTCHA Handling**: Pauses for user to solve CAPTCHA when needed

## Quick Start

### Prerequisites

- Python 3.8 or higher
- Chrome or Firefox browser
- Tesseract OCR with Hebrew support

### Installation

1. **Install System Dependencies (Ubuntu/Debian)**

```bash
sudo apt-get update
sudo apt-get install tesseract-ocr tesseract-ocr-heb poppler-utils
```

2. **Install Python Dependencies**

```bash
cd plan_search
pip install -r requirements.txt
```

3. **Verify Installation**

```bash
tesseract --version
tesseract --list-langs | grep heb
```

### Basic Usage

```bash
python src/main.py \
  --search "376" \
  --date-from "2020-01-01" \
  --date-to "2024-12-31" \
  --output results.csv
```

This will:
- Search for the string "376" in all protocols from 2020-2024
- Search the local committee (default)
- Save results to `results.csv`

## Usage Examples

### Search Specific Committee

```bash
python src/main.py \
  --search "חניה" \
  --date-from "2023-01-01" \
  --date-to "2023-12-31" \
  --committee "הועדה המקומית" \
  --output parking.csv
```

### Search Multiple Committees

```bash
python src/main.py \
  --search "376" \
  --date-from "2023" \
  --date-to "2024" \
  --committee "הועדה המקומית" \
  --committee "ועדת משנה" \
  --output results.csv
```

### Export to Excel

```bash
python src/main.py \
  --search "376" \
  --date-from "2020" \
  --date-to "2024" \
  --output results.xlsx \
  --format excel
```

### Show Browser (for CAPTCHA)

```bash
python src/main.py \
  --search "376" \
  --date-from "2023" \
  --date-to "2024" \
  --output results.csv \
  --no-headless
```

### Adjust Context Size

```bash
python src/main.py \
  --search "376" \
  --date-from "2023" \
  --date-to "2024" \
  --output results.csv \
  --context 300
```

### Use Configuration File

Create a JSON config file:

```json
{
  "search": {
    "search_string": "376",
    "date_from": "2020-01-01",
    "date_to": "2024-12-31",
    "committee_types": ["הועדה המקומית"],
    "output_file": "results.csv",
    "output_format": "excel",
    "context_chars": 200
  }
}
```

Run with config:

```bash
python src/main.py --config my_search.json
```

## Command-Line Options

| Option | Description | Default |
|--------|-------------|---------|
| `--config` | Path to JSON configuration file | None |
| `--search` | String to search for (required) | None |
| `--date-from` | Start date (YYYY-MM-DD) (required) | None |
| `--date-to` | End date (YYYY-MM-DD) (required) | None |
| `--committee` | Committee type in Hebrew (can specify multiple) | הועדה המקומית |
| `--output` | Output file path (required) | None |
| `--format` | Output format: csv or excel | csv |
| `--context` | Context characters before/after match | 200 |
| `--workers` | Number of parallel PDF processing threads | 3 |
| `--no-headless` | Show browser window (useful for CAPTCHA) | False |
| `--verbose` | Enable verbose logging | False |

## Committee Types

Available committee types (in Hebrew):
- `הועדה המקומית` - Local Committee (default)
- `ועדת משנה` - Subcommittee
- `ועדת ערר` - Appeals Committee
- `רשות רישוי מקומית` - Local Licensing Authority

## Output Format

### CSV Output

Results are saved with UTF-8 BOM encoding for Excel compatibility:

```csv
meeting_date,meeting_number,committee_type,protocol_url,matches_found,match_contexts,extraction_status,search_timestamp
2023-05-15,23/2023,הועדה המקומית,https://...,2,...context1... ||| ...context2...,success,2024-01-20 14:30:00
```

### Excel Output

Excel files contain two sheets:
1. **Results**: All search results with formatted columns
2. **Search Parameters**: Metadata about the search

## Troubleshooting

### CAPTCHA Issues

If you encounter CAPTCHA:
1. Run with `--no-headless` to see the browser
2. The tool will pause and display a message
3. Manually solve the CAPTCHA in the browser window
4. The tool will automatically continue after you solve it

### PDF Extraction Failures

If many PDFs show "failed" status:
1. Verify Tesseract is installed: `tesseract --version`
2. Install Hebrew pack: `sudo apt-get install tesseract-ocr-heb`
3. Check internet connection and PDF URLs
4. Enable verbose logging: `--verbose`

### Hebrew Encoding Problems

If Hebrew text appears garbled:
1. Use Excel format: `--format excel`
2. In Excel: Data → From Text/CSV → select UTF-8 encoding
3. Ensure your terminal supports UTF-8

### WebDriver Errors

If Selenium crashes:
1. Update Chrome: `sudo apt-get upgrade google-chrome-stable`
2. Clear cache: `rm -rf ~/.wdm/`
3. Check Chrome version matches ChromeDriver

## Performance Tips

1. **Narrow Date Range**: Start with a small date range to test
2. **Adjust Workers**: Increase `--workers` for faster processing (if you have good bandwidth)
3. **Use Headless**: Run in headless mode (default) for better performance
4. **Filter Committees**: Only search committees you need

## Limitations

1. **Manual CAPTCHA**: Currently requires manual intervention for CAPTCHA
2. **Single String**: Searches one string at a time (run multiple times for multiple strings)
3. **Website Changes**: If website structure changes, selectors may need updating
4. **Rate Limiting**: Website may have rate limits; add delays if needed

## Project Structure

```
plan_search/
├── config/                   # Configuration files
│   ├── search_config.py     # Config dataclasses
│   └── example_config.json  # Example configuration
├── src/
│   ├── main.py              # Main entry point
│   ├── scraper/             # Web scraping modules
│   ├── pdf/                 # PDF processing modules
│   ├── search/              # Text search modules
│   ├── output/              # Export modules
│   └── utils/               # Utility functions
├── tests/                   # Test files
├── examples/                # Usage examples
├── requirements.txt         # Python dependencies
├── CLAUDE.md               # Implementation guide
└── README.md               # This file
```

## Development

### Running Tests

```bash
pytest tests/ -v
```

### Contributing

For detailed implementation instructions, see [CLAUDE.md](CLAUDE.md).

## License

This is a personal project for searching public council meeting records.

## Support

For issues or questions:
1. Check the [Troubleshooting](#troubleshooting) section
2. Enable verbose logging: `--verbose`
3. Review the implementation guide: [CLAUDE.md](CLAUDE.md)

## Acknowledgments

Built for searching the Hof HaCarmel Local Planning Committee meeting protocols.

Website: https://hof.bartech-net.co.il/SearchMeetings
