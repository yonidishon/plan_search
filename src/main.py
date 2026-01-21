#!/usr/bin/env python3
"""
Council Meeting Protocol Search Engine

Search for specific strings in council meeting protocol PDFs
"""
import argparse
import sys
import json
from pathlib import Path
from datetime import datetime, timedelta
from typing import List
from concurrent.futures import ThreadPoolExecutor, as_completed
from tqdm import tqdm
import logging

# Add parent directory to path if running directly
if __name__ == '__main__' and __package__ is None:
    sys.path.insert(0, str(Path(__file__).parent.parent))

from config.search_config import SearchConfig, ScraperConfig, PDFConfig, COMMITTEE_TYPES
from src.utils.logger import setup_logger
from src.scraper import CouncilWebScraper, ManualCaptchaHandler, MeetingResult
from src.pdf import PDFDownloader, PDFTextExtractor
from src.pdf.html_handler import HTMLHandler
from src.search import TextSearcher
from src.output import CSVExporter, ProtocolSearchResult


logger = logging.getLogger('council_search.main')


class ProtocolSearchOrchestrator:
    """Main application orchestrator"""

    def __init__(self, search_config: SearchConfig, scraper_config: ScraperConfig,
                 pdf_config: PDFConfig):
        self.search_config = search_config
        self.scraper_config = scraper_config
        self.pdf_config = pdf_config

        # Initialize components
        self.captcha_handler = ManualCaptchaHandler(timeout=scraper_config.captcha_timeout)
        self.scraper = CouncilWebScraper(
            base_url=scraper_config.base_url,
            captcha_handler=self.captcha_handler,
            browser=scraper_config.browser,
            headless=search_config.headless,
            timeout=scraper_config.timeout
        )
        self.pdf_downloader = PDFDownloader(
            temp_dir=search_config.temp_dir,
            timeout=scraper_config.timeout
        )
        self.pdf_extractor = PDFTextExtractor(
            use_ocr=pdf_config.use_ocr,
            ocr_language=pdf_config.ocr_language,
            min_text_length=pdf_config.min_text_length
        )
        self.html_handler = HTMLHandler(timeout=scraper_config.timeout)
        self.text_searcher = TextSearcher(context_chars=search_config.context_chars)
        self.csv_exporter = CSVExporter()

    def run(self) -> List[ProtocolSearchResult]:
        """Run the complete search workflow"""
        logger.info("=" * 70)
        logger.info("Council Meeting Protocol Search Engine")
        logger.info("=" * 70)
        logger.info(f"Search string: '{self.search_config.search_string}'")
        logger.info(f"Date range: {self.search_config.date_from.date()} to {self.search_config.date_to.date()}")
        logger.info(f"Committee types: {', '.join(self.search_config.committee_types)}")
        logger.info("=" * 70)

        try:
            # Step 1: Search for meetings
            meetings = self._search_all_meetings()

            if not meetings:
                logger.warning("No meetings found matching criteria")
                return []

            # Step 2: Process PDFs and search
            results = self._process_pdfs_parallel(meetings)

            # Step 3: Export results
            self._export_results(results)

            # Step 4: Summary
            self._print_summary(results)

            return results

        finally:
            # Cleanup
            self._cleanup()

    def _search_all_meetings(self) -> List[MeetingResult]:
        """Search for all meetings across date range and committee types"""
        logger.info("Searching for meetings...")

        all_meetings = []

        # Split date range into yearly chunks
        year_ranges = self._get_yearly_chunks()

        # Search for each committee type and year
        total_searches = len(self.search_config.committee_types) * len(year_ranges)

        with tqdm(total=total_searches, desc="Searching meetings") as pbar:
            for committee_type in self.search_config.committee_types:
                for date_from, date_to in year_ranges:
                    try:
                        meetings = self.scraper.search_meetings(
                            date_from=date_from,
                            date_to=date_to,
                            committee_type=committee_type
                        )
                        all_meetings.extend(meetings)
                        pbar.set_postfix({'found': len(all_meetings)})

                    except Exception as e:
                        logger.error(f"Error searching {committee_type} {date_from.year}: {e}")

                    pbar.update(1)

        logger.info(f"Total meetings found: {len(all_meetings)}")
        return all_meetings

    def _get_yearly_chunks(self) -> List[tuple]:
        """Split date range into yearly chunks"""
        chunks = []
        current_year = self.search_config.date_from.year
        end_year = self.search_config.date_to.year

        while current_year <= end_year:
            year_start = datetime(current_year, 1, 1)
            year_end = datetime(current_year, 12, 31)

            # Adjust for first and last year
            if current_year == self.search_config.date_from.year:
                year_start = self.search_config.date_from
            if current_year == self.search_config.date_to.year:
                year_end = self.search_config.date_to

            chunks.append((year_start, year_end))
            current_year += 1

        return chunks

    def _process_pdfs_parallel(self, meetings: List[MeetingResult]) -> List[ProtocolSearchResult]:
        """Process PDFs in parallel and search for string"""
        logger.info(f"Processing {len(meetings)} PDFs...")

        results = []

        with ThreadPoolExecutor(max_workers=self.search_config.max_workers) as executor:
            # Submit all tasks
            future_to_meeting = {
                executor.submit(self._process_single_pdf, meeting): meeting
                for meeting in meetings
            }

            # Process completed tasks with progress bar
            with tqdm(total=len(meetings), desc="Processing PDFs") as pbar:
                for future in as_completed(future_to_meeting):
                    result = future.result()
                    if result:
                        results.append(result)
                    pbar.update(1)

        logger.info(f"Processed {len(results)} PDFs with matches")
        return results

    def _process_single_pdf(self, meeting: MeetingResult) -> ProtocolSearchResult:
        """Process a single meeting: handle both HTML pages and PDFs"""
        try:
            # Check if URL is a PDF or HTML page
            is_pdf = meeting.protocol_url.lower().endswith('.pdf')

            # Log the URL
            logger.debug(f"Processing {meeting.meeting_number}: {meeting.protocol_url}")

            if is_pdf:
                # Handle PDF file
                pdf_path = self.pdf_downloader.download_pdf(
                    url=meeting.protocol_url,
                    filename=f"{meeting.meeting_number.replace('/', '_')}.pdf"
                )

                try:
                    # Extract text from PDF
                    text, extraction_status = self.pdf_extractor.extract_text(pdf_path)
                finally:
                    # Always delete temp file
                    if pdf_path.exists():
                        pdf_path.unlink()
            else:
                # Handle HTML page
                logger.debug(f"URL appears to be HTML, fetching content directly")
                text, extraction_status = self.html_handler.fetch_and_extract_text(meeting.protocol_url)

            # Search for string
            matches = self.text_searcher.search_with_context(
                text=text,
                search_string=self.search_config.search_string
            )

            # Only return results with matches
            if matches:
                context_snippets = ' ||| '.join([m.context for m in matches])

                return ProtocolSearchResult(
                    meeting_date=meeting.meeting_date.strftime('%Y-%m-%d'),
                    meeting_number=meeting.meeting_number,
                    committee_type=meeting.committee_type,
                    protocol_url=meeting.protocol_url,
                    matches_found=len(matches),
                    context_snippets=context_snippets,
                    extraction_status=extraction_status,
                    search_timestamp=datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                )

        except Exception as e:
            logger.warning(f"Error processing {meeting.meeting_number}: {e}")
            return None

    def _export_results(self, results: List[ProtocolSearchResult]):
        """Export results to CSV/Excel"""
        logger.info(f"Exporting results to {self.search_config.output_file}")

        self.csv_exporter.export(
            results=results,
            output_path=self.search_config.output_file,
            format=self.search_config.output_format,
            search_string=self.search_config.search_string
        )

    def _print_summary(self, results: List[ProtocolSearchResult]):
        """Print summary statistics"""
        logger.info("=" * 70)
        logger.info("SEARCH SUMMARY")
        logger.info("=" * 70)
        logger.info(f"Total meetings with matches: {len(results)}")

        if results:
            total_matches = sum(r.matches_found for r in results)
            logger.info(f"Total matches found: {total_matches}")

            # Status breakdown
            status_counts = {}
            for r in results:
                status_counts[r.extraction_status] = status_counts.get(r.extraction_status, 0) + 1

            logger.info("Extraction status:")
            for status, count in status_counts.items():
                logger.info(f"  {status}: {count}")

        logger.info(f"Results saved to: {self.search_config.output_file}")
        logger.info("=" * 70)

    def _cleanup(self):
        """Cleanup resources"""
        logger.info("Cleaning up...")
        self.scraper.close()
        self.pdf_downloader.cleanup_temp_files()


