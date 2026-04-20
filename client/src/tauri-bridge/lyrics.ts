import { invoke } from "@tauri-apps/api/core";

export type LyricsImportResult = {
  success: boolean;
  message: string;
  lyrics_path: string | null;
};

export const importSongLyrics = async (fileHash: string): Promise<LyricsImportResult> => {
  return await invoke<LyricsImportResult>("import_song_lyrics", { fileHash });
};

export const removeSongLyrics = async (fileHash: string): Promise<LyricsImportResult> => {
  return await invoke<LyricsImportResult>("remove_song_lyrics", { fileHash });
};
