---
name: dashjump-brand
description: dashJump.gg brand identity and design system. Apply these guidelines for any frontend visual work, component styling, or UI design decisions.
---

# dashJump.gg Brand Identity

> Source of truth for all visual design decisions. Every value traces back to `private/brand/brand-preview-options.html` (Step 1 locked panel) or `private/brand/stitch/design.md`. Values marked **[NEW DECISION -- user confirm]** are newly specified here and have not been reviewed.

---

## Brand Concept: "Iron Precision"

dashJump.gg is a professional-grade analytics platform for Deadlock esports coaches -- not a consumer gaming app. The visual language is **Iron Precision**: dark, data-dense, deliberately un-decorative. Think analyst workstation during VOD review, not a highlight reel or product marketing page.

**Brand feelings:** Credible, Precise, Distinctive.

---

## Voice & Tone

**Primary audience:** Deadlock coaches in or before a film review session. They need a specific analytical insight within 60 seconds.

**Principles:**
- Concise and technical. Coach-first language: "lane pressure," "objective control," "guardian HP," not "player positions near towers."
- Numbers over adjectives. "63% lane priority, 18:00 push" over "strong mid advantage."
- No filler copy. Every label earns its place. Tooltips explain; they do not sell.
- Serious but not corporate. Write like a coach talking to a coach, not a SaaS landing page.
- Game-phase awareness in copy: laning-phase stats are labeled differently from mid-game and late-game. Use Deadlock terminology (Guardians, Walkers, Patrons -- not "tier 1/2/3 towers").

**Avoid:** decorative exclamation points, loading copy like "Hang tight!", vague success messages like "Done!". Prefer "Match 49812743 loaded" over "Your match is ready."

---

## Design Principles

- **Data-dense but clean** -- every pixel earns its place; no decorative chrome
- **Story-first visualizations** -- tell a story with data, don't just display it
- **Game-phase aware** -- layouts and highlights shift by phase (laning / mid / late)
- **Dark mode primary** -- light mode is user-selectable, not an afterthought
- **Colorblind accessible** -- critical for data viz; never rely on color alone

---

## Tech Stack

- React + TypeScript (strict mode)
- Tailwind CSS v4 with utility classes -- no arbitrary CSS values except for brand tokens pre-defined as CSS custom properties
- shadcn/ui as component foundation
- Recharts for all chart and visualization primitives
- Lucide React for icons

---

## 1. Theme Architecture

### Theme switching

- `data-theme="dark"` or `data-theme="light"` on the `<html>` element controls the active theme.
- Initial value: read `prefers-color-scheme` media query before any user preference is set. Store user selection in `localStorage` key `dj-theme`.
- All brand tokens are CSS custom properties on `[data-theme="dark"]` and `[data-theme="light"]` selectors. Never hard-code hex in component files -- always reference `var(--dj-*)`.
- Token namespace: `--dj-*` (implemented in Step 4). Until Step 4 lands, generated code may use the shorthand names from this doc; a find-replace migration will namespace them.

### `prefers-reduced-motion`

All transitions and animations must have a static fallback:

```css
@media (prefers-reduced-motion: reduce) {
  * { transition: none !important; animation: none !important; }
}
```

Gradient-shift animations on Lane Cards must show a static snapshot when this preference is active.

---

## 2. Surface Stack

Four background levels per mode. Depth is created through surface levels, not drop shadows alone. Cards float above the page canvas without needing borders (borders are additive for additional separation, not load-bearing).

Source: `private/brand/stitch/design.md` (dark surfaces) + `private/brand/brand-preview-options.html` Option 2 light tokens.

### Dark mode

| Token | CSS var | Hex | Role |
|-------|---------|-----|------|
| `surface-base` | `--dj-surface-base` | `#0C0C10` | Page canvas -- darkest layer |
| `surface-1` | `--dj-surface-1` | `#13131A` | Default card and panel surface |
| `surface-2` | `--dj-surface-2` | `#1A1A24` | Elevated elements, dropdown backgrounds |
| `surface-overlay` | `--dj-surface-overlay` | `#21212C` | Modal backgrounds, tooltip fill |

### Light mode

| Token | CSS var | Hex | Role |
|-------|---------|-----|------|
| `surface-base` | `--dj-surface-base` | `#F0F2F6` | Page canvas -- lightest layer |
| `surface-1` | `--dj-surface-1` | `#FFFFFF` | Default card and panel surface |
| `surface-2` | `--dj-surface-2` | `#E8ECF4` | Elevated elements, dropdown backgrounds |
| `surface-overlay` | `--dj-surface-overlay` | `#DDE2EE` | Modal backgrounds |

