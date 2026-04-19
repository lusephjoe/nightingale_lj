use app_core::{import_lyrics_file, remove_lyrics_file, has_user_lyrics_file, get_user_lyrics_path, 
               TranscriptSource, load_song_by_hash, update_song_fields};
use tauri_plugin_dialog::DialogExt;

#[derive(Debug, serde::Serialize)]
pub struct LyricsImportResult {
    success: bool,
    message: String,
    lyrics_path: Option<String>,
}

#[derive(Debug, serde::Serialize)]
pub struct LyricsInfo {
    has_user_lyrics: bool,
    lyrics_path: Option<String>,
    source: Option<TranscriptSource>,
}

/// Import a user lyrics file for a song
#[tauri::command]
pub async fn import_song_lyrics(
    app_handle: tauri::AppHandle,
    file_hash: String,
) -> Result<LyricsImportResult, String> {
    // Open file dialog to select lyrics file - using blocking version for simplicity
    use std::sync::{Arc, Mutex};
    use std::sync::mpsc;
    
    let (sender, receiver) = mpsc::channel();
    let sender = Arc::new(Mutex::new(Some(sender)));
    
    app_handle
        .dialog()
        .file()
        .add_filter("Lyrics Files", &["txt", "json"])
        .add_filter("Text Files", &["txt"])
        .add_filter("JSON Files", &["json"])
        .pick_file(move |file_path| {
            if let Some(sender) = sender.lock().unwrap().take() {
                let _ = sender.send(file_path);
            }
        });
    
    let file_path = receiver.recv().map_err(|e| format!("Dialog error: {e}"))?;
    
    let Some(file_path) = file_path else {
        return Ok(LyricsImportResult {
            success: false,
            message: "No file selected".to_string(),
            lyrics_path: None,
        });
    };
    
    // Convert FilePath to PathBuf
    let file_path_buf = file_path.into_path().map_err(|e| format!("Invalid file path: {e}"))?;
    
    // Import the lyrics file
    match import_lyrics_file(&file_hash, &file_path_buf) {
        Ok(cached_path) => {
            // Update the song in the database to mark it as using user lyrics
            if let Ok(Some(mut song)) = load_song_by_hash(&file_hash) {
                song.user_lyrics_path = Some(cached_path.clone());
                song.transcript_source = Some(TranscriptSource::UserFile);
                // Reset analyzed status to trigger re-analysis with new lyrics
                song.is_analyzed = false;
                
                if let Err(e) = update_song_fields(&file_hash, &song) {
                    return Err(format!("Failed to update song in database: {e}"));
                }
            }
            
            Ok(LyricsImportResult {
                success: true,
                message: format!("Lyrics imported from {}", file_path_buf.display()),
                lyrics_path: Some(cached_path.to_string_lossy().to_string()),
            })
        }
        Err(e) => Ok(LyricsImportResult {
            success: false,
            message: format!("Failed to import lyrics: {e}"),
            lyrics_path: None,
        }),
    }
}

/// Remove user lyrics file for a song
#[tauri::command]
pub async fn remove_song_lyrics(file_hash: String) -> Result<LyricsImportResult, String> {
    match remove_lyrics_file(&file_hash) {
        Ok(()) => {
            // Update the song in the database to remove user lyrics reference
            if let Ok(Some(mut song)) = load_song_by_hash(&file_hash) {
                song.user_lyrics_path = None;
                // Reset transcript source (will be determined during next analysis)
                song.transcript_source = None;
                // Reset analyzed status to trigger re-analysis without user lyrics
                song.is_analyzed = false;
                
                if let Err(e) = update_song_fields(&file_hash, &song) {
                    return Err(format!("Failed to update song in database: {e}"));
                }
            }
            
            Ok(LyricsImportResult {
                success: true,
                message: "User lyrics removed successfully".to_string(),
                lyrics_path: None,
            })
        }
        Err(e) => Ok(LyricsImportResult {
            success: false,
            message: format!("Failed to remove lyrics: {e}"),
            lyrics_path: None,
        }),
    }
}

/// Get lyrics information for a song
#[tauri::command]
pub fn get_song_lyrics_info(file_hash: String) -> Result<LyricsInfo, String> {
    let has_user_lyrics = has_user_lyrics_file(&file_hash);
    let lyrics_path = get_user_lyrics_path(&file_hash)
        .map(|p| p.to_string_lossy().to_string());
    
    // Get transcript source from song data
    let source = load_song_by_hash(&file_hash)
        .map_err(|e| format!("Failed to load song: {e}"))?
        .and_then(|song| song.transcript_source);
    
    Ok(LyricsInfo {
        has_user_lyrics,
        lyrics_path,
        source,
    })
}