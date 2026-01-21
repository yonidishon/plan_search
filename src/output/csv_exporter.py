from dataclasses import dataclass
from pathlib import Path
from typing import List
from datetime import datetime
import pandas as pd
import logging

logger = logging.getLogger('council_search.output')


@dataclass
class ProtocolSearchResult:
    """Result from searching a single protocol"""
    meeting_date: str
    meeting_number: str
    committee_type: str
    protocol_url: str
    matches_found: int
    context_snippets: str
    extraction_status: str
    search_timestamp: str


class CSVExporter:
    """Exports search results to CSV/Excel"""

    def export(self, results: List[ProtocolSearchResult], output_path: Path,
               format: str = 'csv', search_string: str = None):
        """
        Export results to CSV or Excel

        Args:
            results: List of search results
            output_path: Output file path
            format: 'csv' or 'excel'
            search_string: The search string (for metadata)
        """
        logger.info(f"Exporting {len(results)} results to {output_path}")

        if not results:
            logger.warning("No results to export")
            self._create_empty_file(output_path, format, search_string)
            return

        # Convert to DataFrame
        df = pd.DataFrame([
            {
                'meeting_date': r.meeting_date,
                'meeting_number': r.meeting_number,
                'committee_type': r.committee_type,
                'protocol_url': r.protocol_url,
                'matches_found': r.matches_found,
                'match_contexts': r.context_snippets,
                'extraction_status': r.extraction_status,
                'search_timestamp': r.search_timestamp
            }
            for r in results
        ])

        # Sort by date (newest first)
        df['meeting_date'] = pd.to_datetime(df['meeting_date'])
        df = df.sort_values('meeting_date', ascending=False)
        df['meeting_date'] = df['meeting_date'].dt.strftime('%Y-%m-%d')

        # Export based on format
        if format == 'excel':
            self._export_excel(df, output_path, search_string)
        else:
            self._export_csv(df, output_path)

        logger.info(f"Export completed successfully: {output_path}")

    def _export_csv(self, df: pd.DataFrame, output_path: Path):
        """Export to CSV with UTF-8 BOM for Excel compatibility"""
        df.to_csv(
            output_path,
            index=False,
            encoding='utf-8-sig',  # UTF-8 with BOM for Excel
        )

    def _export_excel(self, df: pd.DataFrame, output_path: Path, search_string: str = None):
        """Export to Excel with formatting"""
        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            # Write results
            df.to_excel(writer, sheet_name='Results', index=False)

            # Auto-adjust column widths
            worksheet = writer.sheets['Results']
            for idx, col in enumerate(df.columns):
                max_length = max(
                    df[col].astype(str).apply(len).max(),
                    len(col)
                ) + 2
                worksheet.column_dimensions[chr(65 + idx)].width = min(max_length, 50)

            # Add search parameters sheet
            if search_string:
                params_df = pd.DataFrame({
                    'Parameter': ['Search String', 'Total Results', 'Export Time'],
                    'Value': [
                        search_string,
                        len(df),
                        datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    ]
                })
                params_df.to_excel(writer, sheet_name='Search Parameters', index=False)

    def _create_empty_file(self, output_path: Path, format: str, search_string: str = None):
        """Create empty results file"""
        empty_df = pd.DataFrame(columns=[
            'meeting_date', 'meeting_number', 'committee_type', 'protocol_url',
            'matches_found', 'match_contexts', 'extraction_status', 'search_timestamp'
        ])

        if format == 'excel':
            with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
                empty_df.to_excel(writer, sheet_name='Results', index=False)

                params_df = pd.DataFrame({
                    'Parameter': ['Search String', 'Total Results'],
                    'Value': [search_string or 'N/A', 0]
                })
                params_df.to_excel(writer, sheet_name='Search Parameters', index=False)
        else:
            empty_df.to_csv(output_path, index=False, encoding='utf-8-sig')
