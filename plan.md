# Ground Truth Lyrics Injection Implementation Plan (Text Files Focus)

## Overview
Implement a system to allow users to provide ground truth lyrics from text files that will be used instead of WhisperX transcription, leveraging the existing forced alignment infrastructure. Focus on text file support only, keeping existing LRCLIB integration as-is.

## Current State Analysis
- **Existing Lyrics System**: LRCLIB API integration already exists in `analyzer.rs:544-664`
- **Alignment Infrastructure**: `align.py` handles forced alignment of pre-existing lyrics to audio
- **Pipeline Integration**: `pipeline.py:110-135` has `transcribe_or_align()` that chooses between transcription and alignment based on `lyrics_path`
- **Server Protocol**: JSON command structure supports `lyrics_path` parameter

## Test-Driven Development Plan

### Phase 1: Foundation & Testing Infrastructure
1. **Create Python test framework**:
   - Add `app-core/analyzer/test_lyrics_injection.py`
   - Set up pytest configuration and sample test data
   - Create mock audio files and reference lyrics for testing

2. **Add Rust test infrastructure**:
   - Create test fixtures in `app-core/src/` for lyrics file handling
   - Add integration tests for Tauri command layer

### Phase 2: Text File Support
3. **Extend lyrics file format support**:
   - Update `align.py` to support plain text files (.txt) in addition to existing JSON format
   - Add format detection (JSON vs plain text)
   - Write tests for text file parsing and validation

4. **Add Rust-side lyrics file management**:
   - Create `LyricsSource` enum in `song.rs` (UserFile, LRCLIB)
   - Add user lyrics file path storage in song metadata
   - Implement cache management for user-provided lyrics files

### Phase 3: UI Integration
5. **Add Tauri commands for lyrics management**:
   - `import_lyrics_file(file_hash: String, lyrics_path: String)` 
   - `remove_lyrics_file(file_hash: String)`
   - `get_lyrics_source(file_hash: String) -> Option<LyricsSource>`

6. **Frontend components** (React):
   - Add lyrics file upload dialog in song management UI
   - Display lyrics source indicator (transcribed vs imported vs LRCLIB)
   - Add option to choose between transcription and alignment

### Phase 4: Validation & Polish
7. **Lyrics validation and preprocessing**:
   - Add text cleaning and normalization for user files
   - Implement basic lyrics quality checks (non-empty, reasonable length)
   - Add fallback to transcription if alignment fails

8. **End-to-end testing**:
   - Test full pipeline with imported text files vs transcription
   - Performance testing for alignment vs transcription
   - Error handling for malformed or mismatched lyrics files

## Key Technical Details

### File Structure
```
app-core/
├── analyzer/
│   ├── test_lyrics_injection.py    # New test suite
│   └── align.py                    # Extend for plain text files
├── src/
│   ├── lyrics.rs                   # New: user lyrics file management
│   ├── song.rs                     # Extend with LyricsSource
│   └── analyzer.rs                 # Extend with lyrics commands
└── tests/
    ├── fixtures/                   # Test data (sample audio + lyrics)
    └── lyrics_integration_test.rs   # New integration tests
```

### Text File Format Support
- **Plain text (.txt)**: Line-by-line lyrics, one line per lyric segment
- **Existing JSON**: Keep current LRCLIB format compatibility
- **Auto-detection**: Detect format based on file content/extension

### WhisperX Integration
- Leverage existing `lyrics_path` parameter in pipeline
- Use forced alignment with user text instead of transcription
- Maintain word-level timestamps through alignment process

### Testing Strategy
- **Unit tests**: File parsing, validation, format detection
- **Integration tests**: Full pipeline with sample audio/lyrics files
- **Performance tests**: Alignment speed vs transcription speed
- **Error handling tests**: Invalid files, mismatched lyrics

### Benefits
- **Accuracy**: User-provided lyrics eliminate transcription errors
- **Speed**: Alignment is faster than full transcription
- **Simplicity**: Focus on text files keeps implementation straightforward
- **Compatibility**: Works alongside existing LRCLIB system

This streamlined plan focuses on implementing robust text file support while maintaining the existing LRCLIB functionality, following TDD principles throughout.