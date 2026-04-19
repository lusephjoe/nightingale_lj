# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Nightingale is a karaoke application built with Tauri that transforms songs from your music library into karaoke tracks using AI. It separates vocals from instrumentals, transcribes lyrics with timestamps, and provides real-time pitch scoring during playback.

## Architecture

The project uses a multi-layer architecture:

1. **Tauri Desktop App** (`client/`) - React frontend with Rust backend
2. **Core Library** (`app-core/`) - Shared Rust business logic for song processing, caching, and library management  
3. **Python Analyzer** (`app-core/analyzer/`) - ML pipeline for stem separation and transcription using UVR/Demucs and WhisperX
4. **Build Tool** (`xtask/`) - Custom build commands that wrap Tauri

### Key Components

- **Library Management**: SQLite database for song metadata, filesystem scanning, and caching system using blake3 hashes
- **Analysis Pipeline**: Persistent Python server that processes audio files through stem separation → lyrics fetching → transcription → word-level alignment
- **Playback Engine**: Real-time audio playback with synchronized lyrics, pitch detection, key/tempo shifting, and scoring
- **Media Server**: HTTP server for serving processed audio and video files to the frontend

## Development Commands

### Build and Run
```bash
# Development (with hot reload)
cargo desktop dev

# Release build
cargo desktop build
```

### Frontend Development (client/)
```bash
# Install dependencies
pnpm install

# Development server
pnpm dev

# Build
pnpm build

# Linting and formatting
pnpm run lint
pnpm run lint:fix
pnpm run format
pnpm run format:check
```

### Code Quality
- **Linting**: Uses oxlint for TypeScript/JavaScript
- **Formatting**: Uses oxfmt for code formatting
- **Pre-commit**: Husky hooks run linting and formatting on staged files

## Project Structure

- `app-core/` - Core Rust library with business logic
  - `src/` - Rust modules for analysis, caching, library management, playback
  - `analyzer/` - Python ML pipeline scripts
- `client/` - Tauri desktop application
  - `src/` - React frontend with TypeScript
  - `src-tauri/` - Tauri Rust backend that uses app-core
- `xtask/` - Build tool that wraps pnpm/Tauri commands
- `site/` - Marketing website and documentation

## Key Technologies

- **Rust**: Core business logic, Tauri backend, SQLite integration
- **React**: Frontend UI with TypeScript, Jotai for state management
- **Python**: ML pipeline with PyTorch, WhisperX, UVR/Demucs models
- **Tauri**: Cross-platform desktop app framework
- **SQLite**: Song library and metadata storage
- **WebGL**: Real-time audio visualizations and background effects

## Testing

Run tests from the appropriate directory:
```bash
# Rust tests (run from project root)
cargo test

# Frontend tests (if available)
cd client && pnpm test
```

**Note**: Tests primarily validate TypeScript bindings generation for Tauri commands. The codebase uses `lofty = "0.22"` for audio metadata parsing - avoid upgrading to 0.23+ as those versions are yanked and have compatibility issues.

## Environment Setup

The application automatically downloads and configures its Python environment and ML models during first setup. For development with video backgrounds, create a `.env` file in the project root with:

```
PIXABAY_API_KEY=your_key_here
```