### Borders

| Token | CSS var | Value | Role |
|-------|---------|-------|------|
| `border-subtle` | `--dj-border-subtle` | `rgba(255,255,255,0.09)` dark / `rgba(0,0,0,0.08)` light | Default card outline, panel dividers |
| `border-emphasis` | `--dj-border-emphasis` | `rgba(255,255,255,0.18)` dark / `rgba(0,0,0,0.16)` light | Interactive element borders on hover |

Source: `design.md` for dark values; light values are **[NEW DECISION -- user confirm]**.

### Text

Source: `design.md`.

| Token | CSS var | Dark value | Role |
|-------|---------|-----------|------|
| `text-primary` | `--dj-text-primary` | `#FFFFFF` | Headings, player names, key stats |
| `text-muted` | `--dj-text-muted` | `rgba(255,255,255,0.45)` | Secondary labels, metadata, timestamps |
| `text-dim` | `--dj-text-dim` | `rgba(255,255,255,0.25)` | Tertiary text, disabled states |
| `text-dead` | `--dj-text-dead` | `rgba(255,255,255,0.28)` | Player name when player is dead in match |

Light mode text (source: `brand-preview-options.html` Option 2 light):

| Token | CSS var | Light value | Role |
|-------|---------|------------|------|
| `text-primary` | `--dj-text-primary` | `#141828` | Headings |
| `text-muted` | `--dj-text-muted` | `rgba(20,24,40,0.55)` | Secondary labels |
| `text-dim` | `--dj-text-dim` | `rgba(20,24,40,0.35)` | Tertiary text |

---

## 3. Brand Palette

Source: `private/brand/brand-preview-options.html` locked decisions panel + `private/brand/stitch/design.md`.

### Primary: Storm Blue

`#3A6490` -- confirmed in Step 1 locked panel. Used for interactive elements, selected states, active nav, CTAs, links, and primary buttons.

Rationale: professional software feel; dark gunmetal blue; contrast with team Sapphire comes from lightness value, not hue (avoiding clash at a glance). Distinct from every major esports analytics competitor.

**Interactive states -- confirmed Set B (2026-04-14)**

| State | Value |
|-------|-------|
| Default | `#3A6490` |
| Hover | `#4D7DB5` |
| Active (pressed) | `#2A4F7A` |
| Focus ring color | `#6399C5` |
| Disabled | `#3A6490` at `opacity: 0.4` |

### Secondary: Muted Sage

`#3D7A5A` -- confirmed in Step 1 locked panel. Used for secondary actions, success states, positive data signals, improvements.

Rationale: a desaturated green that doubles as the semantic success color. One intentional overlap simplifies the system. Low saturation prevents it from reading as "Lane Green" (`#22C55E`).

Interactive shades: **[NEW DECISION -- user confirm]** -- follow the same relative shift pattern as primary (lighter for hover, darker for active). Exact values TBD at Step 4.

### Tertiary: Deep Plum

`#362960` -- confirmed in Step 1 locked panel (palette PB selected). Locked as sole tertiary (2026-04-14). Used for accent backgrounds, badges, tag backgrounds, premium callout containers.

Deep Plum replaces the original plan's Gold `~#D4A839`. Gold was ruled out -- Deep Plum provides sufficient premium signal without adding a warm yellow that competes with team Amber in match analysis contexts.

---

## 4. Team Colors

Fixed, contextual data colors. Not brand accent colors. Appear in match analysis contexts only.

Source: `design.md`.

| Token | CSS var | Hex | Name | Role |
|-------|---------|-----|------|------|
| `team-amber` | `--dj-team-amber` | `#F59E0B` | Amber | Team 0 -- all team UI |
| `team-sapphire` | `--dj-team-sapphire` | `#1E4A7A` | Sapphire | Team 1 -- all team UI |

**Usage rules:**
- Apply team colors only in contexts that are explicitly team-assigned: player cards, lane pressure, objective markers, score bars, guardian HP bars.
- Never use `--dj-team-amber` or `--dj-team-sapphire` as general UI accents, hover colors, or decorative elements.
- Team color tokens are the same across dark and light modes -- they are game-data colors, not surface colors.
- A dead player's avatar uses `opacity: 0.3` + `filter: grayscale(100%)`, not a tinted team color.

### Team Side Display Names

Deadlock's two sides have canonical display names used in match headers, scoreboards, and the Team Display HUD. The color token names (Amber / Sapphire) remain unchanged -- these are the display labels only.

