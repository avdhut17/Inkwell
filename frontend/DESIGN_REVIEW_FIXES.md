# InkWell Frontend — Design Review Fixes (Complete)

All blocking + major + minor fixes are done. Both quality gates pass clean.

---

## Blocking fixes ✅

| # | Issue | Fix |
|---|-------|-----|
| 1 | Edit/Delete modals permanently invisible | `bind:this` + `showModal()` on mount; Esc/backdrop close; removed dead props |
| 2 | Brand typography never loaded | `@font-face` for Newsreader + Karla; TTFs downloaded to `static/fonts/`; preload links in `app.html`; wired into `start.ps1` |
| 3 | Multi-paragraph entries collapse into one blob | `white-space: pre-wrap; word-wrap: break-word` on `.message-content` |
| 4 | Composer footer has no background (`bg-page/80` broken on `var()`) | `--bg-composer` token per theme + `.bg-composer` utility; replaced broken class |
| 5 | Type-check failed (11 errors) + no ESLint config | `get(store)` from `svelte/store`; `Message` type import; boolean `disabled` binding; removed `baseUrl`/`paths` from tsconfig; `src/app.d.ts` for `$app/*`; `.eslintrc.cjs` added |

## Major fixes ✅

| # | Issue | Fix |
|---|-------|-----|
| 6 | All failures silent | Error banner from `errorStore` with "Try again"; `try/catch` in `Composer.handleSubmit` |
| 7 | No loading state / false empty state | Skeleton loaders when `loadingStore` is true; takes priority over empty state |
| 8 | Pagination unreachable | "Load older entries" button when `hasMoreStore` is true |
| 9 | AI replies carry no disclosure | "Reflection from a local model. It can be wrong." under each assistant reply |
| 10 | Crisis widget overlaps Save button | Removed `fixed` positioning; now in document flow above composer |
| 11 | "Auto-save draft" was a fake checkbox | `autosaveStore` bound to checkbox; `saveDraft()` respects it; status only shows with content |
| 12 | Edit modal caret jumps on every keystroke | Removed reactive focus block; focus set once in `onMount` |
| 13 | Tiny 32px tap targets on Edit/Delete/Retry | `p-3 min-h-[44px] min-w-[44px]` with larger icons |
| 14 | Search advertised but absent | Search input bound to `searchStore`; triggers reload with query |

## Minor / Polish fixes ✅

| # | Issue | Fix |
|---|-------|-----|
| A | Theme-color meta hardcoded dark | Dynamic update in theme init script (`#1B2632` dark / `#EEE9DF` light) |
| B | Landing heading order `h1 → h3` | Feature card headings changed `h3 → h2` |
| C | `btn-primary` / `.starter-btn` hover transform snaps | Added `transition-transform transition-shadow` to transitions |
| D | GitHub link was placeholder `https://github.com` | Removed placeholder link; kept Ollama link |
| E | Crisis summary tap target too small | `text-xs → text-sm` on summary |
| F | Theme toggle `aria-pressed` semantics | `theme === 'light' → theme === 'dark'` (pressed = default/primary state) |
| G | `escapeHtml` uses `document` (SSR crash risk) | SSR-safe fallback with manual entity replacement |
| H | ThemeNav shows "Threads lately:" when empty | Label hidden when no themes |
| I | Character counter shows `/12000` but doesn't enforce | `maxlength="12000"` on textarea |

---

## Verification (all clean)

- `npx svelte-check --tsconfig ./tsconfig.json` → **0 errors, 0 warnings**
- `npm run lint` → **0 errors, 0 warnings**
- `npm run build` → **successful**
- Built CSS confirms: `@font-face`, `Newsreader`, `Karla`, `bg-composer`, `pre-wrap`, `min-h-[44px]`, `min-w-[44px]` all present