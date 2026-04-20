#!/usr/bin/env python3
"""Test suite for lyrics injection functionality.

Tests the ability to use user-provided text files as ground truth lyrics
for forced alignment instead of WhisperX transcription.
"""

import json
import os
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, Mock, patch

# Stub heavy ML/GPU modules so tests run without the full analysis environment.
# Uses setdefault so real modules take precedence when available.
for _stub in ("torch", "torchaudio", "whisperx", "whisper_compat",
              "audio", "language", "stems", "key_detect", "transcribe"):
    sys.modules.setdefault(_stub, MagicMock())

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
    
    def test_align_lyrics_with_text_file(self):
        """Test the main align_lyrics function with a text file."""
        # whisperx is imported locally inside align_lyrics, so configure the sys.modules stub
        mock_whisperx = sys.modules["whisperx"]
        mock_whisperx.load_audio.return_value = self.sample_audio

        mock_alignment_result = {
            "segments": [{
                "words": [
                    {"word": "Hello", "start": 1.0, "end": 1.5},
                    {"word": "world", "start": 1.5, "end": 2.0},
                    {"word": "this", "start": 2.0, "end": 2.3},
                    {"word": "is", "start": 2.3, "end": 2.5},
                    {"word": "a", "start": 2.5, "end": 2.6},
                    {"word": "test", "start": 2.6, "end": 3.0},
                ]
            }]
        }

        with patch("align.detect_vocal_region", return_value=(1.0, 9.0)), \
             patch("align.detect_language_multiwindow", return_value="en"), \
             patch("align.align_with_fallback", return_value=mock_alignment_result) as mock_align:

            vocals_file = os.path.join(self.temp_path, "vocals.wav")
            with open(vocals_file, "w") as f:
                f.write("fake audio")

            from align import align_lyrics
            result = align_lyrics(self.lyrics_file, vocals_file, "cpu", model_name="large-v3")

            self.assertEqual(result["language"], "en")
            self.assertEqual(result["source"], "lyrics")
            self.assertTrue(len(result["segments"]) > 0)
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


