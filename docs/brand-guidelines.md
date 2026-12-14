# InkWell Brand Guidelines

## Brand Identity

**Name:** InkWell
**Tagline:** A quiet place for your thoughts.
**Mission:** Private, local-first journaling companion. You write; a local model reflects back what it heard and asks one gentle question.

---

## Logo System

### Primary Logo (Symbol + Wordmark)
- **File:** `inkwell-primary.svg` / `inkwell-primary-dark.svg`
- **Usage:** Default for all applications
- **Clear space:** Minimum 24px on all sides
- **Minimum width:** 200px (digital), 1.5" (print)

### Symbol Only
- **File:** `inkwell-symbol.svg` / `inkwell-symbol-dark.svg`
- **Usage:** App icons, favicons, tight spaces, social avatars
- **Minimum size:** 32px (digital), 0.5" (print)

### Wordmark Only
- **File:** `inkwell-wordmark.svg` / `inkwell-wordmark-dark.svg`
- **Usage:** When symbol is already present nearby, letterheads
- **Minimum width:** 160px (digital), 1.25" (print)

### Favicon
- **File:** `favicon.svg` / `favicon-dark.svg` (32×32)
- **Apple Touch Icon:** `apple-touch-icon.svg` (180×180)

---

## Color Palette

### Core Brand Colors

| Name | Light Mode | Dark Mode | Usage |
|------|------------|-----------|-------|
| **Ink** | `#0F0D0E` | — | Primary text, dark backgrounds |
| **Ink Soft** | `#1A1618` | — | Elevated surfaces |
| **Paper** | `#F5EFE8` | — | Light backgrounds |
| **Paper Dark** | `#E8DFD4` | — | Elevated light surfaces |
| **Parchment** | `#DCCBA8` | — | Subtle accents, scrollbars |
| **Graphite** | `#4A4440` | `#7D746D` | Secondary text |
| **Verdigris** | `#3D7A6B` | `#73C9B0` | **Primary accent** — CTAs, links, highlights |
| **Verdigris Bright** | — | `#73C9B0` | Hover states, dark mode accent |
| **Sepia** | `#C49A6C` | `#E8B88A` | Warm accent — secondary actions |
| **Blood Ink** | `#A63D2D` | `#D06050` | Crisis, destructive actions |

### Semantic Color Mapping

```css
/* Light mode */
--bg-page: var(--paper);
--bg-page-elevated: var(--paper-dark);
--text-primary: var(--ink);
--text-secondary: var(--graphite);
--accent-primary: var(--verdigris);
--accent-warm: var(--sepia);
--accent-crisis: var(--blood-ink);

/* Dark mode */
--bg-page: var(--ink);
--bg-page-elevated: var(--ink-soft);
--text-primary: var(--paper);
--text-secondary: var(--graphite-light);
--accent-primary: var(--verdigris-bright);
--accent-warm: var(--sepia-bright);
--accent-crisis: var(--blood-ink);
```

---

## Typography

### Display / Journal Text: Newsreader (Serif)
- **Weights:** Light (300), Regular (400), Medium (500), SemiBold (600), Bold (700)
- **Usage:** Headlines, journal entries, AI replies, body text
- **Variable font:** `Newsreader-VariableFont_opsz,wght.woff2`
- **Fallback:** Georgia, Times New Roman, serif

### UI / Interface: Karla (Sans)
- **Weights:** Regular (400), Medium (500), SemiBold (600), Bold (700)
- **Usage:** Buttons, labels, navigation, metadata, forms
- **Variable font:** `Karla-VariableFont_wght.woff2`
- **Fallback:** -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif

### Type Scale (Modular Scale 1.25)

| Size | Clamp | Line Height | Usage |
|------|-------|-------------|-------|
| 6xl | 3.815rem | 1.15 | Hero headlines |
| 5xl | 3.052rem | 1.15 | Page titles |
| 4xl | 2.441rem | 1.15 | Section headers |
| 3xl | 1.953rem | 1.375 | Card titles |
| 2xl | 1.563rem | 1.375 | Subheaders |
| xl | 1.25rem | 1.75 | Large body |
| lg | 1.125rem | 1.75 | Body text |
| base | 1rem | 1.6 | Default body |
| sm | 0.875rem | 1.6 | Small text |
| xs | 0.75rem | 1.6 | Labels, captions |

