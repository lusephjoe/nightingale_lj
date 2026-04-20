import { ANALYSIS_QUEUE, MENU, SONGS, SONGS_META } from "@/queries/keys";
import { useLibraryFilter } from "@/hooks/use-library-filter";
import {
  deleteSongCache,
  enqueueAll,
  enqueueOne,
  reanalyzeFull,
  reanalyzeTranscript,
} from "@/tauri-bridge/analysis";
import { importSongLyrics, removeSongLyrics } from "@/tauri-bridge/lyrics";
import { useQueryClient } from "@tanstack/react-query";
import { useMemo } from "react";
import { toast } from "sonner";

export const useAnalysis = () => {
  const queryClient = useQueryClient();
  const { artist, album, query } = useLibraryFilter();

  return useMemo(() => {
    const invalidateQueue = () => {
      queryClient.invalidateQueries({ queryKey: ANALYSIS_QUEUE });
    };

    const invalidateSongs = () => {
      queryClient.invalidateQueries({ queryKey: MENU });
      queryClient.invalidateQueries({ queryKey: SONGS });
      queryClient.invalidateQueries({ queryKey: SONGS_META });
      queryClient.invalidateQueries({ queryKey: ANALYSIS_QUEUE });
    };

    const wrap =
      <A extends unknown[]>(handler: (...args: A) => Promise<void>, invalidate: () => void) =>
      async (...args: A) => {
        try {
          await handler(...args);
          invalidate();
        } catch (error: unknown) {
          toast.error(
            `Error while running an analysis action: ${error instanceof Error ? error.message : "unknown error"}`,
          );
        }
      };

    const wrapWithResult =
      <A extends unknown[]>(
        handler: (...args: A) => Promise<{ success: boolean; message: string }>,
        invalidate: () => void,
      ) =>
      async (...args: A): Promise<{ success: boolean; message: string }> => {
        try {
          const result = await handler(...args);
          if (result.success) invalidate();
          return result;
        } catch (error: unknown) {
          const message = error instanceof Error ? error.message : "unknown error";
          toast.error(`Error: ${message}`);
          return { success: false, message };
        }
      };

    return {
      enqueueOne: wrap(enqueueOne, invalidateQueue),
      enqueueAll: wrap(() => enqueueAll({ artist, album, query }), invalidateQueue),
      deleteSongCache: wrap(deleteSongCache, invalidateSongs),
      reanalyzeTranscript: wrap(reanalyzeTranscript, invalidateSongs),
      reanalyzeFull: wrap(reanalyzeFull, invalidateSongs),
      importSongLyrics: wrapWithResult(importSongLyrics, invalidateSongs),
      removeSongLyrics: wrapWithResult(removeSongLyrics, invalidateSongs),
    };
  }, [queryClient, artist, album, query]);
};
