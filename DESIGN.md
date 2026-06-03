# Axi Quant Design System

Dark fintech/trading platform theme. All UI changes must follow this document.

## Color Palette

### Primary Brand

| Token | Hex | Role | CSS Variable |
|-------|-----|------|--------------|
| Primary | `#F59E0B` | Gold — trust, financial authority, CTAs, active states | `--color-primary` |
| On Primary | `#0F172A` | Text on gold backgrounds | `--color-on-primary` |
| Secondary | `#FBBF24` | Warm gold — secondary highlights | `--color-secondary` |
| On Secondary | `#0F172A` | Text on warm gold backgrounds | `--color-on-secondary` |
| Accent | `#8B5CF6` | Purple — tech/AI indicator, tags, badges | `--color-accent` |
| On Accent | `#FFFFFF` | Text on purple backgrounds | `--color-on-accent` |

### Surface Hierarchy

| Token | Hex | Role | CSS Variable |
|-------|-----|------|--------------|
| Background | `#0F172A` | Page root, app shell, outermost layer | `--color-background` |
| Card | `#1E293B` | Cards, panels, content containers | `--color-card` |
| Card Foreground | `#F8FAFC` | Primary text inside cards | `--color-card-foreground` |
| Muted | `#272F42` | Sidebar backgrounds, code blocks, subtle fills | `--color-muted` |
| Muted Foreground | `#94A3B8` | Secondary/hint text, timestamps, descriptions | `--color-muted-foreground` |
| Foreground | `#F8FAFC` | Primary text on background surfaces | `--color-foreground` |

Layering rule: each surface level must be visually distinct. Never place same-depth surfaces adjacent without a border or gap.

### Borders & Dividers

| Token | Hex | Role | CSS Variable |
|-------|-----|------|--------------|
| Border | `#334155` | Default borders, card outlines, table edges | `--color-border` |
| Border Light | `#253349` | Subtle separators, grid lines | `--color-border-light` |

### Semantic Colors

| Token | Hex | Role | CSS Variable |
|-------|-----|------|--------------|
| Destructive | `#EF4444` | Errors, danger actions, loss/loss values | `--color-destructive` |
| On Destructive | `#FFFFFF` | Text on red backgrounds | `--color-on-destructive` |
| Success | `#22C55E` | Success states, profit/positive values | `--color-success` |
| Warning | `#F59E0B` | Warnings (same as primary gold) | `--color-warning` |

### Financial Colors

| Token | Hex | Role | CSS Variable |
|-------|-----|------|--------------|
| Profit | `#22C55E` | Positive returns, gains, buy-side | `--color-profit` |
| Loss | `#EF4444` | Negative returns, drawdowns, sell-side | `--color-loss` |

Never use raw green/red hex for financial data — always use `var(--color-profit)` / `var(--color-loss)`.

### Interaction States

| Token | Hex | Role | CSS Variable |
|-------|-----|------|--------------|
| Hover | `#2A3A52` | Row/item hover background | `--color-hover` |
| Active | `#1A3A5C` | Selected/active item background | `--color-active` |
| Active Border | `#3B82F6` | Active item border highlight | `--color-active-border` |

State progression: default → hover (`--color-hover`) → active/selected (`--color-active` + `--color-active-border`).

## Typography

### Font Stack

Primary: **Inter** (300–700 weights, loaded via Google Fonts).

Fallback: `-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif`.

CSS variable: `--font-family`.

### Type Scale

| Token | Size | Usage | CSS Variable |
|-------|------|-------|--------------|
| xs | 12px | Timestamps, hints, badges, secondary labels | `--font-size-xs` |
| sm | 14px | Body text, list items, table cells | `--font-size-sm` |
| base | 16px | Main content, form inputs | `--font-size-base` |
| lg | 18px | Section titles, prominent labels | `--font-size-lg` |
| xl | 24px | Page titles, hero headings | `--font-size-xl` |

### Weight Convention

- Headings: 600 (semi-bold)
- Body text: 400 (regular)
- Labels/meta: 500 (medium)
- Never use 700 (bold) except for logo/brand text

### Line Height

- Body: 1.7
- Headings: 1.4
- Single-line controls: 1.0

## Ant Design Vue Theme

All Ant Design components use dark mode with gold primary via `<a-config-provider>` in `App.vue`.

### ConfigProvider Tokens

```ts
algorithm: theme.darkAlgorithm
token: {
  colorPrimary: '#F59E0B',
  colorBgContainer: '#1E293B',
  colorBgLayout: '#0F172A',
  colorBgElevated: '#272F42',
  colorBorder: '#334155',
  colorBorderSecondary: '#253349',
  colorText: '#F8FAFC',
  colorTextSecondary: '#94A3B8',
  colorSuccess: '#22C55E',
  colorWarning: '#F59E0B',
  colorError: '#EF4444',
  colorLink: '#F59E0B',
  colorLinkHover: '#FBBF24',
  borderRadius: 8,
}
```

### Component Defaults

