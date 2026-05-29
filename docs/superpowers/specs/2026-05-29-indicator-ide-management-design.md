# Indicator IDE Management Optimization

## Overview

Redesign the left panel of the Indicator IDE to support proper management of indicators and watchlist symbols. Replace the current dropdown/select-based UI with a three-tab panel (Code | Indicators | Watchlist) that provides full CRUD, search, and pin-to-top capabilities.

## Current State

- **Indicators**: Listed only in a chart toolbar dropdown overlay. Only actions: toggle chart visibility, click to switch editing. No rename, copy, search, or pin.
- **Watchlist**: A `<select>` dropdown with an `__add__` option. Backend has a remove endpoint but frontend never exposes it. No search, delete, or pin.

## Design

### Left Panel Tab Structure

Replace the current single-purpose code panel with a segmented control at the top of the left panel:

```
[ Code | Indicators | Watchlist ]
```

- Segmented control uses Ant Design Vue `a-segmented` component
- Switching tabs replaces the entire left panel content
- The code rail (collapsed state) remains unchanged
- Active tab persists in localStorage alongside existing `ide_ui_state`

### Tab 1: Code (existing)

No changes. Current `CodePanel` component renders as-is.

### Tab 2: Indicators (指标库)

#### Layout (top to bottom)

1. **Search input** — filters indicator list by name in real-time (client-side filter)
2. **Indicator list** — scrollable, each row:
   - Pin icon (toggle) — pinned indicators sort to top
   - Indicator name (text, or inline input when renaming)
   - Source badge: "purchased" tag for `is_buy === 1`
   - Action buttons (visible on hover): Edit (jump to code tab), Rename, Copy, Delete
3. **Footer bar** — "New Indicator" button

#### Interactions

| Action | Trigger | Behavior |
|--------|---------|----------|
| Select | Single click | Highlight row (multi-select with Ctrl/Cmd for batch delete) |
| Edit | Double-click or Edit button | Switch to Code tab, load indicator code |
| Rename | Rename button | Row name becomes editable input; Enter confirms, Esc cancels |
| Copy | Copy button | Creates new indicator with name `"{original} (copy)"` and same code |
| Delete | Delete button or batch | Confirm modal, then delete |
| Pin | Pin icon toggle | Move to top of list, persist via API |
| Search | Type in search input | Client-side filter by name substring (case-insensitive) |

#### Pinned indicators

- Displayed at the top of the list with a subtle visual separator (border-bottom on last pinned item)
- Pin icon filled/highlighted when active
- Within pinned group and unpinned group, maintain creation order (newest first)

### Tab 3: Watchlist (自选标的)

#### Layout (top to bottom)

1. **Search input** — filters by symbol code or name (client-side)
2. **Symbol list** — scrollable, each row:
   - Pin icon (toggle)
   - Market tag (A / HK / US) with color coding
   - Symbol code (bold)
   - Symbol name (muted)
   - Delete button (visible on hover)
3. **Footer bar** — "Add Symbol" button (opens existing `AddSymbolModal`)

#### Interactions

| Action | Trigger | Behavior |
|--------|---------|----------|
| Select | Single click | Set as current chart symbol (same as current select behavior) |
| Pin | Pin icon toggle | Move to top, persist via API |
| Delete | Delete button (x icon) | Call `/market/watchlist/remove`, refresh list |
| Search | Type in search input | Client-side filter by symbol or name |
| Add | Footer button | Open `AddSymbolModal` |

#### Pinned symbols

- Same visual treatment as indicators: pinned group at top with separator
- Pin state persisted server-side

### Backend Changes

#### Indicator pinning

Add `pinned` column to the indicators table:

```sql
ALTER TABLE qd_indicator ADD COLUMN pinned INTEGER DEFAULT 0;
```

New endpoint or extend existing `saveIndicator`:
- `POST /indicator/save` already accepts partial updates — add `pinned` field (0 or 1)
- Frontend sends `{ id, pinned: 1 }` to pin, `{ id, pinned: 0 }` to unpin
- `GET /indicator/list` response already returns all fields; order by `pinned DESC, id DESC`

#### Watchlist pinning

Add `pinned` column to `qd_watchlist`:

```sql
ALTER TABLE qd_watchlist ADD COLUMN pinned INTEGER DEFAULT 0;
```

New endpoint:
- `POST /market/watchlist/pin` — body: `{ market, symbol, pinned: 0|1 }`
- Modify `GET /market/watchlist/get` to order by `pinned DESC, id DESC`

### Frontend Component Structure

```
indicator-ide/
  Index.vue                    — adds segmented control, conditionally renders panel
  components/
    CodePanel.vue              — existing, no changes
    IndicatorListPanel.vue     — NEW: indicator management tab
    WatchlistPanel.vue         — NEW: watchlist management tab
    AddSymbolModal.vue         — existing, no changes
  composables/
    useIndicatorEditor.ts      — extend: add rename, copy, pin methods
    useWatchlist.ts            — extend: add remove, pin methods
```

### Chart Toolbar Simplification

After this change, the chart toolbar's indicator dropdown and watchlist select become redundant for management. They remain as lightweight pickers:
- Watchlist select: keep as-is for quick symbol switching without leaving chart view
- Indicator dropdown: keep as-is for toggling chart visibility

The new tabs are for full management; the toolbar controls are for quick in-context actions.

## Out of Scope

- Drag-and-drop reordering (pin-to-top covers the primary need)
- Indicator folders/groups/tags
- Watchlist groups (e.g., "Tech stocks", "Favorites")
- Batch operations beyond delete

## Testing

- Unit tests for new composable methods (pin, rename, copy, remove)
- Integration test: indicator CRUD lifecycle with pin
- Integration test: watchlist add/remove/pin lifecycle
- Manual verification: tab switching, search filtering, inline rename UX
