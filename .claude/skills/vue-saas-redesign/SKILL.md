---
name: vue-saas-redesign
description: Redesign a Vue 3 application's UI into a modern SaaS-style interface. Replaces a top navigation bar with a vertical left sidebar, applies a consistent spacing and design-token system, and polishes cards, tables, and page headers. Use when asked to redesign, modernize, restyle, or "make it look like a SaaS app", or to move navigation to a sidebar. UI changes only; behavior, routes, API calls, and data stay the same.
---

# Vue 3 SaaS Redesign

Turn an existing Vue 3 app into a modern SaaS-style interface: a left sidebar for navigation, one consistent spacing and color system, and a polished professional look. This is a visual and layout change. Do not alter application behavior.

Supporting files in this skill's `reference/` folder:
- `reference/tokens.css`: design tokens (spacing, radii, colors, type, shadows, z-index).
- `reference/AppShell.example.vue`: a working sidebar shell with a mobile drawer. It is reference code, not part of the app build. Adapt it, do not copy it blindly.

## Ground rules

- **Behavior is frozen.** Do not change routes, route paths, API calls, data shapes, store or composable logic, i18n keys, or event wiring. If a redesign step seems to require it, stop and tell the user.
- **No new dependencies** (UI kits, icon packs, CSS frameworks) unless the user asks. Use CSS variables and inline SVG.
- **Follow the project's own rules first.** Read the project `CLAUDE.md` (and any client-level one) before editing. If it mandates a specific agent for `.vue` changes, or defines a design system (palette, "no emojis in UI", chart style), those rules win over this skill.
- **Keep the app's palette.** Adopt the colors already in use, consolidated into tokens. Do not introduce a new brand color scheme unless asked.
- **Migrate patterns, not every line.** Fix the shell and the shared patterns (page header, card, table, stat grid, buttons, badges). Do not rewrite each view's internals.

If the request leaves these open, choose a default, build it, and state the choice in your final message: light sidebar, collapsing to an off-canvas drawer at 1024px and below, existing palette.

## Workflow

### 1. Discover

Understand the current structure before changing anything.

```bash
# Shell and layout
grep -rn "router-view\|router-link" client/src --include=*.vue
# Where global vs scoped styles live
grep -rLn "style scoped" client/src --include=*.vue   # files with NO scoped style
# Layout assumptions the sidebar will break
grep -rn "top: *[0-9]\+px\|calc(100vh\|100vh\|max-width: *1[0-9]\{3\}px\|z-index" client/src --include=*.vue --include=*.css
# Colors in use, ranked
grep -rhoE "#[0-9a-fA-F]{6}\b" client/src | sort | uniq -c | sort -rn | head -20
```

Record, before editing:
- Where the top bar lives and everything in it (logo, tabs, language switcher, profile menu, search).
- Anything stacked under the top bar (a global filter bar, banners).
- Router entries and their labels (and whether labels come from i18n).
- Hard-coded offsets that assume a top bar: `top: 70px`, `calc(100vh - 70px)`, sticky table headers.
- Modal and dropdown `z-index` values.
- Whether views use scoped styles and which global classes they rely on (for example `.page-header`, `.stats-grid`).

### 2. Install design tokens

Add `reference/tokens.css` to the app's global styles. Replace the default values with the app's palette from step 1. Every later step uses `var(--...)`, never raw values, so the whole app can be re-themed from one place.

Spacing uses a 4px scale: `--space-1` to `--space-12`. Rules of thumb that give the "consistent spacing" result:
- Card padding `--space-5` or `--space-6`; the same everywhere.
- Gap between cards and sections `--space-5` or `--space-6`.
- Page content padding `--space-6` to `--space-8`.
- Tight inline groups (icon and label) `--space-2` or `--space-3`.
- No one-off values like `13px` or `1.1rem` for spacing.

### 3. Build the sidebar shell

Start from `reference/AppShell.example.vue`. Then adapt:

1. **Replace the top nav.** Remove the `<header class="top-nav">` and its CSS. Put the logo in the sidebar header.
2. **Nav items.** Build from the app's real route list and real labels (keep i18n `t()` calls). Keep each route's `to` exactly as it is. One icon per item, inline SVG, `currentColor`.
3. **Active state.** Use the router's active classes. The root route `/` needs exact matching or it stays active on every page. The reference shows how.
4. **Relocate top-bar extras.** Language switcher and profile menu go in the sidebar footer. A global filter bar stays global but moves into the page area as a toolbar card above the content, not under a top bar that no longer exists.
5. **Layout.** Use a CSS grid with a fixed sidebar track and `minmax(0, 1fr)` for content. `min-width: 0` on the content column is required, otherwise wide tables push the page sideways.
6. **Responsive.** At 1024px and below the sidebar becomes an off-canvas drawer with a menu button and a backdrop. It closes on route change.
7. **Reposition anything that assumed the top bar** (found in step 1): sticky offsets, viewport-height calculations.
8. **Stacking.** Sidebar `z-index` must be below modals and above page content. Check every existing modal still covers the sidebar.

