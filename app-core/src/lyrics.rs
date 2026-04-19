use std::path::{Path, PathBuf};
use std::fs;
use serde_json;

use crate::error::NightingaleError;
use crate::cache::CacheDir;

/// Copy a user lyrics file to the cache directory and return the cached path
pub fn import_lyrics_file<P: AsRef<Path>>(
    file_hash: &str,
    source_path: P,
) -> Result<PathBuf, NightingaleError> {
    let source_path = source_path.as_ref();
    
    if !source_path.exists() {
        return Err(NightingaleError::Other(
            format!("Lyrics file not found: {}", source_path.display())
        ));
    }
    
    // Validate file format
    validate_lyrics_file(source_path)?;
    
    let cache = CacheDir::new();
    let dest_path = cache.user_lyrics_path(file_hash);
    
    // Ensure the cache directory exists
    if let Some(parent) = dest_path.parent() {
        fs::create_dir_all(parent)
            .map_err(|e| NightingaleError::Other(format!("Failed to create cache directory: {e}")))?;
    }
    
    // Copy the file to cache
    fs::copy(source_path, &dest_path)
        .map_err(|e| NightingaleError::Other(format!("Failed to copy lyrics file: {e}")))?;
    
    Ok(dest_path)
}

/// Remove user lyrics file from cache
pub fn remove_lyrics_file(file_hash: &str) -> Result<(), NightingaleError> {
    let cache = CacheDir::new();
    let lyrics_path = cache.user_lyrics_path(file_hash);
    
    if lyrics_path.exists() {
        fs::remove_file(&lyrics_path)
            .map_err(|e| NightingaleError::Other(format!("Failed to remove lyrics file: {e}")))?;
    }
    
    Ok(())
}

/// Check if a user lyrics file exists in cache
pub fn has_user_lyrics_file(file_hash: &str) -> bool {
    let cache = CacheDir::new();
    cache.user_lyrics_path(file_hash).exists()
}

/// Get the path to user lyrics file in cache (if it exists)
pub fn get_user_lyrics_path(file_hash: &str) -> Option<PathBuf> {
    let cache = CacheDir::new();
    let path = cache.user_lyrics_path(file_hash);
    if path.exists() {
        Some(path)
    } else {
        None
    }
}

/// Validate that a lyrics file is in a supported format and contains valid content
fn validate_lyrics_file<P: AsRef<Path>>(path: P) -> Result<(), NightingaleError> {
    let path = path.as_ref();
    let content = fs::read_to_string(path)
        .map_err(|e| NightingaleError::Other(format!("Failed to read lyrics file: {e}")))?;
    
    if content.trim().is_empty() {
        return Err(NightingaleError::Other(
            "Lyrics file is empty or contains only whitespace".into()
        ));
    }
    
    // Try to detect format by extension
    let extension = path.extension()
        .and_then(|ext| ext.to_str())
        .unwrap_or("")
        .to_lowercase();
    
    match extension.as_str() {
        "json" => {
            // Validate JSON format
            let parsed: serde_json::Value = serde_json::from_str(&content)
                .map_err(|e| NightingaleError::Other(format!("Invalid JSON format: {e}")))?;
            
            // Check for expected structure
            if let Some(lines) = parsed.get("lines") {
                if !lines.is_array() {
                    return Err(NightingaleError::Other(
                        "JSON lyrics file must have 'lines' array".into()
                    ));
                }
                let lines_array = lines.as_array().unwrap();
                if lines_array.is_empty() {
                    return Err(NightingaleError::Other(
                        "JSON lyrics file 'lines' array is empty".into()
                    ));
                }
            } else {
                return Err(NightingaleError::Other(
                    "JSON lyrics file must have 'lines' field".into()
                ));
            }
        }
        "txt" | "" => {
            // Validate text format - ensure at least one non-empty line
            let lines: Vec<&str> = content.lines()
                .map(|line| line.trim())
                .filter(|line| !line.is_empty())
                .collect();
            
            if lines.is_empty() {
                return Err(NightingaleError::Other(
                    "Text lyrics file contains no valid content lines".into()
                ));
            }
        }
        _ => {
            return Err(NightingaleError::Other(
                format!("Unsupported lyrics file format: .{}", extension)
            ));
        }
    }
    
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use tempfile::TempDir;

    #[test]
    fn test_validate_text_lyrics() {
        let temp_dir = TempDir::new().unwrap();
        let file_path = temp_dir.path().join("test.txt");
        
        // Valid text file
        fs::write(&file_path, "Line 1\nLine 2\nLine 3").unwrap();
        assert!(validate_lyrics_file(&file_path).is_ok());
        
        // Empty file
        fs::write(&file_path, "").unwrap();
        assert!(validate_lyrics_file(&file_path).is_err());
        
        // Whitespace only
        fs::write(&file_path, "   \n\n  \t  ").unwrap();
        assert!(validate_lyrics_file(&file_path).is_err());
    }
    
    #[test]
    fn test_validate_json_lyrics() {
        let temp_dir = TempDir::new().unwrap();
        let file_path = temp_dir.path().join("test.json");
        
        // Valid JSON
        let valid_json = r#"{"lines": ["Line 1", "Line 2", "Line 3"]}"#;
        fs::write(&file_path, valid_json).unwrap();
        assert!(validate_lyrics_file(&file_path).is_ok());
        
        // Invalid JSON
        fs::write(&file_path, "{ invalid json").unwrap();
        assert!(validate_lyrics_file(&file_path).is_err());
        
        // JSON without lines
        fs::write(&file_path, r#"{"other": "field"}"#).unwrap();
        assert!(validate_lyrics_file(&file_path).is_err());
        
        // JSON with empty lines array
        fs::write(&file_path, r#"{"lines": []}"#).unwrap();
        assert!(validate_lyrics_file(&file_path).is_err());
    }
    
    #[test]
    fn test_import_and_remove_lyrics() {
        let temp_dir = TempDir::new().unwrap();
        let source_file = temp_dir.path().join("source.txt");
        fs::write(&source_file, "Test lyrics\nSecond line").unwrap();
        
        let file_hash = "test_hash_123";
        
        // Import lyrics
        let imported_path = import_lyrics_file(file_hash, &source_file).unwrap();
        assert!(imported_path.exists());
        assert!(has_user_lyrics_file(file_hash));
        
        let retrieved_path = get_user_lyrics_path(file_hash).unwrap();
        assert_eq!(imported_path, retrieved_path);
        
        // Verify content was copied correctly
        let imported_content = fs::read_to_string(&imported_path).unwrap();
        assert_eq!(imported_content, "Test lyrics\nSecond line");
        
        // Remove lyrics
        remove_lyrics_file(file_hash).unwrap();
        assert!(!has_user_lyrics_file(file_hash));
        assert!(get_user_lyrics_path(file_hash).is_none());
    }
}