def parse_arguments():
    """Parse command-line arguments"""
    parser = argparse.ArgumentParser(
        description='Search council meeting protocol PDFs for specific strings'
    )

    # Config file or individual args
    parser.add_argument('--config', type=str, help='Path to JSON config file')

    # Search parameters
    parser.add_argument('--search', type=str, help='String to search for')
    parser.add_argument('--date-from', type=str, help='Start date (YYYY-MM-DD)')
    parser.add_argument('--date-to', type=str, help='End date (YYYY-MM-DD)')
    parser.add_argument('--committee', type=str, action='append',
                       help='Committee type(s) in Hebrew (can specify multiple)')
    parser.add_argument('--output', type=str, help='Output file path')
    parser.add_argument('--format', type=str, choices=['csv', 'excel'],
                       default='csv', help='Output format')

    # Optional parameters
    parser.add_argument('--context', type=int, default=200,
                       help='Context characters before/after match (default: 200)')
    parser.add_argument('--workers', type=int, default=3,
                       help='Number of parallel workers (default: 3)')
    parser.add_argument('--no-headless', action='store_true',
                       help='Show browser window (useful for CAPTCHA)')
    parser.add_argument('--verbose', action='store_true',
                       help='Verbose logging')

    return parser.parse_args()


def load_config_from_file(config_path: str) -> tuple:
    """Load configuration from JSON file"""
    with open(config_path, 'r', encoding='utf-8') as f:
        config_data = json.load(f)

    search_config = SearchConfig(**config_data.get('search', {}))
    scraper_config = ScraperConfig(**config_data.get('scraper', {}))
    pdf_config = PDFConfig(**config_data.get('pdf', {}))

    return search_config, scraper_config, pdf_config


