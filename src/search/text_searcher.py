from dataclasses import dataclass
from typing import List
import logging
import re
from .hebrew_utils import normalize_hebrew_text

logger = logging.getLogger('council_search.search')


@dataclass
class SearchMatch:
    """Represents a single match with context"""
    position: int
    context: str
    match_text: str


class TextSearcher:
    """Searches text and extracts context"""

    def __init__(self, context_chars: int = 200):
        self.context_chars = context_chars

    def search_with_context(self, text: str, search_string: str) -> List[SearchMatch]:
        """
        Search for string in text and extract context around matches

        Args:
            text: The text to search in
            search_string: The string to search for

        Returns:
            List of SearchMatch objects with context
        """
        # Normalize both text and search string for better matching
        normalized_text = normalize_hebrew_text(text)
        normalized_search = normalize_hebrew_text(search_string)

        matches = []

        # Case-insensitive search
        pattern = re.compile(re.escape(normalized_search), re.IGNORECASE)

        for match in pattern.finditer(normalized_text):
            position = match.start()

            # Extract context before and after
            start = max(0, position - self.context_chars)
            end = min(len(normalized_text), position + len(normalized_search) + self.context_chars)

            context = normalized_text[start:end]

            # Add ellipsis if we're not at the start/end of the text
            if start > 0:
                context = '...' + context
            if end < len(normalized_text):
                context = context + '...'

            search_match = SearchMatch(
                position=position,
                context=context,
                match_text=match.group()
            )
            matches.append(search_match)

            logger.debug(f"Match found at position {position}")

        logger.info(f"Found {len(matches)} match(es) for '{search_string}'")
        return matches
