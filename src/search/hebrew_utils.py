import re
import unicodedata


def normalize_hebrew_text(text: str) -> str:
    """Normalize Hebrew text for searching"""
    # Remove nikud (diacritical marks)
    text = ''.join(char for char in text if unicodedata.category(char) != 'Mn')

    # Normalize whitespace
    text = re.sub(r'\s+', ' ', text)

    # Remove zero-width characters
    text = text.replace('\u200b', '')  # Zero-width space
    text = text.replace('\u200c', '')  # Zero-width non-joiner
    text = text.replace('\u200d', '')  # Zero-width joiner

    return text.strip()


def is_hebrew(text: str) -> bool:
    """Check if text contains Hebrew characters"""
    hebrew_pattern = re.compile(r'[\u0590-\u05FF]')
    return bool(hebrew_pattern.search(text))