def main():
    """Main entry point"""
    args = parse_arguments()

    # Setup logging
    setup_logger(verbose=args.verbose)

    try:
        # Load configuration
        if args.config:
            search_config, scraper_config, pdf_config = load_config_from_file(args.config)
        else:
            # Build config from arguments
            if not all([args.search, args.date_from, args.date_to, args.output]):
                logger.error("Must provide --search, --date-from, --date-to, and --output")
                sys.exit(1)

            committees = args.committee if args.committee else [COMMITTEE_TYPES['local']]

            search_config = SearchConfig(
                search_string=args.search,
                date_from=datetime.fromisoformat(args.date_from),
                date_to=datetime.fromisoformat(args.date_to),
                committee_types=committees,
                output_file=Path(args.output),
                output_format=args.format,
                context_chars=args.context,
                max_workers=args.workers,
                headless=not args.no_headless
            )
            scraper_config = ScraperConfig()
            pdf_config = PDFConfig()

        # Run search
        orchestrator = ProtocolSearchOrchestrator(search_config, scraper_config, pdf_config)
        results = orchestrator.run()

        sys.exit(0 if results else 1)

    except KeyboardInterrupt:
        logger.info("Interrupted by user")
        sys.exit(130)
    except Exception as e:
        logger.exception(f"Fatal error: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