class TestParseEdgeCases(unittest.TestCase):
    """Edge cases in parse_lyrics_file for real-world user files and LRCLIB output."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.temp_path = self.temp_dir.name

    def tearDown(self):
        self.temp_dir.cleanup()

    def _write(self, name, content, mode="w", encoding="utf-8"):
        path = os.path.join(self.temp_path, name)
        with open(path, mode, encoding=encoding) as f:
            f.write(content)
        return path

    def test_lrclib_json_format(self):
        """LRCLIB lyrics are saved by Rust as {"lines": [...]} JSON - verify parsed correctly."""
        from align import parse_lyrics_file
        lrclib_data = {"lines": ["Never gonna give you up", "Never gonna let you down"]}
        path = os.path.join(self.temp_path, "abc123_lyrics.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(lrclib_data, f)
        lines = parse_lyrics_file(path)
        self.assertEqual(lines, ["Never gonna give you up", "Never gonna let you down"])

    def test_json_missing_lines_key(self):
        """JSON without a 'lines' key should raise a clear error."""
        from align import parse_lyrics_file
        path = self._write("bad_schema.json", json.dumps({"text": "some lyric"}))
        with self.assertRaises(ValueError):
            parse_lyrics_file(path)

    def test_json_lines_not_a_list(self):
        """JSON where 'lines' is not an array should raise a clear error."""
        from align import parse_lyrics_file
        path = self._write("bad_type.json", json.dumps({"lines": "not a list"}))
        with self.assertRaises(ValueError):
            parse_lyrics_file(path)

    def test_lrc_timestamps_stripped_from_txt(self):
        """User files from lyric apps may contain LRC timestamps - they should be stripped."""
        from align import parse_lyrics_file
        content = "[00:12.34] Never gonna give you up\n[00:16.78] Never gonna let you down\n"
        path = self._write("lrc_style.txt", content)
        lines = parse_lyrics_file(path)
        self.assertEqual(lines, ["Never gonna give you up", "Never gonna let you down"])

    def test_lrc_timestamps_colon_format(self):
        """LRC files sometimes use [mm:ss:xx] with colons instead of dots."""
        from align import parse_lyrics_file
        content = "[00:12:34] Some lyric\n[00:16:78] Another line\n"
        path = self._write("lrc_colon.txt", content)
        lines = parse_lyrics_file(path)
        self.assertEqual(lines, ["Some lyric", "Another line"])

    def test_utf8_bom_txt(self):
        """Files saved by Windows Notepad have a UTF-8 BOM - should be handled cleanly."""
        from align import parse_lyrics_file
        path = self._write("bom.txt", "First line\nSecond line\n", encoding="utf-8-sig")
        lines = parse_lyrics_file(path)
        self.assertEqual(lines, ["First line", "Second line"])

    def test_utf8_bom_json(self):
        """BOM in JSON files (rare but real) should not break parsing."""
        from align import parse_lyrics_file
        path = self._write(
            "bom.json",
            json.dumps({"lines": ["Line one", "Line two"]}),
            encoding="utf-8-sig",
        )
        lines = parse_lyrics_file(path)
        self.assertEqual(lines, ["Line one", "Line two"])

    def test_windows_crlf_line_endings(self):
        """Files with Windows CRLF line endings should parse identically to LF."""
        from align import parse_lyrics_file
        path = self._write("crlf.txt", "First line\r\nSecond line\r\n")
        lines = parse_lyrics_file(path)
        self.assertEqual(lines, ["First line", "Second line"])


class TestTranscribeOrAlignRouting(unittest.TestCase):
    """Verify transcribe_or_align routes to align_lyrics vs transcribe_vocals correctly."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.temp_path = self.temp_dir.name

    def tearDown(self):
        self.temp_dir.cleanup()

    @patch("pipeline.align_lyrics")
    @patch("pipeline.transcribe_vocals")
    def test_routes_to_align_when_lyrics_path_given(self, mock_transcribe, mock_align):
        """With a valid lyrics_path pointing to an existing file, align_lyrics is called."""
        from pipeline import transcribe_or_align
        lyrics_file = os.path.join(self.temp_path, "lyrics.txt")
        with open(lyrics_file, "w") as f:
            f.write("Some lyric\n")
        mock_align.return_value = {"language": "en", "segments": [], "source": "lyrics"}

        transcribe_or_align("vocals.mp3", "audio.mp3", "cpu", model_name="base", lyrics_path=lyrics_file)

        mock_align.assert_called_once()
        mock_transcribe.assert_not_called()

    @patch("pipeline.align_lyrics")
    @patch("pipeline.transcribe_vocals")
    def test_routes_to_transcribe_when_no_lyrics_path(self, mock_transcribe, mock_align):
        """With lyrics_path=None, transcribe_vocals is called."""
        from pipeline import transcribe_or_align
        mock_transcribe.return_value = {"language": "en", "segments": [], "source": "generated"}

        transcribe_or_align("vocals.mp3", "audio.mp3", "cpu", model_name="base", lyrics_path=None)

        mock_transcribe.assert_called_once()
        mock_align.assert_not_called()

    @patch("pipeline.align_lyrics")
    @patch("pipeline.transcribe_vocals")
    def test_falls_back_to_transcribe_when_lyrics_file_missing(self, mock_transcribe, mock_align):
        """If lyrics_path is set but the file doesn't exist, fall back to transcription."""
        from pipeline import transcribe_or_align
        mock_transcribe.return_value = {"language": "en", "segments": [], "source": "generated"}

        transcribe_or_align(
            "vocals.mp3", "audio.mp3", "cpu",
            model_name="base",
            lyrics_path="/nonexistent/path/lyrics.txt",
        )

        mock_transcribe.assert_called_once()
        mock_align.assert_not_called()