---

## Iconography

**Style:** Monoline / Minimalist
- **Stroke width:** 2px (consistent)
- **Corner radius:** 4px (rounded)
- **Grid:** 24×24 with 2px padding
- **Color:** Current text color (inherits)

### Key Icons
- **Nib** — Brand mark, journaling
- **Moon/Sun** — Theme toggle
- **Arrow down/up** — Load more, expand
- **Edit** — Pencil (monoline)
- **Delete** — Trash (monoline)
- **Retry** — Circular arrow
- **Save** — Pen with line
- **Crisis** — Triangle alert
- **Search** — Magnifying glass
- **Menu** — Hamburger
- **Close** — X mark

---

## Spacing System

**Base unit:** 4px (0.25rem)

| Token | Value | Usage |
|-------|-------|-------|
| space-1 | 4px | Micro gaps |
| space-2 | 8px | Tight gaps |
| space-3 | 12px | Small gaps |
| space-4 | 16px | Default gaps |
| space-5 | 20px | Medium gaps |
| space-6 | 24px | Large gaps |
| space-8 | 32px | Section gaps |
| space-10 | 40px | Large sections |
| space-12 | 48px | Page sections |
| space-16 | 64px | Hero sections |

---

## Border Radius

| Token | Value | Usage |
|-------|-------|-------|
| radius-sm | 4px | Chips, badges |
| radius-md | 8px | Inputs, buttons |
| radius-lg | 12px | Cards, modals |
| radius-xl | 16px | Large cards |
| radius-2xl | 24px | Floating panels |
| radius-full | 9999px | Pills, avatars |

---

## Shadows (Paper Layers)

```css
--shadow-page: 0 1px 3px rgba(15,13,14,0.08), 0 1px 2px rgba(15,13,14,0.06);
--shadow-page-hover: 0 4px 12px rgba(15,13,14,0.12), 0 2px 4px rgba(15,13,14,0.08);
--shadow-float: 0 10px 40px rgba(15,13,14,0.15), 0 4px 16px rgba(15,13,14,0.1);
```

**Usage:**
- `shadow-page` — Default cards
- `shadow-page-hover` — Interactive cards on hover
- `shadow-float` — Modals, dropdowns, floating panels

---

## Animation

### Principles
- **One orchestrated moment** — Page-load sequence only
- **Respect `prefers-reduced-motion`** — Disable all non-essential animation
- **Duration:** 120ms (fast), 200ms (base), 350ms (slow)
- **Easing:** `cubic-bezier(0.4, 0, 0.2, 1)` (ease-out)

### Key Animations

| Name | Duration | Usage |
|------|----------|-------|
| `page-turn-in` | 450ms | Entry items, modals, dialogs |
| `ink-appear` | 300ms | Toast, skeleton resolution |
| `margin-note` | 300ms | Sidebar, theme pills |
| `blink-caret` | 1s infinite | Streaming AI token |
| `shimmer` | 1.5s infinite | Loading skeletons |

### Stagger Delays
- 1st item: 50ms
- 2nd item: 100ms
- 3rd item: 150ms
- 4th item: 200ms
- 5th item: 250ms
- 6th item: 300ms

---

## Components

### Buttons

#### Primary (Fountain Pen)
```css
background: var(--accent-primary);
color: var(--ink);
border: 2px solid transparent;
font-weight: 600;
padding: 12px 24px;
border-radius: 12px;
```
- Hover: Darker accent, translateY(-1px), shadow
- Active: translateY(0)
- Disabled: opacity 0.4

#### Secondary (Paper)
```css
background: transparent;
color: var(--text-primary);
border: 1px solid var(--border-subtle);
font-weight: 500;
padding: 12px 24px;
border-radius: 12px;
```
- Hover: Elevated background, accent border

#### Ghost (Marginalia)
```css
background: transparent;
color: var(--text-secondary);
border: 1px solid transparent;
font-weight: 500;
padding: 8px 16px;
border-radius: 8px;
```
- Hover: Elevated background, primary text

