# Test Files for Lyrics Injection Feature

This directory contains sample test data for manually testing the lyrics injection functionality.

## Directory Structure

```
test-files/
├── lyrics/           # Sample lyrics files in various formats
│   ├── lyrics-sample.txt     # Valid plain text lyrics
│   ├── lyrics-sample.json    # Valid JSON lyrics  
│   ├── lyrics-empty.txt      # Empty file (should fail validation)
│   ├── lyrics-bad.json       # Malformed JSON (should fail validation)
│   └── lyrics-long.txt       # Long lyrics lines (edge case testing)
├── audio/            # Place test audio files here (.mp3, .flac, .wav)
└── README.md         # This file
```

## Usage

1. **Audio Files**: Add your own test audio files to the `audio/` directory
   - Recommended: 30 seconds - 2 minutes duration
   - Clear vocals work best for alignment testing
   - Supported formats: MP3, FLAC, WAV, M4A, etc.

2. **Lyrics Testing**: Use the provided lyrics files to test different scenarios
   - `lyrics-sample.txt/json`: Basic successful import
   - `lyrics-empty.txt`: Error handling for empty files
   - `lyrics-bad.json`: Error handling for malformed JSON
   - `lyrics-long.txt`: Edge case with very long lyrics lines

## Test Audio Recommendations

Since we cannot include copyrighted audio, obtain test files from:
- **FreeMusicArchive.org**: Royalty-free music
- **Personal recordings**: Short voice samples
- **Instrumental + vocal tracks**: From your music collection
- **Online generators**: Text-to-speech for testing alignment

## Testing Workflow

See `../test-guide.md` for complete manual testing procedures using these files.