#!/usr/bin/env python3
"""Simple tests for lyrics format detection without ML dependencies."""

import json
import os
import tempfile
import unittest

# Test fixtures - sample data for testing
SAMPLE_LYRICS_TEXT = """Hello world this is a test
These are sample lyrics for testing
The alignment should work with these words
Even with punctuation and different lengths"""

SAMPLE_LYRICS_JSON = {
    "lines": [
        "Hello world this is a test",
        "These are sample lyrics for testing", 
        "The alignment should work with these words",
        "Even with punctuation and different lengths"
    ]
}

def detect_lyrics_format(lyrics_path: str) -> str:
    """Detect the format of a lyrics file (text or json).
    
    Args:
        lyrics_path: Path to the lyrics file
        
    Returns:
        Format type: "text" or "json"
    """
    if not os.path.isfile(lyrics_path):
        raise ValueError(f"Lyrics file not found: {lyrics_path}")
    
    # First try by extension
    _, ext = os.path.splitext(lyrics_path.lower())
    if ext == ".txt":
        return "text"
    elif ext == ".json":
        return "json"
    
    # If extension is ambiguous, try to parse as JSON
    try:
        with open(lyrics_path, "r", encoding="utf-8") as f:
            content = f.read().strip()
            if content.startswith("{") and content.endswith("}"):
                json.loads(content)
                return "json"
    except (json.JSONDecodeError, UnicodeDecodeError):
        pass
    
    # Default to text format
    return "text"


def parse_lyrics_file(lyrics_path: str) -> list[str]:
    """Parse a lyrics file and return cleaned lines.
    
    Args:
        lyrics_path: Path to the lyrics file
        
    Returns:
        List of cleaned lyric lines
        
    Raises:
        ValueError: If file is empty or invalid format
    """
    format_type = detect_lyrics_format(lyrics_path)
    
    if format_type == "json":
        with open(lyrics_path, "r", encoding="utf-8") as f:
            try:
                lyrics_data = json.load(f)
                lines = lyrics_data.get("lines", [])
            except json.JSONDecodeError as e:
                raise ValueError(f"Invalid JSON format in lyrics file: {e}")
    else:  # text format
        with open(lyrics_path, "r", encoding="utf-8") as f:
            try:
                content = f.read()
                lines = [line.strip() for line in content.splitlines()]
            except UnicodeDecodeError as e:
                raise ValueError(f"Invalid text encoding in lyrics file: {e}")
    
    # Clean and validate lines
    clean_lines: list[str] = []
    for line in lines:
        text = line.strip() if isinstance(line, str) else str(line).strip()
        if text:
            clean_lines.append(text)
    
    if not clean_lines:
        raise ValueError("Lyrics file contains no valid text content")
    
    print(f"[test] Parsed {len(clean_lines)} lyrics lines from {format_type} file")
    return clean_lines


class TestLyricsFileFormat(unittest.TestCase):
    """Test detection and parsing of different lyrics file formats."""
    
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.temp_path = self.temp_dir.name
    
    def tearDown(self):
        self.temp_dir.cleanup()
    
    def test_detect_text_file_format(self):
        """Test detection of plain text file format."""
        text_file = os.path.join(self.temp_path, "lyrics.txt")
        with open(text_file, "w", encoding="utf-8") as f:
            f.write(SAMPLE_LYRICS_TEXT)
        
        format_type = detect_lyrics_format(text_file)
        self.assertEqual(format_type, "text")
    
    def test_detect_json_file_format(self):
        """Test detection of JSON file format."""
        json_file = os.path.join(self.temp_path, "lyrics.json")
        with open(json_file, "w", encoding="utf-8") as f:
            json.dump(SAMPLE_LYRICS_JSON, f)
        
        format_type = detect_lyrics_format(json_file)
        self.assertEqual(format_type, "json")
    
    def test_parse_text_file(self):
        """Test parsing of plain text lyrics file."""
        text_file = os.path.join(self.temp_path, "lyrics.txt")
        with open(text_file, "w", encoding="utf-8") as f:
            f.write(SAMPLE_LYRICS_TEXT)
        
        lines = parse_lyrics_file(text_file)
        
        expected_lines = [
            "Hello world this is a test",
            "These are sample lyrics for testing",
            "The alignment should work with these words", 
            "Even with punctuation and different lengths"
        ]
        self.assertEqual(lines, expected_lines)
    
    def test_parse_json_file(self):
        """Test parsing of JSON lyrics file (existing format)."""
        json_file = os.path.join(self.temp_path, "lyrics.json")
        with open(json_file, "w", encoding="utf-8") as f:
            json.dump(SAMPLE_LYRICS_JSON, f)
        
        lines = parse_lyrics_file(json_file)
        
        expected_lines = SAMPLE_LYRICS_JSON["lines"]
        self.assertEqual(lines, expected_lines)
    
    def test_empty_file_handling(self):
        """Test handling of empty lyrics files."""
        empty_file = os.path.join(self.temp_path, "empty.txt")
        with open(empty_file, "w", encoding="utf-8") as f:
            f.write("")
        
        with self.assertRaises(ValueError) as cm:
            parse_lyrics_file(empty_file)
        
        self.assertIn("no valid text content", str(cm.exception))
    
    def test_malformed_json_handling(self):
        """Test handling of malformed JSON files."""
        bad_json_file = os.path.join(self.temp_path, "bad.json")
        with open(bad_json_file, "w", encoding="utf-8") as f:
            f.write("{ invalid json content")
        
        with self.assertRaises(ValueError) as cm:
            parse_lyrics_file(bad_json_file)
        
        self.assertIn("Invalid JSON format", str(cm.exception))
    
    def test_whitespace_only_file(self):
        """Test handling of files with only whitespace."""
        whitespace_file = os.path.join(self.temp_path, "whitespace.txt")
        with open(whitespace_file, "w", encoding="utf-8") as f:
            f.write("   \n  \n\t  ")
        
        with self.assertRaises(ValueError) as cm:
            parse_lyrics_file(whitespace_file)
        
        self.assertIn("no valid text content", str(cm.exception))
    
    def test_mixed_empty_lines(self):
        """Test parsing files with mixed content and empty lines."""
        mixed_file = os.path.join(self.temp_path, "mixed.txt")
        with open(mixed_file, "w", encoding="utf-8") as f:
            f.write("First line\n\n  \nSecond line\n\n   Third line   \n")
        
        lines = parse_lyrics_file(mixed_file)
        
        expected = ["First line", "Second line", "Third line"]
        self.assertEqual(lines, expected)
    
    def test_file_not_found(self):
        """Test handling of non-existent files."""
        nonexistent_file = os.path.join(self.temp_path, "does_not_exist.txt")
        
        with self.assertRaises(ValueError) as cm:
            detect_lyrics_format(nonexistent_file)
        
        self.assertIn("not found", str(cm.exception))


if __name__ == "__main__":
    unittest.main(verbosity=2)