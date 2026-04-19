# Ground Truth Lyrics Injection Implementation Plan

## Overview
Implement a system to allow users to provide ground truth lyrics (from text files or future API integrations like Genius) that will be used instead of WhisperX transcription, leveraging the existing forced alignment infrastructure.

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

### Phase 2: Generic Text File Support
3. **Extend lyrics file format support**:
   - Update `align.py` to support plain text files (not just JSON)
   - Add format detection and parsing logic
   - Write tests for various text file formats (.txt, .lrc, .json)

4. **Add Rust-side lyrics file management**:
   - Create `LyricsSource` enum in `song.rs` (File, LRCLIB, Future: Genius)
   - Add lyrics file path storage in song metadata
   - Implement cache management for user-provided lyrics files

### Phase 3: UI Integration
5. **Add Tauri commands for lyrics management**:
   - `import_lyrics_file(file_hash: String, lyrics_path: String)` 
   - `remove_lyrics_file(file_hash: String)`
   - `get_lyrics_source(file_hash: String) -> Option<LyricsSource>`

6. **Frontend components** (React):
   - Add lyrics upload dialog in song management UI
   - Display lyrics source indicator (transcribed vs imported)
   - Add option to choose between transcription and alignment

### Phase 4: Advanced Features & API Foundation
7. **Lyrics validation and preprocessing**:
   - Add text cleaning and normalization
   - Implement lyrics quality scoring
   - Add fallback to transcription if alignment fails

8. **API integration foundation**:
   - Abstract lyrics fetching interface for future Genius API
   - Add configuration for external lyrics sources
   - Implement rate limiting and caching for API calls

### Phase 5: Integration Testing & Polish
9. **End-to-end testing**:
   - Test full pipeline with imported lyrics vs transcription
   - Performance testing for alignment vs transcription
   - Error handling and recovery scenarios

10. **Documentation and CLI tools**:
    - Add lyrics import to CLI interface
    - Update user documentation
    - Create migration tools for existing libraries

## Key Technical Details

### File Structure
```
app-core/
├── analyzer/
│   ├── test_lyrics_injection.py    # New test suite
│   ├── align.py                    # Extend for text files
│   └── lyrics_sources.py           # New: API abstraction
├── src/
│   ├── lyrics.rs                   # New: lyrics management
│   ├── song.rs                     # Extend with LyricsSource
│   └── analyzer.rs                 # Extend commands
└── tests/
    ├── fixtures/                   # Test data
    └── lyrics_integration_test.rs   # New integration tests
```

### WhisperX Integration
- Leverage existing `--lyrics` parameter support in pipeline
- Use forced alignment with user text instead of transcription
- Maintain word-level timestamps through alignment process

### Testing Strategy
- **Unit tests**: Individual component testing (file parsing, validation)
- **Integration tests**: Full pipeline testing with sample audio/lyrics
- **Performance tests**: Alignment speed vs transcription speed
- **Error handling tests**: Malformed files, mismatched lyrics

### Benefits
- **Accuracy**: User-provided lyrics eliminate transcription errors
- **Speed**: Alignment is faster than full transcription
- **Flexibility**: Foundation for multiple lyrics sources (Genius, Musixmatch, etc.)
- **Compatibility**: Seamless fallback to existing transcription system

This plan follows TDD principles by establishing comprehensive testing first, then implementing features incrementally with continuous validation.