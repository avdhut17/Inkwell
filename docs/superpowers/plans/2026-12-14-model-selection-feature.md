# Model Selection Feature Implementation Plan

## Overview
Allow users to select and switch Ollama models from the UI, with persistence in the database and visual indication of pulled vs available models.

## Backend Changes

### 1. Database: Add Setting Model
- New `Setting` table in `app/models.py` for key-value preferences
- Fields: `key` (str, primary), `value` (str), `updated_at` (datetime)
- Migration via SQLModel (auto-create on startup)

### 2. Config: Dynamic Model Resolution
- Update `get_settings()` to read active model from database
- Fallback to env var `OLLAMA_MODEL` if not set in DB
- Cache with TTL or invalidate on settings change

### 3. AI Client: Model Override Support
- Modify `OllamaClient` to accept optional `model` parameter
- Update `health_check()`, `pull_model()`, `stream_reply()` to use override
- Singleton pattern: recreate client when model changes

### 4. New API Endpoints (`app/main.py`)
```
GET    /api/models           # List all Ollama models with pulled status
GET    /api/settings         # Get current user settings
PATCH  /api/settings         # Update settings (model, temperature, etc.)
POST   /api/models/pull      # Pull a model with SSE progress
```

### 5. Models Pull Endpoint
- Stream progress via SSE using existing `pull_model()` generator
- Return `{"status": "pulled", "model": "..."}` on completion

## Frontend Changes

### 1. Settings Store (`src/lib/stores/settings.ts`)
- `settingsStore` - writable store for current settings
- `modelsStore` - writable store for available models list
- `loadSettings()`, `saveSettings()`, `loadModels()`, `pullModel()` actions

### 2. Settings Modal Component (`src/lib/components/SettingsModal.svelte`)
- Triggered by gear icon in journal header
- Tabs: Models, General (future: temperature, max tokens)
- Model selector with:
  - Current model badge
  - Dropdown of all models
  - Pulled/available status badges
  - Pull button for unpulled models
  - Loading/spinner during pull

### 3. Journal Page Integration
- Add gear icon button in header (next to theme toggle)
- Import and use SettingsModal
- Wire up store subscriptions

### 4. Composer: Use Dynamic Model
- Ensure streaming uses current model from settings
- Backend already handles this via OllamaClient

## Database Migration
- SQLModel `create_all()` will auto-create Setting table
- No manual migration needed

## Testing Checklist
- [ ] Settings modal opens/closes
- [ ] Model list loads with pulled status
- [ ] Switching model persists after refresh
- [ ] Pulling model shows progress and updates status
- [ ] AI replies use selected model
- [ ] Health check reflects current model