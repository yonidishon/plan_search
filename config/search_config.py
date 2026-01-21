from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import List
import tempfile


@dataclass
class SearchConfig:
    """Main search configuration"""
    search_string: str
    date_from: datetime
    date_to: datetime
    committee_types: List[str]
    output_file: Path
    output_format: str = 'csv'  # 'csv' or 'excel'
    context_chars: int = 200  # Characters before/after match
    max_workers: int = 3  # Parallel PDF processing threads
    temp_dir: Path = field(default_factory=lambda: Path(tempfile.gettempdir()) / 'council_search')
    headless: bool = True  # Run browser in headless mode

    def __post_init__(self):
        if isinstance(self.output_file, str):
            self.output_file = Path(self.output_file)
        if isinstance(self.temp_dir, str):
            self.temp_dir = Path(self.temp_dir)
        if isinstance(self.date_from, str):
            self.date_from = datetime.fromisoformat(self.date_from)
        if isinstance(self.date_to, str):
            self.date_to = datetime.fromisoformat(self.date_to)


@dataclass
class ScraperConfig:
    """Web scraper settings"""
    base_url: str = 'https://hof.bartech-net.co.il/SearchMeetingResults/?searchType=ByMeetingDetails&TypeOfMeeting=&MeetingNumber='
    timeout: int = 30
    page_load_wait: int = 10
    browser: str = 'chrome'  # 'chrome' or 'firefox'
    captcha_timeout: int = 120  # Time to wait for manual CAPTCHA


@dataclass
class PDFConfig:
    """PDF processing settings"""
    use_ocr: bool = True  # Fallback to OCR if text extraction fails
    ocr_language: str = 'heb'  # Hebrew OCR
    min_text_length: int = 100  # Minimum chars to consider successful


# Committee type mappings (Hebrew names from website)
COMMITTEE_TYPES = {
    'all': 'הכול',
    'local': 'הועדה המקומית',
    'subcommittee': 'ועדת משנה',
    'appeals': 'ועדת ערר',
    'licensing': 'רשות רישוי מקומית'
}