- `borderRadius: 8` — cards, inputs, buttons all use 8px radius
- Primary buttons: gold background with navy text
- Default buttons: dark surface with gold text
- Danger buttons: red background with white text
- Tables: dark background with `--color-border` separators
- Tabs: card-type tabs with dark surface fills
- Inputs: dark surface, `--color-border` borders, gold focus ring
- Modals/drawers: `--color-card` surface with gold accent

## Effects

### Glassmorphism

Header uses frosted glass effect:

```css
background: var(--glass-bg);  /* rgba(30, 41, 59, 0.85) */
backdrop-filter: blur(var(--glass-blur));  /* 20px */
-webkit-backdrop-filter: blur(var(--glass-blur));
border-bottom: 1px solid var(--color-border);
```

Only apply glassmorphism to the header bar. Do NOT use on cards, modals, or content surfaces.

### Shadows

| Token | Value | Usage | CSS Variable |
|-------|-------|-------|--------------|
| Card | `0 1px 3px rgba(0,0,0,0.3), 0 1px 2px rgba(0,0,0,0.2)` | Default card elevation | `--shadow-card` |
| Elevated | `0 4px 6px rgba(0,0,0,0.4), 0 2px 4px rgba(0,0,0,0.3)` | Modals, dropdowns, tooltips | `--shadow-elevated` |

### Animation

| Token | Value | Usage | CSS Variable |
|-------|-------|-------|--------------|
| Duration | `0.2s` | Hover/press/state transitions | `--transition-duration` |
| Easing | `cubic-bezier(0.16, 1, 0.3, 1)` | Expo-out for entering elements | `--transition-easing` |

Rules:
- Micro-interactions: 150–300ms with `var(--transition-easing)`
- Hover: `background var(--transition-duration) var(--transition-easing)`
- Press feedback: scale 0.97 → 1.0 (no layout shift)
- Never animate `width`, `height`, `top`, `left` — use `transform` and `opacity`
- Respect `prefers-reduced-motion`

### Scrollbar

```css
::-webkit-scrollbar { width: 6px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: var(--color-scrollbar); border-radius: 3px; }
::-webkit-scrollbar-thumb:hover { background: var(--color-scrollbar-hover); }
```

## ECharts

All charts must use the dark fintech theme:

- Background: transparent (inherits from page/card)
- Text/labels: `#94A3B8` (muted-foreground)
- Axis lines: `#334155` (border)
- Grid lines: `#253349` (border-light)
- Tooltip: `#272F42` background, `#334155` border, `#F8FAFC` text
- Series primary color: `#F59E0B` (gold) — never use Ant Design blue (#1890ff)
- Area fill: same series color with `opacity: 0.15`

## Layout Patterns

### Two-Panel (Chat/IDE)

- Sidebar: 280px fixed width, `--color-muted` background, `--color-border` right border
- Main: flex 1, `--color-card` background
- Page container: `background: var(--color-card); border-radius: 8px; overflow: hidden;`

### Single-Panel (Settings/Strategy List)

- Content in `<a-card>` (Ant dark theme handles card styling)
- Page padding: 16px
- No custom background overrides needed

### BasicLayout Shell

- Sider: Ant dark sider (handled by `theme="dark"` + darkAlgorithm)
- Header: Glassmorphism bar with page title + logout button
- Content: 16px margin from header

## Mandatory Rules

### CSS Variables Only

NEVER hardcode color values in component `<style>` sections. Always use CSS variables from `theme.css`.

| Forbidden | Required |
|-----------|----------|
| `background: #fff` | `background: var(--color-card)` |
| `color: #262626` | `color: var(--color-foreground)` |
| `color: #999` | `color: var(--color-muted-foreground)` |
| `border: 1px solid #f0f0f0` | `border: 1px solid var(--color-border)` |
| `background: #e6f7ff` | `background: var(--color-active)` |
| `color: #1890ff` | `color: var(--color-primary)` |
| `color: #52c41a` | `color: var(--color-profit)` |
| `color: #ff4d4f` | `color: var(--color-loss)` |

### Inline Styles

Avoid inline `style="..."` with hardcoded colors. If dynamic values are needed, use computed style bindings referencing CSS variables or theme constants.

### Contrast

- Primary text on dark backgrounds: `var(--color-foreground)` (#F8FAFC on #0F172A = >15:1 contrast)
- Secondary text: `var(--color-muted-foreground)` (#94A3B8 on #0F172A = 7.6:1, on #1E293B = 5.6:1)
- Gold on navy: `#F59E0B` on `#0F172A` = 7.5:1
- Never use gray-on-gray text combos that fall below 4.5:1

### No Emoji Icons

Use Ant Design icons (`@ant-design/icons-vue`) or custom SVG. Never use emoji as navigation, button, or structural icons.

### Hover States

Every interactive element must have a visible hover state using `--color-hover` background or `--color-primary` border/text. Never leave hover undefined.

### Brand Color Priority

Gold (#F59E0B) is the primary brand color. Use it for:
- Primary buttons and CTAs
- Active/selected menu items (via Ant theme)
- Links
- ECharts series
- Focus rings

Purple (#8B5CF6) is the accent. Use it for:
- AI/tech-related badges and tags
- Secondary accent highlights

Never use Ant Design blue (#1890ff) anywhere in this project.