| Side | Display name | Color token |
|------|-------------|-------------|
| Team 0 | **Hidden King** | `--dj-team-amber` (#F59E0B) |
| Team 1 | **Archmother** | `--dj-team-sapphire` (#1E4A7A) |

Source: in-game end-of-match scoreboard (Screenshot 185155, 2026-04-13).

Use "Hidden King" / "Archmother" in: match header team name blocks, scoreboard section headers, Team Display HUD team labels, and any copy that references a specific side by name. Use "Amber" / "Sapphire" only in technical contexts (color token references, CSS variable names, code comments).

---

## 5. Lane Colors

Match analysis contexts only. Never used as brand or UI accents.

Source: `brand-preview-options.html` Section 04 (locked). Three lanes, matching in-game minimap naming.

| Token | CSS var | Hex | Name | Notes |
|-------|---------|-----|------|-------|
| `lane-yellow` | `--dj-lane-yellow` | `#EAB308` | Yellow lane | Tailwind yellow-500 |
| `lane-blue` | `--dj-lane-blue` | `#3B82F6` | Blue lane | Tailwind blue-500 |
| `lane-green` | `--dj-lane-green` | `#22C55E` | Green lane | Tailwind green-500 |

**Note:** `--dj-lane-blue` (#3B82F6) and `--dj-team-sapphire` (#1E4A7A) are both blue-family but distinct. Lane blue is the brighter Tailwind hue for minimap/lane association; team sapphire is the deeper brand shade for Archmother team UI. Always use the token that matches the semantic context (lane vs team) rather than picking the hex that looks right.

---

## 6. Semantic Colors

Four semantic states. Success intentionally shares the hue of the secondary brand color.

Source: `design.md` for error (`#EF4444`). Other values are **[NEW DECISION -- user confirm]**.

| Semantic | Token | CSS var | Dark hex | Light hex | Note |
|----------|-------|---------|---------|----------|------|
| Success | `color-success` | `--dj-success` | `#3D7A5A` | `#2D6048` | Same hue as Secondary; intentional |
| Warning | `color-warning` | `--dj-warning` | `#D97706` | `#B45309` | Amber-orange, NOT team Amber |
| Error | `color-error` | `--dj-error` | `#EF4444` | `#DC2626` | Source: `design.md` Contested state |
| Info | `color-info` | `--dj-info` | `#6399C5` | `#3A6490` | Muted; lighter than team Sapphire |

**Warning vs team Amber conflict:** Warning uses `#D97706` (more orange) vs team Amber `#F59E0B` (more golden). They are distinguishable by hue and value, but in contexts where both appear on the same card, a secondary differentiation signal (icon, label, or border) is required -- color alone is insufficient for colorblind users. Document the per-component pattern at Step 4.

Semantic background tints -- **[NEW DECISION -- user confirm]**: use the semantic foreground color at `opacity: 0.12` over the current surface to create a tinted container for notifications and inline alerts.

---

## 7. Data Visualization Palette

12 colors for Recharts-based charts: Sankey diagrams, timelines, bar charts, line charts.

No data viz palette was specified in `design.md` or `brand-preview-options.html`. This palette was newly specified in Step 2 and accepted as the starting point for Step 3 (2026-04-14). May be refined after visual review in brand-preview.html.

Requirements: no red/green-only pairs for critical distinctions; deuteranopia and protanopia safe; distinct from team and semantic colors; work on both dark and light surfaces.

| Index | Token | CSS var | Hex | Notes |
|-------|-------|---------|-----|-------|
| 1 | `viz-1` | `--dj-viz-1` | `#3A6490` | Storm Blue -- primary brand; safe anchor |
| 2 | `viz-2` | `--dj-viz-2` | `#E8A838` | Warm amber-gold -- warm contrast to blue |
| 3 | `viz-3` | `--dj-viz-3` | `#3D7A5A` | Muted sage -- use for success-adjacent series |
| 4 | `viz-4` | `--dj-viz-4` | `#9B6CB0` | Muted violet -- distinct hue; avoids red channel |
| 5 | `viz-5` | `--dj-viz-5` | `#5FAAB8` | Teal -- between blue and green in colorblind-safe space |
| 6 | `viz-6` | `--dj-viz-6` | `#D4824A` | Burnt orange -- warm; distinct from amber at #2 |
| 7 | `viz-7` | `--dj-viz-7` | `#7890B0` | Slate blue -- desaturated; use for secondary series |
| 8 | `viz-8` | `--dj-viz-8` | `#B8C050` | Yellow-green -- avoid as sole differentiator in red-adjacent pairs |
| 9 | `viz-9` | `--dj-viz-9` | `#6A5A9A` | Deep purple -- dark; verify contrast on light mode |
| 10 | `viz-10` | `--dj-viz-10` | `#C8906A` | Salmon -- warm neutral; use with shape fallback |
| 11 | `viz-11` | `--dj-viz-11` | `#4A9478` | Deeper teal-green -- distinct from viz-3 in hue and value |
| 12 | `viz-12` | `--dj-viz-12` | `#A09870` | Tan -- neutral anchor for "other / remainder" series |

**Colorblind notes:**
- Deuteranopia: pairs viz-1+viz-3 and viz-3+viz-5 are risky side-by-side -- separate with shape or label marker.
- Protanopia: pair viz-6+viz-10 (both warm) -- always add a pattern or label when used in the same chart.
- Chart legend labels are required -- never rely on color alone.

---

## 8. Typography

Source: `private/brand/brand-preview-options.html` locked panel + `private/brand/stitch/design.md`.

Three font roles with strict assignment. Never mix roles.

### Font loading

```html
<link href="https://fonts.googleapis.com/css2?family=Exo+2:wght@600;700;800&family=DM+Sans:wght@400;500&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
```

### Display -- Exo 2

Geometric, condensed, technical. The visual identity anchor.

| Property | Value |
|----------|-------|
| Family | `'Exo 2', sans-serif` |
| Weights | 800 (primary display), 700 (secondary display), 600 (section headers) |
| Letter-spacing | `-0.01em` to `-0.02em` (tight) |
| Use | Page headings, lane names, VS dividers, team labels, prominent stat callouts, match header bar, brand mark |
| Avoid | Body copy, tooltips, table cells |

### Body / UI -- DM Sans

Humanist sans-serif. High legibility at small sizes.

| Property | Value |
|----------|-------|
| Family | `'DM Sans', sans-serif` |
| Weights | 400 (regular), 500 (medium) |
| Body text | 14px, `line-height: 1.6` |
| Use | Player names, descriptions, UI labels, tooltips, match result text, navigation |
| Weight rule | 500 for interactive labels and names; 400 for supporting text |

Note: the original plan spec'd "Source Sans 3" as Pairing C's body font. The Step 1 locked decision and `design.md` both use DM Sans. DM Sans is canonical.

### Data / Mono -- JetBrains Mono

Monospace for numerical alignment and data density.

| Property | Value |
|----------|-------|
| Family | `'JetBrains Mono', monospace` |
| Weights | 400 (inline data), 500 (emphasized stats) |
| Letter-spacing | `0.02em` (slightly open) |
| Use | Soul counts, HP values, percentages, timestamps, match IDs, badges, tags, table number cells |
| Size range | 9px--12px for inline badges; 13px--15px for prominent stats |
| Weight rule | 500 for numbers that stand out (net worth, kill counts, key percentages) |

### Modular type scale

1.25 ratio (major third). CSS var names use `--dj-text-*` namespace.

| Step | Size | CSS var | Tailwind approx | Typical use |
|------|------|---------|----------------|-------------|
| xs | 10px | `--dj-text-xs` | `text-[10px]` | Badges, tags, roaming labels |
| sm | 12px | `--dj-text-sm` | `text-xs` | Metadata, timestamps, tertiary labels |
| base | 14px | `--dj-text-base` | `text-sm` | Body copy, UI labels, tooltip text |
| md | 16px | `--dj-text-md` | `text-base` | Subheadings, player names in large contexts |
| lg | 20px | `--dj-text-lg` | `text-xl` | Card titles, section headers (Exo 2 600) |
| xl | 24px | `--dj-text-xl` | `text-2xl` | Match header, major stat callouts (Exo 2 700) |
| 2xl | 32px | `--dj-text-2xl` | `text-3xl` | Prominent display numbers (Exo 2 800) |

Scale derivation: 10 × 1.25 = 12.5 (rounded to 12), × 1.25 = 16, × 1.25 = 20, × 1.25 = 25 (rounded to 24), × 1.25 = 30 (rounded to 32). The 14px base is inserted between 12 and 16 as a reading-optimized body size -- standard practice.

---

## 9. Spacing

4px base unit. Scale is multiplicative.

Source: `design.md` spacing reference for xs through 2xl. `space-3xl` is **[NEW DECISION -- user confirm]**.

| Token | CSS var | Value | Tailwind | Use |
|-------|---------|-------|---------|-----|
| `space-xs` | `--dj-space-xs` | 4px | `p-1` / `gap-1` | Inline padding, small gaps, badge padding |
| `space-sm` | `--dj-space-sm` | 8px | `p-2` / `gap-2` | Gap between tightly related elements |
| `space-md` | `--dj-space-md` | 12px | `p-3` / `gap-3` | Default inner card padding |
| `space-lg` | `--dj-space-lg` | 16px | `p-4` / `gap-4` | Section padding, card outer spacing |
| `space-xl` | `--dj-space-xl` | 24px | `p-6` / `gap-6` | Inter-section spacing |
| `space-2xl` | `--dj-space-2xl` | 40px | `p-10` / `gap-10` | Page-level margins |
| `space-3xl` | `--dj-space-3xl` | 64px | `p-16` / `gap-16` | Section gaps on full-page layouts |

---

## 10. Layout Breakpoints

Tailwind defaults -- no custom values needed.

| Token | Width | Use |
|-------|-------|-----|
| (mobile) | < 640px | Accessible, not analytics-optimal. Key stats stack vertically; complex panels scroll. |
| `sm` | 640px | Minimum accessible view. All features readable. |
| `md` | 768px | Tablet. All features accessible, some panels condensed. |
| `lg` | 1024px | Primary target. Full analytics layout. Two-column default. |
| `xl` | 1280px | Optimal. Side-by-side panels, full minimap. |
| `2xl` | 1536px | Enhanced. More data visible without scrolling. |

---

## 11. Elevation System

Source: `design.md` states "No drop shadows -- borders do the work" (dark mode). Shadows are used sparingly and only in light mode where borders alone lose contrast.

| Level | CSS var | Dark value | Light value | Use |
|-------|---------|-----------|------------|-----|
| 0 | `--dj-shadow-0` | `none` | `none` | Default surface, no lift |
| 1 | `--dj-shadow-1` | `none` | `0 1px 3px rgba(0,0,0,0.08)` | Cards on light mode page canvas |
| 2 | `--dj-shadow-2` | `none` | `0 4px 12px rgba(0,0,0,0.10)` | Elevated cards, dropdown menus |
| 3 | `--dj-shadow-3` | `0 0 0 1px rgba(255,255,255,0.06)` | `0 8px 24px rgba(0,0,0,0.14)` | Modals, overlays |
| 4 | `--dj-shadow-4` | `0 0 0 1px rgba(255,255,255,0.08), 0 2px 8px rgba(0,0,0,0.5)` | `0 16px 40px rgba(0,0,0,0.18)` | Floating tooltips, notification toasts |

**[NEW DECISION -- user confirm]** Dark mode shadow levels 3-4 use a subtle ring shadow rather than a blur-based shadow, matching `design.md`'s "borders do the work" principle. Confirm or adjust before Step 4.

---

## 12. Border Radius

Source: `design.md` specifies 8px for cards/buttons, 4px for avatars/tags. `radius-lg` and `radius-full` are **[NEW DECISION -- user confirm]**.

| Token | CSS var | Value | Use |
|-------|---------|-------|-----|
| `radius-none` | `--dj-radius-none` | `0` | Tables, flush tiles |
| `radius-sm` | `--dj-radius-sm` | `4px` | Tags, badges, avatars, small inputs |
| `radius-md` | `--dj-radius-md` | `8px` | Cards, panels, buttons, modals |
| `radius-lg` | `--dj-radius-lg` | `12px` | Large cards, modal containers |
| `radius-full` | `--dj-radius-full` | `9999px` | Pills, avatar rings, toggle handles |

---

## 13. Icon Style

| Property | Value |
|----------|-------|
| Library | Lucide React |
| Stroke weight | `1.5` default; `1` for decorative or small-size uses |
| Size grid | 16px (inline), 20px (standard UI), 24px (prominent actions) |
| Fill vs outline | Outline only -- no filled icons. Exception: explicit data-state icons where fill conveys state change (e.g., a dead skull). |
| Color | Always `currentColor` -- never hardcode icon color. |
| Alignment | `inline-flex items-center gap-1.5` with adjacent text. |

---

## 14. Z-Index Hierarchy

| Layer | Token | CSS var | Value | Use |
|-------|-------|---------|-------|-----|
| Base | `z-base` | `--dj-z-base` | 0 | Default content |
| Raised | `z-raised` | `--dj-z-raised` | 10 | Cards above page content |
| Sticky | `z-sticky` | `--dj-z-sticky` | 50 | Sticky column headers, timeline scrubber |
| Dropdown | `z-dropdown` | `--dj-z-dropdown` | 100 | Dropdown menus, select popovers |
| Tooltip | `z-tooltip` | `--dj-z-tooltip` | 200 | Hover tooltips |
| Modal | `z-modal` | `--dj-z-modal` | 300 | Dialog overlays |
| Notification | `z-notification` | `--dj-z-notification` | 400 | Toast notifications |

---

## 15. Interactive State Vocabulary

All interactive elements follow this five-state vocabulary. Use Tailwind's state variant prefixes (`hover:`, `active:`, `focus-visible:`, `disabled:`).

| State | Visual treatment |
|-------|----------------|
| Default | Base surface + border + text per component spec |
| Hover | Background lightens ~8-10%; border shifts to `--dj-border-emphasis` |
| Active (pressed) | Background darkens ~10-12%; `transform: scale(0.98)` |
| Focus | `--dj-focus-ring` applied; no background change |
| Disabled | `opacity: 0.4`; `cursor: not-allowed`; `pointer-events: none` |

### Per-component state reference

**Primary button:**
- Default: `background: var(--dj-primary)` (`#3A6490`), white text, `border-radius: var(--dj-radius-md)`
- Hover: `background: #4D7DB5`
- Active: `background: #2A4F7A`, `transform: scale(0.98)`
- Focus: focus ring with `#6399C5` (see Section 16)
- Disabled: `opacity: 0.4`

**Secondary / ghost button:**
- Default: `background: transparent`, `border: 1px solid var(--dj-border-subtle)`
- Hover: `border-color: var(--dj-border-emphasis)`, `background: rgba(255,255,255,0.04)`
- Active: `background: rgba(255,255,255,0.08)`
- Disabled: `opacity: 0.4`

**Input:**
- Default: `background: var(--dj-surface-2)`, `border: 1px solid var(--dj-border-subtle)`
- Hover: `border-color: var(--dj-border-emphasis)`
- Focus: focus ring + `border-color: var(--dj-primary)`
- Disabled: `opacity: 0.4`, no hover

**Card (interactive only):**
- Default: `background: var(--dj-surface-1)`, `border: 1px solid var(--dj-border-subtle)`
- Hover: `background: var(--dj-surface-2)`
- Non-interactive cards: no hover effect

**Link:**
- Default: `color: var(--dj-primary)`, no underline
- Hover: `color: var(--dj-primary-hover)`, underline
- Active: `color: var(--dj-primary-active)`
- Visited: no visited style (coaching tool, not a content site) -- **[NEW DECISION -- user confirm]**

---

## 16. Focus Ring System

Single token applied to all interactive elements. Uses `focus-visible:` (not `focus:`) to avoid rings on mouse click.

CSS variable:
```css
--dj-focus-ring: 0 0 0 2px var(--dj-surface-base), 0 0 0 4px var(--dj-primary);
```

Tailwind implementation:
```
focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#3A6490] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--dj-surface-base)]
```

The inner `ring-offset` matches the surface behind the element, creating a visible gap that makes the ring work on any background color.

---

## 17. Loading and Skeleton States

Shimmer, not spinner. Skeleton screens for all async data components.

Shimmer implementation:
```css
@keyframes shimmer {
  0% { background-position: -200% 0; }
  100% { background-position: 200% 0; }
}
.skeleton-shimmer {
  background: linear-gradient(
    90deg,
    rgba(255,255,255,0.04) 25%,
    rgba(255,255,255,0.08) 50%,
    rgba(255,255,255,0.04) 75%
  );
  background-size: 200% 100%;
  animation: shimmer 1.5s ease-in-out infinite;
}
@media (prefers-reduced-motion: reduce) {
  .skeleton-shimmer { animation: none; background: rgba(255,255,255,0.05); }
}
```

Standard skeleton shapes:
- Stat value: `h-6 w-16 rounded-sm`
- Label: `h-3 w-24 rounded-sm`
- Card block: `h-20 w-full rounded-md`
- Avatar: `h-7 w-7 rounded`

Skeleton shapes must approximate the actual content shape -- not generic gray blocks.

---

## 18. Empty State Patterns

Three patterns. Each: Lucide icon (24px) + short headline + optional subtext.

| Pattern | Icon | Headline | Subtext |
|---------|------|----------|---------|
| No matches found | `SearchX` | "No matches found" | "Try adjusting your filters or date range." |
| No data available | `BarChart2` | "No data for this period" | "Match data may still be processing." |
| First-time | `Play` | "Ready to analyze" | "Import a match replay or enter a match ID to get started." |

Layout: `flex flex-col items-center gap-3` centered in container. Icon in `--dj-text-dim`. Headline in `--dj-text-muted`. Subtext in `--dj-text-dim` at 12px. Optional secondary CTA button below.

No illustrations -- icon + text only. Consistent with "no decorative chrome" principle.

---

## 19. Error State Design

ErrorMessage component treatment (source: brand-discovery.md).

```
┌─────────────────────────────────────────────────────────┐
│  ⚠  Error loading match data                            │
│     Received status 503. The parser may be unavailable. │
│     [Retry]                                             │
└─────────────────────────────────────────────────────────┘
```

- Container: `border border-[#EF4444]/20 bg-[#EF4444]/[.08] rounded-md p-4`
- Icon: `AlertTriangle` (Lucide, 16px) in `--dj-error`
- Headline: `--dj-text-primary`, 14px, DM Sans 500
- Detail: `--dj-text-muted`, 12px, DM Sans 400
- Retry action: secondary button style, 12px

Error Boundary (page-level): full-page treatment with 24px icon and "Reload page" CTA.

---

## 20. Gradient Data Components -- Lane Cards

This section specifies a new component category not present in `design.md`. Specification is derived from `private/plans/implementation/brand-discovery.md`. Scrim opacity locked at `0.45` (2026-04-14).

### Concept

Each lane card's background is a left-to-right gradient encoding lane pressure. Amber (`#F59E0B`) bleeds from the left; Sapphire (`#1E4A7A`) bleeds from the right. The gradient midpoint position is driven by the pressure ratio.

### Three visual states

| State | Condition | Gradient midpoint |
|-------|-----------|------------------|
| Amber dominant | Amber pressure > 50% | Right of center (amber fills majority) |
| Balanced | ~50% each | At center |
| Sapphire dominant | Sapphire pressure > 50% | Left of center (sapphire fills majority) |

Midpoint calculation: `midpoint = 100 - sapphirePressurePercent`. A value of 30% Sapphire pressure places the midpoint at 70% from the left.

### Scrim layer for text contrast

Text placed directly on a two-color gradient fails WCAG on at least one side. Solution: a semi-transparent dark scrim over the gradient, behind the content.

```css
.lane-card {
  position: relative;
  background: linear-gradient(
    to right,
    var(--dj-team-amber) 0%,
    var(--dj-team-amber) var(--lane-midpoint),
    var(--dj-team-sapphire) 100%
  );
  border-radius: var(--dj-radius-md);
}
.lane-card-scrim {
  position: absolute; inset: 0;
  background: rgba(0, 0, 0, 0.45);
  border-radius: inherit;
}
.lane-card-content {
  position: relative;
  z-index: 1;
}
```

Text on scrim: `#FFFFFF` or `rgba(255,255,255,0.85)`. WCAG check: at `rgba(0,0,0,0.45)` scrim over `#F59E0B`, effective background is ~`#8D5A06`; white text ratio ~6.5:1 -- passes AA.

Set `--lane-midpoint` via React inline style from the pressure value.

### Guardian count

**3 guardians per team** (corrected 2026-04-13). Each lane has one guardian per side. Deadlock has 4 lanes, so each team has 4 lane guardians total. "Guardian Control" stat displays the count of enemy guardians destroyed out of 3 (e.g., "2/3 destroyed"). Do not render 4 guardian pips -- use exactly 3.

Update: after domain review -- Deadlock has 4 lanes x 2 teams = 8 guardians total (4 per team). The "3 per team" figure shown in the brand preview reflects a simplified 3-lane mock. **[FLAG-GUARDIAN-COUNT]** -- user confirm exact per-team guardian count before Step 4 implementation. Use 3 in preview for now.

### `prefers-reduced-motion`

```css
@media (prefers-reduced-motion: reduce) {
  .lane-card-gradient { transition: none; }
}
```

When motion is allowed: `transition: background 0.3s ease` on gradient midpoint changes.

---

## 21. Motion Principles

| Property | Value |
|----------|-------|
| Default easing | `cubic-bezier(0.2, 0, 0, 1)` -- fast out, gentle deceleration |
| Enter easing | `cubic-bezier(0, 0, 0.2, 1)` -- ease out (entering elements feel natural) |
| Exit easing | `cubic-bezier(0.4, 0, 1, 1)` -- ease in (leaving elements feel intentional) |
| Micro (hover, state) | 100-150ms |
| Component (modal, panel) | 200-250ms |
| Page-level | 300ms max |

**What animates:** button hover background, lane card gradient midpoint, skeleton shimmer, modal enter/exit, focus ring appearance.

**What does not animate:** chart data updates (snap to new value in live match context), text content changes, error state appearance.

---

## 22. Scrollbar Styling

WebKit only. Degrades gracefully in Firefox.

```css
::-webkit-scrollbar { width: 6px; height: 6px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb {
  background: rgba(255,255,255,0.15);
  border-radius: 3px;
}
::-webkit-scrollbar-thumb:hover { background: rgba(255,255,255,0.25); }
[data-theme="light"] ::-webkit-scrollbar-thumb { background: rgba(0,0,0,0.15); }
[data-theme="light"] ::-webkit-scrollbar-thumb:hover { background: rgba(0,0,0,0.25); }
```

---

## 23. Print Styles

Coaches may print or PDF match reports.

```css
@media print {
  body { background: white !important; color: black !important; }
  nav, .theme-toggle, .time-scrubber, .sidebar { display: none !important; }
  .card { break-inside: avoid; border: 1px solid #ccc; }
  .collapsed { display: block !important; }
  /* Lane cards: gradient is meaningless in print -- show neutral gray */
  .lane-card { background: #eee !important; }
  .lane-card-scrim { background: transparent !important; }
}
```

---

## 24. Component Patterns Quick Reference

### Card / panel

```
background: var(--dj-surface-1)
border: 1px solid var(--dj-border-subtle)
border-radius: var(--dj-radius-md)
padding: 12px-16px
No drop shadows in dark mode
```

### Stat value display

```
font-family: JetBrains Mono
font-size: 13px-24px depending on prominence
font-weight: 500 for key numbers
letter-spacing: 0.02em
color: var(--dj-text-primary)
```

### Section header inside card

```
font-family: DM Sans
font-size: 11px
font-weight: 600
letter-spacing: 0.1em
text-transform: uppercase
color: var(--dj-text-muted)
```

### Avatar

```
size: 28px x 28px
border-radius: 4px
border: 1px solid rgba(255,255,255,0.15)
Dead state: opacity 0.3, filter: grayscale(100%)
```

### Badge / tag

```
font-family: JetBrains Mono
font-size: 9px-10px
font-weight: 500
letter-spacing: 0.08em-0.14em
text-transform: uppercase
border-radius: 3px-4px
color: var(--dj-text-muted) or team color depending on context
```

---

## 25. Data Viz Palette -- Graph Color Inspirations from Screenshots

The 12-color data viz palette (Section 7) was established in Step 2. After reviewing in-game screenshots (2026-04-13), the following color observations are noted as refinement candidates -- NOT a wholesale replacement.

**From end-match scoreboard (Screenshot 185155):**
- Damage bars: a warm amber-orange similar to `--dj-viz-2` (#E8A838) -- consistent with current palette
- Net worth bars: the highlighted top player uses a brighter amber-gold (closer to `#F0B429`) -- consider adding as an accent for "top performer" callouts
- Obj time column: a muted teal bar (close to `--dj-viz-5` #5FAAB8) -- confirms that color

**From in-game HUD (Screenshot 183958):**
- Bottom stats bar: souls count uses white on dark background -- consistent with `--dj-text-primary`
- Item grid backgrounds: dark surface tiles, no color signals -- consistent with current surface stack

**Recommendation:** Current 12-color palette is well-aligned with the in-game aesthetic. The net worth amber-gold (`#F0B429`) could be added as a 13th "highlight" token `--dj-viz-highlight` for top-performer callouts. [NEW DECISION -- user confirm]

---

## 26. Open User Decisions Before Step 4

Rows 1, 3, 5, 10 resolved 2026-04-14 (see Decisions Log in brand-discovery.md).

| # | Item | Section | Status |
|---|------|---------|--------|
| 2 | Secondary (Muted Sage) interactive shades | 3 | Not yet specified |
| 4 | Warning/Amber disambiguation in shared contexts | 6 | **[NEW DECISION -- user confirm]** -- secondary signal (icon/label/border) required |
| 6 | Semantic color tinted backgrounds (`opacity: 0.12`) | 6 | **[NEW DECISION -- user confirm]** |
| 7 | Dark mode shadow levels 3-4 (ring-based) | 11 | **[NEW DECISION -- user confirm]** |
| 8 | `radius-lg` (12px) and `radius-full` additions | 12 | **[NEW DECISION -- user confirm]** -- values are standard |
| 9 | Visited link style (none proposed) | 15 | **[NEW DECISION -- user confirm]** |
| 12 | Guardian count per team | 20 | **[FLAG-GUARDIAN-COUNT] -- user confirm** 3 or 4 per team |
| 13 | Team Display HUD layout (Section 13 new component) | 25 | **[FLAG-I] -- user confirm** portrait size 36x36, level chip 18px |
| 14 | Bridge buff icon shape (hexagon) | Phase Breakdown | **[FLAG-J] -- user confirm** |
| 15 | Team Fight card participant avatar size 28x28 | 24 | **[FLAG-K] -- user confirm** |
| 16 | Data viz highlight token `--dj-viz-highlight` #F0B429 | 7 / 25 | **[NEW DECISION -- user confirm]** |