class TestMapWordsToLines(unittest.TestCase):
    """Unit tests for _map_words_to_lines word-matching logic."""

    def _make_align_result(self, words):
        return {"segments": [{"words": words}]}

    def test_basic_word_mapping(self):
        """Words should be matched to lines in order."""
        from align import _map_words_to_lines
        align_result = self._make_align_result([
            {"word": "hello", "start": 1.0, "end": 1.5},
            {"word": "world", "start": 1.5, "end": 2.0},
        ])
        segments = _map_words_to_lines(align_result, ["hello world"])
        self.assertEqual(len(segments), 1)
        self.assertEqual(segments[0]["start"], 1.0)
        self.assertEqual(segments[0]["end"], 2.0)
        self.assertEqual(len(segments[0]["words"]), 2)

    def test_duplicate_words_assigned_in_order(self):
        """When the same word appears multiple times, timestamps are assigned sequentially."""
        from align import _map_words_to_lines
        align_result = self._make_align_result([
            {"word": "la", "start": 1.0, "end": 1.5},
            {"word": "la", "start": 2.0, "end": 2.5},
            {"word": "la", "start": 3.0, "end": 3.5},
        ])
        segments = _map_words_to_lines(align_result, ["la la", "la"])
        self.assertEqual(segments[0]["words"][0]["start"], 1.0)
        self.assertEqual(segments[0]["words"][1]["start"], 2.0)
        self.assertEqual(segments[1]["words"][0]["start"], 3.0)

    def test_unaligned_words_are_interpolated(self):
        """Words that WhisperX couldn't align get interpolated timestamps, not dropped."""
        from align import _map_words_to_lines
        # Only "hello" and "world" are aligned; "missing" is not
        align_result = self._make_align_result([
            {"word": "hello", "start": 1.0, "end": 1.5},
            {"word": "world", "start": 2.0, "end": 2.5},
        ])
        segments = _map_words_to_lines(align_result, ["hello missing world"])
        self.assertEqual(len(segments), 1)
        # All 3 words should appear (missing one gets interpolated)
        self.assertEqual(len(segments[0]["words"]), 3)
        self.assertIsNotNone(segments[0]["words"][1]["start"])

    def test_line_with_no_aligned_words_is_dropped(self):
        """A line where no words were aligned at all should be omitted from output."""
        from align import _map_words_to_lines
        align_result = self._make_align_result([
            {"word": "hello", "start": 1.0, "end": 1.5},
        ])
        # "zzzzz" will never match anything
        segments = _map_words_to_lines(align_result, ["hello", "zzzzz"])
        texts = [s["text"] for s in segments]
        self.assertIn("hello", texts)
        self.assertNotIn("zzzzz", texts)

    def test_long_line_split_into_chunks(self):
        """Lines with more than 10 words are split into sub-segments."""
        from align import _map_words_to_lines
        words = [{"word": f"w{i}", "start": float(i), "end": float(i) + 0.5} for i in range(12)]
        align_result = self._make_align_result(words)
        line = " ".join(f"w{i}" for i in range(12))
        segments = _map_words_to_lines(align_result, [line])
        self.assertGreater(len(segments), 1)
        for seg in segments:
            self.assertLessEqual(len(seg["words"]), 10)


class TestNormaliseForAlignment(unittest.TestCase):
    """Tests for _normalise_for_alignment — the pre-processing applied before whisperx.align()."""

    def _norm(self, text):
        from align import _normalise_for_alignment
        return _normalise_for_alignment(text)

    def test_lowercases(self):
        self.assertEqual(self._norm("Hello World"), "hello world")

    def test_strips_punctuation(self):
        self.assertEqual(self._norm("Hello, world!"), "hello world")

    def test_preserves_apostrophes(self):
        """Apostrophes in contractions must survive so 'don't' stays 'don't'."""
        self.assertEqual(self._norm("Don't stop believin'"), "don't stop believin'")

    def test_strips_accents(self):
        self.assertEqual(self._norm("Ñoño café"), "nono cafe")

    def test_strips_unicode_punctuation(self):
        self.assertEqual(self._norm("Rock 'n' Roll… forever!"), "rock 'n' roll forever")

    def test_collapses_whitespace(self):
        self.assertEqual(self._norm("too   many   spaces"), "too many spaces")

    def test_empty_string(self):
        self.assertEqual(self._norm(""), "")

    def test_normalised_text_used_for_alignment_not_display(self):
        """align_lyrics must pass normalised text to the aligner but return original lines."""
        mock_whisperx = sys.modules["whisperx"]
        audio = np.random.randn(16000 * 10)
        mock_whisperx.load_audio.return_value = audio

        mock_result = {"segments": [{"words": [
            {"word": "hello", "start": 1.0, "end": 1.3},
            {"word": "world", "start": 1.3, "end": 1.6},
        ]}]}

        with patch("align.detect_vocal_region", return_value=(1.0, 9.0)), \
             patch("align.detect_language_multiwindow", return_value="en"), \
             patch("align.align_with_fallback", return_value=mock_result) as mock_align:

            import tempfile, os
            tmp = tempfile.NamedTemporaryFile(suffix=".txt", mode="w", delete=False)
            tmp.write("Hello, world!")
            tmp.close()
            try:
                from align import align_lyrics
                result = align_lyrics(tmp.name, "vocals.wav", "cpu")
                # The text passed to the aligner should be normalised (no punctuation, lowercase)
                call_segments = mock_align.call_args[0][0]
                self.assertEqual(call_segments[0]["text"], "hello world")
                # The segment text returned to the caller should be the original
                if result["segments"]:
                    self.assertEqual(result["segments"][0]["text"], "Hello, world!")
            finally:
                os.unlink(tmp.name)


if __name__ == "__main__":
    # Run tests
    unittest.main(verbosity=2)