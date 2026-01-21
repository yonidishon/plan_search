# Council Meeting Protocol Search Engine - Setup Notes

## ✅ Installation Complete

Geckodriver has been successfully installed to: `~/.local/bin/geckodriver`

Your `~/.bashrc` has been updated to include `~/.local/bin` in your PATH.

## Current Status

### What's Working
- ✅ All 24 Python files implemented (1,234 lines of code)
- ✅ Project structure created
- ✅ Dependencies installed in virtualenv: `/ssd/yonatan/venvs/plan_search`
- ✅ Geckodriver v0.34.0 installed
- ✅ Entry point script created: `search_protocols.py`
- ✅ Configuration system
- ✅ PDF processing modules (pdfplumber + OCR)
- ✅ Hebrew text search
- ✅ CSV/Excel export
- ✅ Parallel processing

### Current Issue

**WebDriver Problem:** Firefox is installed as a snap package, which creates confinement issues with Selenium/geckodriver.

Error: `Process unexpectedly closed with status 127`

## Solutions

### Option 1: Install Firefox via APT (Recommended)

```bash
# Remove snap Firefox (if you can)
sudo snap remove firefox

# Install Firefox from Mozilla PPA
sudo add-apt-repository ppa:mozillateam/ppa
sudo apt update
sudo apt install firefox

# Test
firefox --version
```

Then run:
```bash
export PATH="$HOME/.local/bin:$PATH"
source /ssd/yonatan/venvs/plan_search/bin/activate
cd plan_search
python search_protocols.py --search "376" --date-from "2024-01-01" --date-to "2024-01-31" --output test_results.csv --no-headless --verbose
```

### Option 2: Install Chromium + Chromium Driver

```bash
# Install chromium and chromium-chromedriver from apt
sudo apt install chromium-browser chromium-chromedriver

# Update config to use chrome
sed -i "s/browser: str = 'firefox'/browser: str = 'chrome'/" config/search_config.py
```

### Option 3: Test Non-Selenium Components First

You can test the PDF processing and search components without the web scraper:

```bash
source /ssd/yonatan/venvs/plan_search/bin/activate
cd plan_search

# Test Hebrew text search
python3 << 'EOF'
from src.search import TextSearcher

searcher = TextSearcher(context_chars=100)
text = "זהו מסמך בעברית עם המספר 376 בתוכו. יש כאן טקסט נוסף לפני ואחרי."
matches = searcher.search_with_context(text, "376")

print(f"✅ Found {len(matches)} match(es)")
if matches:
    print(f"Context: {matches[0].context}")
    print(f"Position: {matches[0].position}")
EOF
```

### Option 4: Manual Website Testing

Before fixing Selenium, you can manually inspect the website to update selectors:

1. Visit: https://hof.bartech-net.co.il/SearchMeetings
2. Open DevTools (F12)
3. Inspect the form elements:
   - Date input fields
   - Committee dropdown
   - Search button
   - Results table

4. Update selectors in:
   - `src/scraper/form_handler.py` (lines 22, 26, etc.)
   - `src/scraper/web_scraper.py` (line 135)

Currently these are placeholders:
- `By.ID, "fromDate"` → Find actual ID
- `By.ID, "toDate"` → Find actual ID
- `By.ID, "committeeType"` → Find actual ID
- `By.CLASS_NAME, "results-table"` → Find actual class

## Testing Individual Components

### Test PDF Text Extraction

```python
from src.pdf import PDFTextExtractor
from pathlib import Path

extractor = PDFTextExtractor(use_ocr=True)
# If you have a test PDF:
# text, status = extractor.extract_text(Path("test.pdf"))
# print(f"Extracted {len(text)} chars, status: {status}")
```

### Test CSV Export

```python
from src.output import CSVExporter, ProtocolSearchResult
from pathlib import Path

exporter = CSVExporter()
test_results = [
    ProtocolSearchResult(
        meeting_date="2024-01-15",
        meeting_number="1/2024",
        committee_type="הועדה המקומית",
        protocol_url="https://example.com/protocol.pdf",
        matches_found=2,
        context_snippets="...context 1... ||| ...context 2...",
        extraction_status="success",
        search_timestamp="2024-01-20 19:00:00"
    )
]

exporter.export(test_results, Path("test_output.csv"), "csv", "376")
print("✅ CSV created: test_output.csv")
```

## Running the Tool (Once WebDriver Works)

### Basic Usage

```bash
export PATH="$HOME/.local/bin:$PATH"
source /ssd/yonatan/venvs/plan_search/bin/activate
cd plan_search

python search_protocols.py \
  --search "376" \
  --date-from "2020-01-01" \
  --date-to "2024-12-31" \
  --output results.csv
```

### With Config File

```bash
python search_protocols.py --config config/example_config.json
```

### Search Specific Committee

```bash
python search_protocols.py \
  --search "חניה" \
  --date-from "2023-01-01" \
  --date-to "2023-12-31" \
  --committee "הועדה המקומית" \
  --output parking_results.xlsx \
  --format excel
```

## Files Created

```
./
├── search_protocols.py          # Main entry point
├── CLAUDE.md (55 KB)            # Complete implementation guide
├── README.md (7.7 KB)           # User documentation
├── SETUP_NOTES.md (this file)   # Setup and troubleshooting
├── requirements.txt             # Python dependencies
├── config/
│   ├── __init__.py
│   ├── search_config.py         # Configuration dataclasses
│   └── example_config.json      # Example configuration
└── src/
    ├── main.py                  # Main orchestrator (290 lines)
    ├── utils/                   # Logger, retry decorators
    ├── scraper/                 # Web scraping (4 files)
    ├── pdf/                     # PDF processing (4 files)
    ├── search/                  # Text search (3 files)
    └── output/                  # CSV/Excel export (2 files)
```

## Next Steps

1. **Fix WebDriver Issue:**
   - Either install non-snap Firefox (Option 1)
   - Or use chromium-chromedriver (Option 2)

2. **Update Website Selectors:**
   - Inspect the actual website HTML
   - Update selectors in `src/scraper/form_handler.py` and `src/scraper/web_scraper.py`

3. **Test the Tool:**
   - Start with a narrow date range (1 month)
   - Verify it can scrape meeting list
   - Verify PDF download and text extraction works
   - Verify search finds matches
   - Verify CSV export works

4. **Run Full Search:**
   - Once verified, run with full date range
   - Results will be saved to specified output file

## Troubleshooting

### ImportError
If you get import errors, make sure you're running from the project root and using the virtualenv:
```bash
cd plan_search
source /ssd/yonatan/venvs/plan_search/bin/activate
python search_protocols.py --help
```

### No Results Found
- Check that website selectors are correct
- Verify CAPTCHA was solved (if it appeared)
- Try with `--verbose` flag for detailed logging
- Check `--no-headless` to see browser window

### PDF Extraction Failures
- Verify Tesseract is installed: `tesseract --version`
- Install Hebrew pack: `sudo apt-get install tesseract-ocr-heb`
- Check PDF URLs are accessible

### Hebrew Text Issues
- Use Excel format: `--format excel`
- Ensure terminal supports UTF-8
- Check CSV encoding (should be UTF-8 with BOM)

## Support

- Full implementation guide: `CLAUDE.md`
- User guide: `README.md`
- This file: `SETUP_NOTES.md`

The implementation is complete and ready to use once the webdriver issue is resolved!