#### Danger (Blood Ink)
```css
background: var(--accent-crisis);
color: var(--paper);
border: 2px solid transparent;
font-weight: 600;
padding: 12px 24px;
border-radius: 12px;
```

### Input Fields (Paper)
```css
background: var(--bg-page-elevated);
border: 1px solid var(--border-subtle);
border-radius: 12px;
padding: 12px 16px;
font-family: var(--font-display);
font-size: 1rem;
line-height: 1.75;
```
- Focus: Accent border + 3px accent ring (15% opacity)

### Cards (Paper Layers)
```css
/* Default */
.paper-layer { background: var(--bg-surface); backdrop-filter: blur(8px); border: 1px solid var(--border-subtle); }

/* Elevated */
.paper-layer-elevated { background: var(--bg-page-elevated); box-shadow: var(--shadow-page); }

/* Floating */
.paper-layer-float { background: var(--bg-page-elevated); box-shadow: var(--shadow-float); }
```

### Journal Entries
- **User message:** `message-user` — Ink surface, bottom-right radius small
- **AI reply:** `message-assistant` — Verdigris tint, bottom-left radius small
- **Reply container:** Marginalia style — italic, left border accent

---

## Voice & Tone

### Principles
- **Quiet** — No exclamation marks, no hype
- **Literary** — Thoughtful word choice, metaphors from writing/ink/paper
- **Non-optimizing** — Not a productivity tool
- **Gentle** — One question, no advice unless asked
- **Honest** — "A companion, not a therapist. It can be wrong."

### Copy Examples

| Context | Do | Don't |
|---------|-----|-------|
| Empty state | "First page." | "Get started now!" |
| Save button | "Save" | "Submit entry ✨" |
| Retry | "Ask for a reply" | "Regenerate with AI" |
| Error | "Failed to load entries" | "Oops! Something went wrong 😅" |
| Crisis | "If you're in crisis, please reach out: KIRAN 1800-599-0019" | "You matter! Call 1800-599-0019 now!" |
| Theme pill | "Work (3)" | "💼 Work × 3" |

---

## Accessibility

- **Contrast:** WCAG AA minimum (4.5:1 text, 3:1 UI)
- **Focus:** Visible 2px accent ring, 2px offset
- **Motion:** `prefers-reduced-motion` disables all non-essential animation
- **Color:** Not sole information carrier (icons + text)
- **Semantic HTML:** Proper heading hierarchy, landmarks
- **ARIA:** Labels on icon buttons, live regions for toasts

---

## Logo Usage Rules

### Do
- Use primary logo on light backgrounds
- Use dark mode logo on dark backgrounds
- Maintain clear space (24px minimum)
- Use symbol-only at small sizes (< 100px)

### Don't
- Don't stretch, rotate, or recolor
- Don't place on busy backgrounds without clear space
- Don't use symbol without wordmark at large sizes
- Don't add drop shadows, glows, or effects
- Don't use the old nib.svg directly (use the new logo system)

---

## File Locations

```
/frontend/static/logos/
├── inkwell-primary.svg          # Primary (light)
├── inkwell-primary-dark.svg     # Primary (dark)
├── inkwell-symbol.svg           # Symbol only (light)
├── inkwell-symbol-dark.svg      # Symbol only (dark)
├── inkwell-wordmark.svg         # Wordmark only (light)
├── inkwell-wordmark-dark.svg    # Wordmark only (dark)
├── favicon.svg                  # 32×32 favicon (light)
├── favicon-dark.svg             # 32×32 favicon (dark)
├── apple-touch-icon.svg         # 180×180 iOS
└── nib.svg                      # Legacy (deprecated)

/backend/app/static/logos/       # Mirror for SSR templates
```

---

## Implementation Notes

### CSS Custom Properties (in app.css)
All colors, spacing, typography, shadows, and radii are defined as CSS custom properties for easy theming and dark mode support.

### Tailwind Config (tailwind.config.js)
Extended with InkWell design tokens for utility-first styling.

### Svelte Components
Components use the design tokens directly via CSS custom properties for maximum flexibility.

---

*Last updated: December 2026*
*Version: 1.0*