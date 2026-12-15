/**
 * InkWell Settings Store - Svelte 5 runes
 */
import { writable, derived, get } from 'svelte/store';
import { apiRequest, apiStream } from '../api';

// ==================== Types ====================
export interface ModelInfo {
  name: string;
  size: number;
  digest: string;
  details: Record<string, unknown> | null;
  pulled: boolean;
}

export interface Settings {
  ollama_model: string;
}

// ==================== State ====================
export const settingsStore = writable<Settings>({
  ollama_model: 'gemma3:4b',
});

export const modelsStore = writable<ModelInfo[]>([]);

export const settingsLoadingStore = writable<boolean>(false);
export const modelsLoadingStore = writable<boolean>(false);
export const pullingModelStore = writable<string | null>(null);
export const pullProgressStore = writable<string>('');
export const pullErrorStore = writable<string | null>(null);

// ==================== Actions ====================
export async function loadSettings() {
  if (get(settingsLoadingStore)) return;
  settingsLoadingStore.set(true);

  try {
    const settings = await apiRequest<Settings>('/settings');
    settingsStore.set(settings);
  } catch (err) {
    console.error('Failed to load settings:', err);
  } finally {
    settingsLoadingStore.set(false);
  }
}

export async function saveSettings(settings: Partial<Settings>) {
  try {
    const updated = await apiRequest<Settings>('/settings', {
      method: 'PATCH',
      body: JSON.stringify(settings),
    });
    settingsStore.set(updated);
    return updated;
  } catch (err) {
    console.error('Failed to save settings:', err);
    throw err;
  }
}

export async function loadModels() {
  if (get(modelsLoadingStore)) return;
  modelsLoadingStore.set(true);

  try {
    const models = await apiRequest<ModelInfo[]>('/models');
    modelsStore.set(models);
  } catch (err) {
    console.error('Failed to load models:', err);
  } finally {
    modelsLoadingStore.set(false);
  }
}

export async function pullModel(modelName: string) {
  pullingModelStore.set(modelName);
  pullProgressStore.set('Starting...');
  pullErrorStore.set(null);

  try {
    await new Promise<void>((resolve, reject) => {
      apiStream(
        '/models/pull',
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ model: modelName }),
        },
        (chunk) => {
          pullProgressStore.set(chunk);
        },
        () => {
          resolve();
        },
        (err) => {
          reject(err);
        }
      );
    });

    // Refresh models list after successful pull
    await loadModels();
    // Also refresh settings in case model was auto-selected
    await loadSettings();
  } catch (err) {
    const message = err instanceof Error ? err.message : 'Failed to pull model';
    pullErrorStore.set(message);
    throw err;
  } finally {
    pullingModelStore.set(null);
    pullProgressStore.set('');
  }
}

// ==================== Derived ====================
export const currentModelStore = derived(settingsStore, ($settings) => $settings.ollama_model);

export const availableModelsStore = derived(modelsStore, ($models) =>
  $models.filter(m => m.pulled)
);

// Helper to get model display name
export function formatModelName(name: string): string {
  // Convert "gemma3:4b" -> "Gemma 3 (4B)"
  const parts = name.split(':');
  const base = parts[0];
  const tag = parts[1] || '';

  const displayBase = base
    .replace(/([a-z])([A-Z])/g, '$1 $2') // camelCase -> spaced
    .replace(/([a-z])(\d)/g, '$1 $2')    // letter+number -> spaced
    .replace(/-/g, ' ')
    .replace(/\b\w/g, c => c.toUpperCase());

  if (tag) {
    return `${displayBase} (${tag.toUpperCase()})`;
  }
  return displayBase;
}

// Helper to format model size
export function formatModelSize(bytes: number): string {
  if (bytes === 0) return 'Unknown size';
  const gb = bytes / (1024 * 1024 * 1024);
  if (gb >= 1) return `${gb.toFixed(1)} GB`;
  const mb = bytes / (1024 * 1024);
  return `${mb.toFixed(0)} MB`;
}