### 4. Make pages consistent

Apply one pattern to every view, preferably via shared global classes the views already use:

- **Page header:** title (`--text-2xl`, bold), muted one-line description, optional actions on the right.
- **Card:** `--color-surface` background, 1px `--color-border`, `--radius-lg`, `--shadow-sm`, uniform padding.
- **Stat tiles:** responsive grid (`repeat(auto-fit, minmax(220px, 1fr))`), label above value, value in `--text-2xl`.
- **Tables:** inside a card; muted uppercase `--text-xs` header row; row height consistent; subtle row hover; horizontal scroll wrapper on narrow screens; right-align numeric columns.
- **Badges / status:** pill shape using the `*-soft` background and the solid color for text.
- **Buttons:** one primary, one secondary, one danger style. Same height and radius everywhere.
- **Forms:** consistent input height, border, focus ring (`outline` using `--color-primary`).

Replace raw hex values and repeated magic numbers with tokens as you touch each rule. Leave views whose styling is self-contained and already consistent alone.

### 5. Accessibility and polish

- The sidebar is a `<nav>` or contains one, with an `aria-label`. The active link gets `aria-current="page"` (vue-router does this on exact matches).
- Visible `:focus-visible` outlines on links and buttons. Never remove outlines without a replacement.
- A "Skip to content" link as the first focusable element, targeting `<main id="main-content">`.
- The mobile menu button has `aria-label`, `aria-controls`, and `aria-expanded`.
- Text contrast of at least 4.5:1 against its background, including muted text and the active nav item.
- Transitions use `var(--transition)` and respect `prefers-reduced-motion` (the tokens file handles this).
- Do not use emojis as icons if the project forbids them; inline SVG is fine.

### 6. Verify

Run the real app. A passing build is not enough for a visual change.

1. Build (`npm run build`) passes; remove any generated output folder if it is not gitignored.
2. Start the dev server and open every route. Nothing may be hidden behind the sidebar or clipped.
3. Check three widths: about 1440px, 1024px, and 390px. At 1024px and below, test open and close of the drawer, and that navigating closes it.
4. Open every modal and dropdown. They must appear above the sidebar and overlay.
5. Resize the window narrow with a wide table on screen. The page must not gain a horizontal scrollbar; the table scrolls inside its card.
6. Switch the language if the app has a locale switcher. Long labels (for example Japanese or German) must fit without breaking the sidebar layout.
7. Tab through the sidebar with the keyboard.
8. If browser automation tools (such as Playwright MCP) are available, take screenshots at the three widths. If they are not, say so plainly in your report and list what remains unchecked.

Also run the project's existing tests. A UI-only change must not change their results.

## Common pitfalls

| Pitfall | What happens | Fix |
|---|---|---|
| Sidebar item missing `align-self: start` in a grid | `position: sticky` does nothing; sidebar scrolls away | Add `align-self: start` and an explicit height |
| Content column without `min-width: 0` | Wide tables stretch the page and cause horizontal scroll | `minmax(0, 1fr)` on the grid track and `min-width: 0` on the column |
| Root route link always highlighted | `/` is a prefix of every path | Exact-match only for `/` |
| Old `top: 70px` or `calc(100vh - 70px)` left in views | Sticky headers and full-height panels sit in the wrong place | Search for these in step 1 and update them |
| Content `max-width` and `margin: 0 auto` still sized for full width | Content looks off-center beside the sidebar | Center within the content column, not the viewport |
| Sidebar `z-index` higher than modals | Modals open behind the sidebar | Keep `--z-modal` above `--z-sidebar` |
| Scoped styles in a child referencing parent classes | Rules silently do not apply | Put shared patterns in global styles; keep scoped styles for view-specific rules |
| Using `index` as `v-for` key when rewriting nav | Wrong DOM reuse on change | Key by route path |
| Restyling by editing every view | Huge diff, inconsistent results, regressions | Fix shared patterns first; touch a view only for a real inconsistency |

## Definition of done

- [ ] Top navigation bar removed; vertical sidebar present on the left on desktop.
- [ ] Sidebar becomes a working drawer at 1024px and below.
- [ ] All original routes reachable from the sidebar, with correct active state.
- [ ] Language switcher, profile menu, and global filters still work and are placed sensibly.
- [ ] Tokens defined once; new and touched CSS uses them instead of raw values.
- [ ] Page headers, cards, tables, stats, buttons, and badges follow one pattern.
- [ ] Modals and dropdowns appear above the sidebar.
- [ ] No horizontal page overflow at any tested width.
- [ ] Keyboard and focus behavior verified; contrast checked.
- [ ] Build and existing tests pass.
- [ ] Final message lists: choices made (sidebar style, breakpoint), files changed, what was verified, and what could not be verified.
