# End-to-End Testing Guide: Lyrics Injection Feature

This guide provides comprehensive manual testing procedures for the ground truth lyrics injection functionality in Nightingale.

## Prerequisites

### System Requirements
- **Rust**: 1.85+ (edition 2024) 
- **Node.js**: 20+
- **pnpm**: latest
- **Python**: 3.10 (automatically managed by Nightingale)
- **Operating System**: macOS, Linux, or Windows

### Development Tools
- Code editor (VS Code recommended)
- Audio files for testing (.mp3, .flac, .wav, etc.)
- Text editor for creating lyrics files

## Development Environment Setup

### 1. Initial Setup
```bash
# Clone and navigate to repository
cd /path/to/nightingale

# Install frontend dependencies
cd client
pnpm install
cd ..

# Verify Rust compilation
cargo check
```

### 2. Running Development Version
```bash
# Start development server with hot reload
cargo desktop dev
```

**Expected Behavior:**
- Nightingale window opens
- On first run: Setup wizard appears for Python environment initialization
- Allow setup to complete (downloads Python 3.10, ML models, etc.)
- Setup can take 5-15 minutes depending on internet connection

### 3. Development Database Location
- **Config**: `~/.nightingale/config.json`
- **Database**: `<selected-data-folder>/songs.db` 
- **Cache**: `<selected-data-folder>/cache/`
- **Logs**: `~/.nightingale/nightingale.log`

## Test Data Preparation

### 1. Create Sample Lyrics Files

#### Text Format (lyrics-sample.txt)
```
Hello world this is a test song
These are sample lyrics for testing alignment
The system should work with natural language
Even with punctuation and different lengths
```

#### JSON Format (lyrics-sample.json)
```json
{
  "lines": [
    "Hello world this is a test song",
    "These are sample lyrics for testing alignment", 
    "The system should work with natural language",
    "Even with punctuation and different lengths"
  ]
}
```

#### Advanced Test Cases

**Empty File (lyrics-empty.txt)**
```
(empty file)
```

**Malformed JSON (lyrics-bad.json)**
```json
{ "lines": [
  "Missing closing bracket and quotes
}
```

**Long Lines (lyrics-long.txt)**
```
This is an extremely long line of lyrics that goes on and on and on to test how the system handles very lengthy lyrical content that might exceed normal expectations
Short line
Another extremely long line that contains many words and should test the validation and parsing systems thoroughly
```

### 2. Audio Files for Testing

**Recommended Test Audio:**
- **Duration**: 30 seconds - 2 minutes (for quick testing)
- **Format**: MP3, FLAC, or WAV
- **Content**: Clear vocals, minimal background noise
- **Language**: English (for consistency with test lyrics)

**Obtain Test Audio:**
- Use royalty-free music from FreeMusicArchive
- Record short voice samples
- Use instrumental + vocal tracks from your personal collection

### 3. Test Directory Structure
```
test-files/
├── audio/
│   ├── sample-song.mp3
│   ├── short-clip.wav
│   └── vocal-clear.flac
└── lyrics/
    ├── lyrics-sample.txt
    ├── lyrics-sample.json
    ├── lyrics-empty.txt
    ├── lyrics-bad.json
    └── lyrics-long.txt
```

## Manual Testing Scenarios

### Test Case 1: Basic Lyrics Import (.txt format)

**Setup:**
1. Launch Nightingale dev version
2. Add audio file to library (drag & drop or scan folder)
3. Wait for initial scan to complete

**Test Steps:**
1. Right-click on song in library
2. Select "Import Lyrics" (once UI is implemented)
3. Choose `lyrics-sample.txt` file
4. Verify success message appears

**Expected Results:**
- ✅ File dialog opens with .txt and .json filters
- ✅ Success message: "Lyrics imported from [file path]"
- ✅ Song shows "UserFile" source indicator
- ✅ Song `is_analyzed` status resets to `false`

**Backend Verification:**
```bash
# Check cache directory for user lyrics file
ls ~/.nightingale/cache/*_user_lyrics.txt

# Check database for updated song record
sqlite3 ~/.nightingale/songs.db "SELECT file_hash, transcript_source, user_lyrics_path FROM songs WHERE file_hash = 'SONG_HASH';"
```

### Test Case 2: JSON Format Import

**Test Steps:**
1. Follow Test Case 1 but select `lyrics-sample.json`
2. Verify format detection works correctly

**Expected Results:**
- ✅ JSON file accepted and parsed correctly
- ✅ Same behavior as text file import

### Test Case 3: Analysis with User Lyrics

**Setup:**
- Complete Test Case 1 (lyrics imported)

**Test Steps:**
1. Right-click song → "Analyze" (trigger re-analysis)
2. Monitor analysis queue status
3. Wait for analysis completion

**Expected Results:**
- ✅ Analysis starts and shows progress
- ✅ User lyrics prioritized over LRCLIB
- ✅ Alignment process completes successfully
- ✅ Song marked as `is_analyzed: true`
- ✅ `transcript_source: "UserFile"`

**Log Verification:**
```bash
# Monitor analysis logs
tail -f ~/.nightingale/nightingale.log

# Look for:
# "[nightingale:LOG] Parsed X lyrics lines from text file"
# "[analyzer] Using user lyrics file: [path]"
```

### Test Case 4: Playback Verification

**Setup:**
- Complete Test Case 3 (analysis with user lyrics)

**Test Steps:**
1. Click song to start playback
2. Observe lyrics display during playback
3. Verify timing and content accuracy

