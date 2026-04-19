#!/usr/bin/env python3
"""Test suite for lyrics injection functionality.

Tests the ability to use user-provided text files as ground truth lyrics
for forced alignment instead of WhisperX transcription.
"""

import json
import os
import tempfile
import unittest
from unittest.mock import Mock, patch
import numpy as np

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
        
        # Test format detection function (to be implemented)
        from align import detect_lyrics_format
        format_type = detect_lyrics_format(text_file)
        self.assertEqual(format_type, "text")
    
    def test_detect_json_file_format(self):
        """Test detection of JSON file format."""
        json_file = os.path.join(self.temp_path, "lyrics.json")
        with open(json_file, "w", encoding="utf-8") as f:
            json.dump(SAMPLE_LYRICS_JSON, f)
        
        from align import detect_lyrics_format
        format_type = detect_lyrics_format(json_file)
        self.assertEqual(format_type, "json")
    
    def test_parse_text_file(self):
        """Test parsing of plain text lyrics file."""
        text_file = os.path.join(self.temp_path, "lyrics.txt")
        with open(text_file, "w", encoding="utf-8") as f:
            f.write(SAMPLE_LYRICS_TEXT)
        
        from align import parse_lyrics_file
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
        
        from align import parse_lyrics_file
        lines = parse_lyrics_file(json_file)
        
        expected_lines = SAMPLE_LYRICS_JSON["lines"]
        self.assertEqual(lines, expected_lines)
    
    def test_empty_file_handling(self):
        """Test handling of empty lyrics files."""
        empty_file = os.path.join(self.temp_path, "empty.txt")
        with open(empty_file, "w", encoding="utf-8") as f:
            f.write("")
        
        from align import parse_lyrics_file
        with self.assertRaises(ValueError):
            parse_lyrics_file(empty_file)
    
    def test_malformed_json_handling(self):
        """Test handling of malformed JSON files."""
        bad_json_file = os.path.join(self.temp_path, "bad.json")
        with open(bad_json_file, "w", encoding="utf-8") as f:
            f.write("{ invalid json content")
        
        from align import parse_lyrics_file
        with self.assertRaises(ValueError):
            parse_lyrics_file(bad_json_file)


class TestLyricsAlignment(unittest.TestCase):
    """Test the forced alignment process with user-provided lyrics."""
    
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.temp_path = self.temp_dir.name
        
        # Create sample audio (mock)
        self.sample_audio = np.random.randn(16000 * 10)  # 10 seconds at 16kHz
        
        # Create sample lyrics file
        self.lyrics_file = os.path.join(self.temp_path, "test_lyrics.txt")
        with open(self.lyrics_file, "w", encoding="utf-8") as f:
            f.write(SAMPLE_LYRICS_TEXT)
    
    def tearDown(self):
        self.temp_dir.cleanup()
    
    @patch('align.whisperx')
    def test_align_lyrics_with_text_file(self, mock_whisperx):
        """Test the main align_lyrics function with a text file."""
        # Mock whisperx audio loading
        mock_whisperx.load_audio.return_value = self.sample_audio
        
        # Mock vocal region detection
        with patch('align.detect_vocal_region') as mock_detect:
            mock_detect.return_value = (1.0, 9.0)  # 1s to 9s vocal region
            
            # Mock language detection
            with patch('align.detect_language_multiwindow') as mock_lang:
                mock_lang.return_value = "en"
                
                # Mock alignment result
                mock_alignment_result = {
                    "segments": [{
                        "words": [
                            {"word": "Hello", "start": 1.0, "end": 1.5},
                            {"word": "world", "start": 1.5, "end": 2.0},
                            {"word": "this", "start": 2.0, "end": 2.3},
                            {"word": "is", "start": 2.3, "end": 2.5},
                            {"word": "a", "start": 2.5, "end": 2.6},
                            {"word": "test", "start": 2.6, "end": 3.0}
                        ]
                    }]
                }
                
                with patch('align.align_with_fallback') as mock_align:
                    mock_align.return_value = mock_alignment_result
                    
                    # Create fake vocals file
                    vocals_file = os.path.join(self.temp_path, "vocals.wav")
                    with open(vocals_file, "w") as f:
                        f.write("fake audio")
                    
                    from align import align_lyrics
                    result = align_lyrics(
                        self.lyrics_file,
                        vocals_file,
                        "cpu",
                        model_name="large-v3"
                    )
                    
                    self.assertEqual(result["language"], "en")
                    self.assertEqual(result["source"], "lyrics")
                    self.assertTrue(len(result["segments"]) > 0)
                    
                    # Verify the function was called with text file content
                    mock_align.assert_called_once()
    
    def test_lyrics_validation(self):
        """Test validation of lyrics file content."""
        # Test file with only whitespace
        whitespace_file = os.path.join(self.temp_path, "whitespace.txt")
        with open(whitespace_file, "w", encoding="utf-8") as f:
            f.write("   \n  \n\t  ")
        
        from align import parse_lyrics_file
        with self.assertRaises(ValueError):
            parse_lyrics_file(whitespace_file)
        
        # Test file with very long lines (potential issue)
        long_line_file = os.path.join(self.temp_path, "long.txt") 
        with open(long_line_file, "w", encoding="utf-8") as f:
            f.write("A" * 1000 + "\nNormal line")
        
        lines = parse_lyrics_file(long_line_file)
        self.assertEqual(len(lines), 2)
        self.assertTrue(len(lines[0]) == 1000)


class TestIntegration(unittest.TestCase):
    """Integration tests for the complete lyrics injection pipeline."""
    
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.temp_path = self.temp_dir.name
    
    def tearDown(self):
        self.temp_dir.cleanup()
    
    @patch('pipeline.separate_and_cache')
    @patch('pipeline.detect_key')
    def test_pipeline_with_lyrics_file(self, mock_detect_key, mock_separate):
        """Test the full pipeline with a user-provided lyrics file."""
        # Setup mocks
        mock_detect_key.return_value = "C"
        vocals_path = os.path.join(self.temp_path, "vocals.mp3")
        mock_separate.return_value = vocals_path
        
        # Create fake vocals file
        with open(vocals_path, "w") as f:
            f.write("fake vocals")
        
        # Create lyrics file
        lyrics_file = os.path.join(self.temp_path, "user_lyrics.txt")
        with open(lyrics_file, "w", encoding="utf-8") as f:
            f.write(SAMPLE_LYRICS_TEXT)
        
        # Mock the alignment result
        with patch('pipeline.transcribe_or_align') as mock_transcribe_or_align:
            mock_result = {
                "language": "en",
                "segments": [{"text": "Hello world", "start": 1.0, "end": 2.0}],
                "source": "lyrics"
            }
            mock_transcribe_or_align.return_value = mock_result
            
            from pipeline import run_pipeline
            
            # Fake audio file
            audio_file = os.path.join(self.temp_path, "test.mp3")
            with open(audio_file, "w") as f:
                f.write("fake audio")
            
            run_pipeline(
                audio_file,
                self.temp_path,
                "test_hash",
                "cpu",
                lyrics_path=lyrics_file
            )
            
            # Verify transcribe_or_align was called with lyrics path
            mock_transcribe_or_align.assert_called_once()
            args = mock_transcribe_or_align.call_args[1]
            self.assertEqual(args["lyrics_path"], lyrics_file)


if __name__ == "__main__":
    # Run tests
    unittest.main(verbosity=2)