**Expected Results:**
- ✅ Lyrics display with word-level timing
- ✅ Text content matches imported lyrics
- ✅ Alignment quality is good (words highlight correctly)

### Test Case 5: Error Handling

#### Subtest 5a: Empty File
**Test Steps:**
1. Import `lyrics-empty.txt`

**Expected Results:**
- ❌ Import fails with error: "Lyrics file contains no valid text content"

#### Subtest 5b: Malformed JSON
**Test Steps:**
1. Import `lyrics-bad.json`

**Expected Results:**
- ❌ Import fails with error: "Invalid JSON format: [specific error]"

#### Subtest 5c: Non-existent File
**Test Steps:**
1. Manually call Tauri command with invalid path

**Expected Results:**
- ❌ Import fails with error: "Lyrics file not found: [path]"

### Test Case 6: Lyrics Removal

**Setup:**
- Complete Test Case 3 (song with user lyrics)

**Test Steps:**
1. Right-click song → "Remove Lyrics" (once UI implemented)
2. Confirm removal in dialog

**Expected Results:**
- ✅ Success message: "User lyrics removed successfully"
- ✅ Song `transcript_source` resets to `null`
- ✅ `user_lyrics_path` cleared from database
- ✅ Cached lyrics file deleted
- ✅ Song `is_analyzed` resets to `false`

### Test Case 7: LRCLIB Fallback

**Setup:**
- Song without user lyrics
- Internet connection available

**Test Steps:**
1. Analyze song with clear title/artist metadata
2. Verify LRCLIB lookup occurs

**Expected Results:**
- ✅ LRCLIB API called if metadata available
- ✅ Falls back to transcription if no LRCLIB match
- ✅ User lyrics import still available after LRCLIB

## Backend Integration Testing

### Tauri Commands Testing

**Test via Browser Dev Console (once frontend implemented):**

```javascript
// Test import command
await window.__TAURI__.tauri.invoke('import_song_lyrics', {
  fileHash: 'YOUR_SONG_HASH'
});

// Test info retrieval
await window.__TAURI__.tauri.invoke('get_song_lyrics_info', {
  fileHash: 'YOUR_SONG_HASH'
});

// Test removal
await window.__TAURI__.tauri.invoke('remove_song_lyrics', {
  fileHash: 'YOUR_SONG_HASH'
});
```

### Database State Verification

```bash
# Check song table structure
sqlite3 ~/.nightingale/songs.db ".schema songs"

# Verify user_lyrics_path field exists
sqlite3 ~/.nightingale/songs.db "PRAGMA table_info(songs);"

# Check specific song data
sqlite3 ~/.nightingale/songs.db "SELECT file_hash, title, transcript_source, user_lyrics_path, is_analyzed FROM songs WHERE title LIKE '%test%';"
```

### Cache Management Verification

```bash
# List user lyrics files in cache
find ~/.nightingale/cache -name "*_user_lyrics.txt" -ls

# Verify file contents
cat ~/.nightingale/cache/HASH_user_lyrics.txt

# Check cache cleanup after removal
# (should be empty after lyrics removal test)
```

## Known Issues & Troubleshooting

### Current Limitations

1. **Frontend UI Missing**: Lyrics import/remove currently only available via Tauri commands
2. **TypeScript Bindings**: `TranscriptSource` type needs regeneration to include "UserFile"
3. **No Visual Indicators**: UI doesn't yet show lyrics source in song list

### Prerequisites for Testing

1. **TypeScript Bindings Update Needed:**
```bash
cd app-core
cargo test  # Regenerates TypeScript bindings
```

2. **Frontend UI Implementation Required:**
- Song card dropdown menu items
- File import dialog integration
- Source indicator badges
- Error handling toasts

### Troubleshooting Common Issues

**Issue: Import command not found**
- **Cause**: Tauri command not registered
- **Solution**: Verify `lyrics.rs` module included in `src-tauri/src/lib.rs`

**Issue: Analysis doesn't use user lyrics**
- **Cause**: Analyzer not finding user lyrics file
- **Check**: Verify file exists in cache directory
- **Check**: Database `user_lyrics_path` field populated correctly

**Issue: File dialog doesn't open**
- **Cause**: Dialog plugin not initialized
- **Solution**: Verify `tauri_plugin_dialog::init()` in Tauri setup

**Issue: Python analysis fails**
- **Cause**: align.py format detection issues
- **Solution**: Check logs for Python errors, verify file encoding

### Performance Testing

**Analysis Speed Comparison:**
1. Time transcription vs alignment for same song
2. Expected: Alignment 2-5x faster than transcription
3. Monitor memory usage during analysis

**Cache Storage:**
- User lyrics files are small (typically <1KB)
- No significant storage impact expected

## Next Steps

### For Complete E2E Testing:
1. **Implement Frontend UI**: Add lyrics import/remove buttons to song cards
2. **Update TypeScript Types**: Regenerate bindings for new `TranscriptSource::UserFile`
3. **Add Visual Indicators**: Show lyrics source in song list UI
4. **Error Handling**: Implement toast notifications for user feedback

### For Production Readiness:
1. **Integration Tests**: Automated testing of full pipeline
2. **Performance Benchmarks**: Alignment vs transcription timing
3. **User Documentation**: Help text and feature guide
4. **Migration Tools**: Handle existing user setups

This testing guide provides comprehensive coverage of the lyrics injection feature. All backend functionality is implemented and testable, with frontend UI being the remaining development task.