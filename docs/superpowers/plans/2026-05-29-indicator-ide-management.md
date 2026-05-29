# Indicator IDE Management Optimization — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add three-tab left panel (Code / Indicators / Watchlist) to the Indicator IDE with full CRUD, search, and pin-to-top for both indicators and watchlist symbols.

**Architecture:** Left panel gets an `a-segmented` control that swaps between existing CodePanel and two new list panels. Backend adds a `pinned` column to both `qd_indicator_codes` and `qd_watchlist` tables, with ordering changed to `pinned DESC, id DESC`. Frontend composables gain pin/rename/copy/remove methods.

**Tech Stack:** Vue 3 + Ant Design Vue 4, Flask, DuckDB (SQL), TypeScript

---

## File Map

| Action | Path | Responsibility |
|--------|------|----------------|
| Create | `AxiQuant-Vue3/src/views/indicator-ide/components/IndicatorListPanel.vue` | Indicator management tab UI |
| Create | `AxiQuant-Vue3/src/views/indicator-ide/components/WatchlistPanel.vue` | Watchlist management tab UI |
| Modify | `AxiQuant-Vue3/src/views/indicator-ide/Index.vue` | Add segmented control, wire tabs |
| Modify | `AxiQuant-Vue3/src/views/indicator-ide/composables/useIndicatorEditor.ts` | Add pin, rename, copy methods |
| Modify | `AxiQuant-Vue3/src/views/indicator-ide/composables/useWatchlist.ts` | Add remove, pin methods |
| Modify | `AxiQuant-Vue3/src/api/indicator.ts` | Add `pinIndicator` API call |
| Modify | `backend_api_python/app/routes/indicator.py` | Add pinned column, update ORDER BY |
| Modify | `backend_api_python/app/routes/market.py` | Add pinned column, `/watchlist/pin` endpoint |
| Modify | `AxiQuant-Vue3/src/locales/lang/zh-CN.ts` | i18n keys for new UI |
| Modify | `AxiQuant-Vue3/src/locales/lang/en-US.ts` | i18n keys for new UI |
| Create | `backend_api_python/tests/test_indicator_pin.py` | Backend pin tests |
| Create | `backend_api_python/tests/test_watchlist_pin.py` | Backend watchlist pin tests |

---

## Task 1: Backend — Add `pinned` column to indicators

**Files:**
- Modify: `backend_api_python/app/routes/indicator.py:467-506` (getIndicators)
- Modify: `backend_api_python/app/routes/indicator.py:509-600` (saveIndicator)
- Create: `backend_api_python/tests/test_indicator_pin.py`

- [ ] **Step 1: Add pinned column via best-effort ALTER in getIndicators**

In `backend_api_python/app/routes/indicator.py`, inside `get_indicators()`, add the schema upgrade alongside the existing `vip_free` one:

```python
# Inside the try block, after the existing ALTER for vip_free:
try:
    cur.execute("ALTER TABLE qd_indicator_codes ADD COLUMN IF NOT EXISTS pinned INTEGER DEFAULT 0")
except Exception:
    pass
```

- [ ] **Step 2: Update ORDER BY in getIndicators**

Change the query's ORDER BY from `ORDER BY id DESC` to:

```sql
ORDER BY pinned DESC, id DESC
```

- [ ] **Step 3: Accept `pinned` field in saveIndicator**

In `save_indicator()`, after the line `preview_image = ...`, add:

```python
pinned = int(data.get("pinned")) if data.get("pinned") is not None else None
```

In the UPDATE branch, if `pinned is not None`, include it in the SET clause. Add after the existing update logic:

```python
if pinned is not None:
    cur.execute(
        "UPDATE qd_indicator_codes SET pinned = ?, updated_at = NOW() WHERE id = ? AND user_id = ?",
        (pinned, indicator_id, user_id),
    )
```

- [ ] **Step 4: Write test**

Create `backend_api_python/tests/test_indicator_pin.py`:

```python
import pytest
from tests.conftest import auth_client


def test_pin_indicator(auth_client):
    """Pin an indicator and verify it appears first in the list."""
    # Create two indicators
    r1 = auth_client.post("/api/indicator/saveIndicator", json={"name": "Ind A", "code": "a=1"})
    assert r1.status_code == 200
    id_a = r1.get_json()["data"]["id"]

    r2 = auth_client.post("/api/indicator/saveIndicator", json={"name": "Ind B", "code": "b=1"})
    assert r2.status_code == 200
    id_b = r2.get_json()["data"]["id"]

    # Pin the older one
    rp = auth_client.post("/api/indicator/saveIndicator", json={"id": id_a, "pinned": 1, "code": "a=1", "name": "Ind A"})
    assert rp.status_code == 200

    # List — pinned should be first
    rl = auth_client.get("/api/indicator/getIndicators")
    data = rl.get_json()["data"]
    assert data[0]["id"] == id_a
    assert data[0]["pinned"] == 1


def test_unpin_indicator(auth_client):
    """Unpin restores default ordering."""
    r1 = auth_client.post("/api/indicator/saveIndicator", json={"name": "Ind C", "code": "c=1"})
    id_c = r1.get_json()["data"]["id"]

    auth_client.post("/api/indicator/saveIndicator", json={"id": id_c, "pinned": 1, "code": "c=1", "name": "Ind C"})
    auth_client.post("/api/indicator/saveIndicator", json={"id": id_c, "pinned": 0, "code": "c=1", "name": "Ind C"})

    rl = auth_client.get("/api/indicator/getIndicators")
    data = rl.get_json()["data"]
    found = next(d for d in data if d["id"] == id_c)
    assert found["pinned"] == 0
```

- [ ] **Step 5: Run tests**

```bash
cd backend_api_python && pytest tests/test_indicator_pin.py -v
```

Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add backend_api_python/app/routes/indicator.py backend_api_python/tests/test_indicator_pin.py
git commit -m "feat(backend): add pinned column to indicators with ordering"
```

---

## Task 2: Backend — Add `pinned` column and `/watchlist/pin` endpoint

**Files:**
- Modify: `backend_api_python/app/routes/market.py:386-430` (get_watchlist)
- Modify: `backend_api_python/app/routes/market.py:141` (_ensure_watchlist_table)
- Create: `backend_api_python/tests/test_watchlist_pin.py`

- [ ] **Step 1: Add pinned column in _ensure_watchlist_table**

In `backend_api_python/app/routes/market.py`, inside `_ensure_watchlist_table()`, add:

```python
try:
    cur.execute("ALTER TABLE qd_watchlist ADD COLUMN IF NOT EXISTS pinned INTEGER DEFAULT 0")
except Exception:
    pass
```

- [ ] **Step 2: Update ORDER BY in get_watchlist**

Change the SELECT query from `ORDER BY id DESC` to:

```sql
ORDER BY pinned DESC, id DESC
```

Also add `pinned` to the SELECT column list:

```sql
SELECT id, market, symbol, name, pinned FROM qd_watchlist WHERE user_id = ? ORDER BY pinned DESC, id DESC
```

- [ ] **Step 3: Add `/watchlist/pin` endpoint**

Add after the `remove_watchlist` function:

```python
@market_bp.route('/watchlist/pin', methods=['POST'])
@login_required
def pin_watchlist():
    """Pin or unpin a watchlist symbol."""
    try:
        user_id = g.user_id
        data = request.get_json() or {}
        market = (data.get('market') or '').strip()
        symbol = _normalize_symbol(data.get('symbol'))
        pinned = int(data.get('pinned', 0))

        if not market or not symbol:
            return jsonify({'code': 0, 'msg': 'Missing market or symbol', 'data': None}), 400

        _ensure_watchlist_table()
        with get_db_connection() as db:
            cur = db.cursor()
            cur.execute(
                "UPDATE qd_watchlist SET pinned = ?, updated_at = NOW() WHERE user_id = ? AND market = ? AND symbol = ?",
                (pinned, user_id, market, symbol),
            )
            db.commit()
            cur.close()

        return jsonify({'code': 1, 'msg': 'success', 'data': None})
    except Exception as e:
        logger.error(f"pin_watchlist failed: {str(e)}")
        return jsonify({'code': 0, 'msg': str(e), 'data': None}), 500
```

- [ ] **Step 4: Write test**

Create `backend_api_python/tests/test_watchlist_pin.py`:

```python
import pytest
from tests.conftest import auth_client


def test_pin_watchlist_symbol(auth_client):
    """Pin a watchlist item and verify ordering."""
    # Add two symbols
    auth_client.post("/api/market/watchlist/add", json={"market": "CNStock", "symbol": "000001", "name": "平安银行"})
    auth_client.post("/api/market/watchlist/add", json={"market": "CNStock", "symbol": "600519", "name": "贵州茅台"})

    # Pin the older one
    rp = auth_client.post("/api/market/watchlist/pin", json={"market": "CNStock", "symbol": "000001", "pinned": 1})
    assert rp.status_code == 200

    # List — pinned should be first
    rl = auth_client.get("/api/market/watchlist/get")
    data = rl.get_json()["data"]
    assert data[0]["symbol"] == "000001"
    assert data[0]["pinned"] == 1


def test_unpin_watchlist_symbol(auth_client):
    """Unpin restores default ordering."""
    auth_client.post("/api/market/watchlist/add", json={"market": "USStock", "symbol": "AAPL", "name": "Apple"})
    auth_client.post("/api/market/watchlist/pin", json={"market": "USStock", "symbol": "AAPL", "pinned": 1})
    auth_client.post("/api/market/watchlist/pin", json={"market": "USStock", "symbol": "AAPL", "pinned": 0})

    rl = auth_client.get("/api/market/watchlist/get")
    data = rl.get_json()["data"]
    found = next((d for d in data if d["symbol"] == "AAPL"), None)
    assert found is not None
    assert found.get("pinned", 0) == 0
```

- [ ] **Step 5: Run tests**

```bash
cd backend_api_python && pytest tests/test_watchlist_pin.py -v
```

Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add backend_api_python/app/routes/market.py backend_api_python/tests/test_watchlist_pin.py
git commit -m "feat(backend): add pinned column to watchlist with /watchlist/pin endpoint"
```

---

## Task 3: Frontend API — Add pin/remove calls

**Files:**
- Modify: `AxiQuant-Vue3/src/api/indicator.ts`

- [ ] **Step 1: Add `pinned` to Indicator interface**

In `AxiQuant-Vue3/src/api/indicator.ts`, add to the `Indicator` interface:

```typescript
export interface Indicator {
  id: number
  name: string
  code: string
  description: string
  is_buy: number
  pinned: number  // <-- add this
  pricing_type: string
  price: number
  vip_free: number
  publish_to_community: number
  createtime: string
  updatetime: string
}
```

- [ ] **Step 2: Add pinIndicator function**

Append to `AxiQuant-Vue3/src/api/indicator.ts`:

```typescript
export function pinIndicator(id: number, pinned: number): Promise<Indicator> {
  return request.post('/indicator/saveIndicator', { id, pinned }) as Promise<Indicator>
}
```

- [ ] **Step 3: Add watchlist API functions**

Create or append to a section in `AxiQuant-Vue3/src/api/indicator.ts` (or better, keep watchlist calls in a dedicated location). Since `useWatchlist.ts` already uses `request` directly, add these helpers at the bottom of `AxiQuant-Vue3/src/views/indicator-ide/composables/useWatchlist.ts` as internal methods (they're only used here).

No separate file needed — the composable already imports `request`.

- [ ] **Step 4: Commit**

```bash
git add AxiQuant-Vue3/src/api/indicator.ts
git commit -m "feat(api): add pinIndicator API call and pinned field to Indicator type"
```

---

## Task 4: Frontend composable — Extend useIndicatorEditor with pin, rename, copy

**Files:**
- Modify: `AxiQuant-Vue3/src/views/indicator-ide/composables/useIndicatorEditor.ts`

- [ ] **Step 1: Add pinIndicator method**

Import the new API function and add a `pinIndicator` method:

```typescript
import {
  getIndicators,
  saveIndicator as apiSave,
  deleteIndicator as apiDelete,
  pinIndicator as apiPin,
  aiGenerate,
  codeQualityHints as apiQualityHints,
  type Indicator,
  type CodeQualityHint,
} from '@/api/indicator'
```

Add method:

```typescript
async function pinIndicator(id: number, pinned: boolean) {
  try {
    await apiPin(id, pinned ? 1 : 0)
    await loadIndicators()
  } catch {
    message.error(t('indicatorIde.pinFailed'))
  }
}
```

- [ ] **Step 2: Add renameIndicator method**

```typescript
async function renameIndicator(id: number, newName: string) {
  if (!newName.trim()) {
    message.warning(t('indicatorIde.indicatorName'))
    return
  }
  const ind = indicators.value.find(i => i.id === id)
  if (!ind) return
  try {
    await apiSave({ id, name: newName, code: ind.code })
    if (selectedIndicatorId.value === id) {
      currentName.value = newName
    }
    await loadIndicators()
    message.success(t('indicatorIde.renamed'))
  } catch {
    message.error(t('indicatorIde.renameFailed'))
  }
}
```

- [ ] **Step 3: Add copyIndicator method**

```typescript
async function copyIndicator(id: number) {
  const ind = indicators.value.find(i => i.id === id)
  if (!ind) return
  const copyName = `${ind.name} (copy)`
  try {
    const saved = await apiSave({ name: copyName, code: ind.code })
    selectedIndicatorId.value = saved.id
    currentCode.value = ind.code
    currentName.value = copyName
    codeDirty.value = false
    await loadIndicators()
    message.success(t('indicatorIde.copySuccess'))
  } catch {
    message.error(t('indicatorIde.copyFailed'))
  }
}
```

- [ ] **Step 4: Export new methods**

Add to the return object:

```typescript
return {
  // ... existing
  pinIndicator,
  renameIndicator,
  copyIndicator,
}
```

- [ ] **Step 5: Commit**

```bash
git add AxiQuant-Vue3/src/views/indicator-ide/composables/useIndicatorEditor.ts
git commit -m "feat(composable): add pin, rename, copy methods to useIndicatorEditor"
```

---

## Task 5: Frontend composable — Extend useWatchlist with remove and pin

**Files:**
- Modify: `AxiQuant-Vue3/src/views/indicator-ide/composables/useWatchlist.ts`

- [ ] **Step 1: Add removeFromWatchlist method**

```typescript
async function removeFromWatchlist(market: string, symbol: string) {
  try {
    await request.post('/market/watchlist/remove', { market, symbol })
    watchlist.value = watchlist.value.filter(
      w => !(w.market === market && w.symbol === symbol)
    )
    if (selectedWatchlistKey.value === `${market}:${symbol}`) {
      selectedWatchlistKey.value = ''
    }
  } catch { /* silent */ }
}
```

- [ ] **Step 2: Add pinWatchlistItem method**

```typescript
async function pinWatchlistItem(market: string, symbol: string, pinned: boolean) {
  try {
    await request.post('/market/watchlist/pin', { market, symbol, pinned: pinned ? 1 : 0 })
    await loadWatchlist()
  } catch { /* silent */ }
}
```

- [ ] **Step 3: Add `pinned` to WatchlistItem interface**

```typescript
export interface WatchlistItem {
  symbol: string
  market: string
  name?: string
  pinned?: number
}
```

- [ ] **Step 4: Export new methods**

```typescript
return {
  // ... existing
  removeFromWatchlist,
  pinWatchlistItem,
}
```

- [ ] **Step 5: Commit**

```bash
git add AxiQuant-Vue3/src/views/indicator-ide/composables/useWatchlist.ts
git commit -m "feat(composable): add remove and pin methods to useWatchlist"
```

---

## Task 6: Frontend — Create IndicatorListPanel component

**Files:**
- Create: `AxiQuant-Vue3/src/views/indicator-ide/components/IndicatorListPanel.vue`

- [ ] **Step 1: Create the component file**

Create `AxiQuant-Vue3/src/views/indicator-ide/components/IndicatorListPanel.vue`:

```vue
<template>
  <div class="indicator-list-panel">
    <div class="panel-search">
      <a-input
        v-model:value="searchQuery"
        :placeholder="t('indicatorIde.searchIndicator')"
        allow-clear
        size="small"
      >
        <template #prefix><SearchOutlined /></template>
      </a-input>
    </div>

    <div class="panel-list">
      <div v-if="!filteredIndicators.length" class="panel-empty">
        {{ t('common.noData') }}
      </div>
      <template v-else>
        <!-- Pinned section -->
        <div
          v-for="ind in pinnedIndicators"
          :key="ind.id"
          class="indicator-row"
          :class="{ selected: selectedIds.has(ind.id) }"
          @click="handleClick(ind.id, $event)"
          @dblclick="handleEdit(ind.id)"
        >
          <a-button
            type="text"
            size="small"
            class="pin-btn pinned"
            @click.stop="handleUnpin(ind.id)"
          >
            <template #icon><PushpinFilled /></template>
          </a-button>
          <span class="indicator-row-name">{{ ind.name || 'Indicator #' + ind.id }}</span>
          <a-tag v-if="Number(ind.is_buy) === 1" color="purple" size="small">
            {{ t('indicatorIde.purchasedBadge') }}
          </a-tag>
          <div class="indicator-row-actions">
            <a-tooltip :title="t('indicatorIde.editIndicator')">
              <a-button type="text" size="small" @click.stop="handleEdit(ind.id)">
                <template #icon><EditOutlined /></template>
              </a-button>
            </a-tooltip>
            <a-tooltip :title="t('indicatorIde.renameIndicator')">
              <a-button type="text" size="small" @click.stop="startRename(ind)">
                <template #icon><FormOutlined /></template>
              </a-button>
            </a-tooltip>
            <a-tooltip :title="t('indicatorIde.copyIndicator')">
              <a-button type="text" size="small" @click.stop="emit('copy', ind.id)">
                <template #icon><CopyOutlined /></template>
              </a-button>
            </a-tooltip>
            <a-tooltip :title="t('common.delete')">
              <a-button type="text" size="small" danger @click.stop="handleDelete(ind.id)">
                <template #icon><DeleteOutlined /></template>
              </a-button>
            </a-tooltip>
          </div>
        </div>

        <!-- Separator between pinned and unpinned -->
        <div v-if="pinnedIndicators.length && unpinnedIndicators.length" class="pin-separator" />

        <!-- Unpinned section -->
        <div
          v-for="ind in unpinnedIndicators"
          :key="ind.id"
          class="indicator-row"
          :class="{ selected: selectedIds.has(ind.id) }"
          @click="handleClick(ind.id, $event)"
          @dblclick="handleEdit(ind.id)"
        >
          <a-button
            type="text"
            size="small"
            class="pin-btn"
            @click.stop="handlePin(ind.id)"
          >
            <template #icon><PushpinOutlined /></template>
          </a-button>
          <span v-if="renamingId === ind.id" class="indicator-row-rename">
            <a-input
              v-model:value="renameValue"
              size="small"
              @pressEnter="confirmRename"
              @keyup.esc="cancelRename"
              @blur="confirmRename"
              :ref="(el: any) => { if (el) el.focus() }"
            />
          </span>
          <span v-else class="indicator-row-name">{{ ind.name || 'Indicator #' + ind.id }}</span>
          <a-tag v-if="Number(ind.is_buy) === 1" color="purple" size="small">
            {{ t('indicatorIde.purchasedBadge') }}
          </a-tag>
          <div class="indicator-row-actions">
            <a-tooltip :title="t('indicatorIde.editIndicator')">
              <a-button type="text" size="small" @click.stop="handleEdit(ind.id)">
                <template #icon><EditOutlined /></template>
              </a-button>
            </a-tooltip>
            <a-tooltip :title="t('indicatorIde.renameIndicator')">
              <a-button type="text" size="small" @click.stop="startRename(ind)">
                <template #icon><FormOutlined /></template>
              </a-button>
            </a-tooltip>
            <a-tooltip :title="t('indicatorIde.copyIndicator')">
              <a-button type="text" size="small" @click.stop="emit('copy', ind.id)">
                <template #icon><CopyOutlined /></template>
              </a-button>
            </a-tooltip>
            <a-tooltip :title="t('common.delete')">
              <a-button type="text" size="small" danger @click.stop="handleDelete(ind.id)">
                <template #icon><DeleteOutlined /></template>
              </a-button>
            </a-tooltip>
          </div>
        </div>
      </template>
    </div>

    <div class="panel-footer">
      <a-button type="primary" size="small" block @click="emit('create')">
        <template #icon><PlusOutlined /></template>
        {{ t('indicatorIde.newIndicator') }}
      </a-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { Modal } from 'ant-design-vue'
import {
  SearchOutlined,
  PushpinOutlined,
  PushpinFilled,
  EditOutlined,
  FormOutlined,
  CopyOutlined,
  DeleteOutlined,
  PlusOutlined,
} from '@ant-design/icons-vue'
import type { Indicator } from '@/api/indicator'

const props = defineProps<{
  indicators: Indicator[]
}>()

const emit = defineEmits<{
  edit: [id: number]
  rename: [id: number, name: string]
  copy: [id: number]
  delete: [id: number]
  pin: [id: number, pinned: boolean]
  create: []
}>()

const { t } = useI18n()

const searchQuery = ref('')
const selectedIds = ref<Set<number>>(new Set())
const renamingId = ref<number | null>(null)
const renameValue = ref('')

const filteredIndicators = computed(() => {
  const q = searchQuery.value.toLowerCase().trim()
  if (!q) return props.indicators
  return props.indicators.filter(i =>
    (i.name || '').toLowerCase().includes(q)
  )
})

const pinnedIndicators = computed(() =>
  filteredIndicators.value.filter(i => Number(i.pinned) === 1)
)

const unpinnedIndicators = computed(() =>
  filteredIndicators.value.filter(i => Number(i.pinned) !== 1)
)

function handleClick(id: number, event: MouseEvent) {
  if (event.metaKey || event.ctrlKey) {
    const next = new Set(selectedIds.value)
    if (next.has(id)) next.delete(id)
    else next.add(id)
    selectedIds.value = next
  } else {
    selectedIds.value = new Set([id])
  }
}

function handleEdit(id: number) {
  emit('edit', id)
}

function handlePin(id: number) {
  emit('pin', id, true)
}

function handleUnpin(id: number) {
  emit('pin', id, false)
}

function handleDelete(id: number) {
  Modal.confirm({
    title: t('common.warning'),
    content: t('common.confirm'),
    onOk: () => emit('delete', id),
  })
}

function startRename(ind: Indicator) {
  renamingId.value = ind.id
  renameValue.value = ind.name
}

function confirmRename() {
  if (renamingId.value && renameValue.value.trim()) {
    emit('rename', renamingId.value, renameValue.value.trim())
  }
  renamingId.value = null
}

function cancelRename() {
  renamingId.value = null
}
</script>

<style scoped>
.indicator-list-panel {
  display: flex;
  flex-direction: column;
  height: 100%;
}

.panel-search {
  padding: 8px 12px;
  border-bottom: 1px solid var(--color-border);
}

.panel-list {
  flex: 1;
  overflow-y: auto;
  padding: 4px 0;
}

.panel-empty {
  padding: 32px 16px;
  text-align: center;
  color: var(--color-muted-foreground);
  font-size: var(--font-size-sm);
}

.indicator-row {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  cursor: pointer;
  transition: background 0.15s;
}

.indicator-row:hover {
  background: var(--color-hover);
}

.indicator-row.selected {
  background: var(--color-active);
}

.indicator-row-name {
  flex: 1;
  font-size: var(--font-size-sm);
  color: var(--color-foreground);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.indicator-row-rename {
  flex: 1;
}

.indicator-row-actions {
  display: none;
  gap: 2px;
}

.indicator-row:hover .indicator-row-actions {
  display: flex;
}

.pin-btn {
  color: var(--color-muted-foreground);
}

.pin-btn.pinned {
  color: var(--color-primary);
}

.pin-separator {
  height: 1px;
  background: var(--color-border);
  margin: 4px 12px;
}

.panel-footer {
  padding: 8px 12px;
  border-top: 1px solid var(--color-border);
}
</style>
```

- [ ] **Step 2: Commit**

```bash
git add AxiQuant-Vue3/src/views/indicator-ide/components/IndicatorListPanel.vue
git commit -m "feat(ui): create IndicatorListPanel component"
```

---

## Task 7: Frontend — Create WatchlistPanel component

**Files:**
- Create: `AxiQuant-Vue3/src/views/indicator-ide/components/WatchlistPanel.vue`

- [ ] **Step 1: Create the component file**

Create `AxiQuant-Vue3/src/views/indicator-ide/components/WatchlistPanel.vue`:

```vue
<template>
  <div class="watchlist-panel">
    <div class="panel-search">
      <a-input
        v-model:value="searchQuery"
        :placeholder="t('indicatorIde.searchSymbol')"
        allow-clear
        size="small"
      >
        <template #prefix><SearchOutlined /></template>
      </a-input>
    </div>

    <div class="panel-list">
      <div v-if="!filteredItems.length" class="panel-empty">
        {{ t('common.noData') }}
      </div>
      <template v-else>
        <!-- Pinned section -->
        <div
          v-for="item in pinnedItems"
          :key="`${item.market}:${item.symbol}`"
          class="watchlist-row"
          :class="{ active: selectedKey === `${item.market}:${item.symbol}` }"
          @click="emit('select', item)"
        >
          <a-button
            type="text"
            size="small"
            class="pin-btn pinned"
            @click.stop="emit('pin', item, false)"
          >
            <template #icon><PushpinFilled /></template>
          </a-button>
          <span class="wl-market-tag" :class="'wl-mkt-' + item.market">
            {{ marketLabel(item.market) }}
          </span>
          <span class="wl-symbol">{{ item.symbol }}</span>
          <span class="wl-name">{{ item.name || '' }}</span>
          <a-button
            type="text"
            size="small"
            class="wl-delete-btn"
            @click.stop="emit('remove', item)"
          >
            <template #icon><CloseOutlined /></template>
          </a-button>
        </div>

        <!-- Separator -->
        <div v-if="pinnedItems.length && unpinnedItems.length" class="pin-separator" />

        <!-- Unpinned section -->
        <div
          v-for="item in unpinnedItems"
          :key="`${item.market}:${item.symbol}`"
          class="watchlist-row"
          :class="{ active: selectedKey === `${item.market}:${item.symbol}` }"
          @click="emit('select', item)"
        >
          <a-button
            type="text"
            size="small"
            class="pin-btn"
            @click.stop="emit('pin', item, true)"
          >
            <template #icon><PushpinOutlined /></template>
          </a-button>
          <span class="wl-market-tag" :class="'wl-mkt-' + item.market">
            {{ marketLabel(item.market) }}
          </span>
          <span class="wl-symbol">{{ item.symbol }}</span>
          <span class="wl-name">{{ item.name || '' }}</span>
          <a-button
            type="text"
            size="small"
            class="wl-delete-btn"
            @click.stop="emit('remove', item)"
          >
            <template #icon><CloseOutlined /></template>
          </a-button>
        </div>
      </template>
    </div>

    <div class="panel-footer">
      <a-button type="primary" size="small" block @click="emit('add')">
        <template #icon><PlusOutlined /></template>
        {{ t('indicatorIde.addSymbol') }}
      </a-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { useI18n } from 'vue-i18n'
import {
  SearchOutlined,
  PushpinOutlined,
  PushpinFilled,
  CloseOutlined,
  PlusOutlined,
} from '@ant-design/icons-vue'
import type { WatchlistItem } from '../composables/useWatchlist'

const props = defineProps<{
  items: WatchlistItem[]
  selectedKey: string
}>()

const emit = defineEmits<{
  select: [item: WatchlistItem]
  remove: [item: WatchlistItem]
  pin: [item: WatchlistItem, pinned: boolean]
  add: []
}>()

const { t } = useI18n()

const searchQuery = ref('')

function marketLabel(m: string): string {
  switch (m) {
    case 'CNStock': return 'A'
    case 'HKStock': return 'HK'
    case 'USStock': return 'US'
    default: return m.toUpperCase()
  }
}

const filteredItems = computed(() => {
  const q = searchQuery.value.toLowerCase().trim()
  if (!q) return props.items
  return props.items.filter(i =>
    i.symbol.toLowerCase().includes(q) ||
    (i.name || '').toLowerCase().includes(q)
  )
})

const pinnedItems = computed(() =>
  filteredItems.value.filter(i => Number(i.pinned) === 1)
)

const unpinnedItems = computed(() =>
  filteredItems.value.filter(i => Number(i.pinned) !== 1)
)
</script>

<style scoped>
.watchlist-panel {
  display: flex;
  flex-direction: column;
  height: 100%;
}

.panel-search {
  padding: 8px 12px;
  border-bottom: 1px solid var(--color-border);
}

.panel-list {
  flex: 1;
  overflow-y: auto;
  padding: 4px 0;
}

.panel-empty {
  padding: 32px 16px;
  text-align: center;
  color: var(--color-muted-foreground);
  font-size: var(--font-size-sm);
}

.watchlist-row {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  cursor: pointer;
  transition: background 0.15s;
}

.watchlist-row:hover {
  background: var(--color-hover);
}

.watchlist-row.active {
  background: var(--color-active);
}

.wl-market-tag {
  display: inline-block;
  font-size: 10px;
  padding: 0 4px;
  border-radius: 3px;
  font-weight: 600;
  min-width: 20px;
  text-align: center;
}

.wl-mkt-CNStock { background: var(--color-primary); color: #000; }
.wl-mkt-HKStock { background: #ef4444; color: #fff; }
.wl-mkt-USStock { background: #3b82f6; color: #fff; }

.wl-symbol {
  font-weight: 600;
  font-size: var(--font-size-sm);
  color: var(--color-foreground);
}

.wl-name {
  flex: 1;
  font-size: var(--font-size-xs);
  color: var(--color-muted-foreground);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.wl-delete-btn {
  display: none;
  color: var(--color-muted-foreground);
}

.watchlist-row:hover .wl-delete-btn {
  display: inline-flex;
}

.pin-btn {
  color: var(--color-muted-foreground);
}

.pin-btn.pinned {
  color: var(--color-primary);
}

.pin-separator {
  height: 1px;
  background: var(--color-border);
  margin: 4px 12px;
}

.panel-footer {
  padding: 8px 12px;
  border-top: 1px solid var(--color-border);
}
</style>
```

- [ ] **Step 2: Commit**

```bash
git add AxiQuant-Vue3/src/views/indicator-ide/components/WatchlistPanel.vue
git commit -m "feat(ui): create WatchlistPanel component"
```

---

## Task 8: Frontend — Wire three-tab segmented control in Index.vue

**Files:**
- Modify: `AxiQuant-Vue3/src/views/indicator-ide/Index.vue`

- [ ] **Step 1: Add imports for new components and segmented control**

Add to the `<script setup>` imports:

```typescript
import IndicatorListPanel from './components/IndicatorListPanel.vue'
import WatchlistPanel from './components/WatchlistPanel.vue'
```

Add a ref for the active left tab:

```typescript
const leftTab = ref<'code' | 'indicators' | 'watchlist'>('code')
```

- [ ] **Step 2: Replace left panel template**

Replace the `<!-- Left panel: Code Editor -->` section (the `<div v-show="codeDrawerVisible" class="ide-left" ...>` block) with:

```html
<!-- Left panel with tabs -->
<div v-show="codeDrawerVisible" class="ide-left" :class="{ 'ide-panel--fullscreen': editorFullscreen }">
  <div class="ide-left-tabs">
    <a-segmented
      v-model:value="leftTab"
      :options="[
        { value: 'code', label: t('indicatorIde.tabCode') },
        { value: 'indicators', label: t('indicatorIde.tabIndicators') },
        { value: 'watchlist', label: t('indicatorIde.tabWatchlist') },
      ]"
      size="small"
      block
    />
  </div>

  <div class="ide-left-content">
    <CodePanel
      v-show="leftTab === 'code'"
      :code="editor.currentCode.value"
      :indicator-name="editor.currentName.value"
      :is-purchased="editor.selectedIndicatorIsPurchased.value"
      :code-dirty="editor.codeDirty.value"
      :selected-indicator-id="editor.selectedIndicatorId.value"
      :ai-generating="editor.aiGenerating.value"
      :code-quality-hints="editor.codeQualityHints.value"
      :ai-debug-summary="editor.aiDebugSummary.value"
      @update:code="editor.updateCode"
      @save="editor.saveIndicator"
      @delete="handleDelete"
      @create="editor.handleNewIndicator"
      @publish="publishModalOpen = true"
      @save-as="saveAsModalOpen = true"
      @create-strategy="handleCreateStrategy"
      @ai-generate="editor.handleAiGenerate"
      @quality-check="editor.runCodeQualityCheck"
      @toggle-fullscreen="editorFullscreen = !editorFullscreen"
      @run-on-chart="toggleChartIndicatorRun"
    />

    <IndicatorListPanel
      v-show="leftTab === 'indicators'"
      :indicators="editor.indicators.value"
      @edit="handleIndicatorEdit"
      @rename="editor.renameIndicator"
      @copy="editor.copyIndicator"
      @delete="handleDeleteById"
      @pin="editor.pinIndicator"
      @create="editor.handleNewIndicator; leftTab = 'code'"
    />

    <WatchlistPanel
      v-show="leftTab === 'watchlist'"
      :items="wl.watchlist.value"
      :selected-key="wl.selectedWatchlistKey.value"
      @select="handleWatchlistSelect"
      @remove="handleWatchlistRemove"
      @pin="handleWatchlistPin"
      @add="addSymbolModalOpen = true"
    />
  </div>

  <div class="ide-code-drawer-handle" @click.stop="codeDrawerVisible = false">
    <DoubleLeftOutlined />
    <span>{{ t('indicatorIde.hideCode') }}</span>
  </div>
</div>
```

- [ ] **Step 3: Add handler functions**

```typescript
function handleIndicatorEdit(id: number) {
  editor.selectIndicator(id)
  leftTab.value = 'code'
}

function handleDeleteById(id: number) {
  const prev = editor.selectedIndicatorId.value
  editor.selectedIndicatorId.value = id
  editor.deleteIndicator().then(() => {
    if (prev !== id) editor.selectedIndicatorId.value = prev
  })
}

function handleWatchlistSelect(item: { market: string; symbol: string }) {
  wl.selectWatchlistItem(`${item.market}:${item.symbol}`)
}

function handleWatchlistRemove(item: { market: string; symbol: string }) {
  wl.removeFromWatchlist(item.market, item.symbol)
}

function handleWatchlistPin(item: { market: string; symbol: string }, pinned: boolean) {
  wl.pinWatchlistItem(item.market, item.symbol, pinned)
}
```

- [ ] **Step 4: Add CSS for the tab header**

```css
.ide-left-tabs {
  padding: 8px 12px;
  border-bottom: 1px solid var(--color-border);
}

.ide-left-content {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}
```

- [ ] **Step 5: Persist leftTab in localStorage**

In `restoreUiState()`, add:

```typescript
if (state.leftTab) leftTab.value = state.leftTab
```

Add a watcher or include `leftTab` in the save logic (wherever `ide_ui_state` is persisted).

- [ ] **Step 6: Commit**

```bash
git add AxiQuant-Vue3/src/views/indicator-ide/Index.vue
git commit -m "feat(ui): wire three-tab segmented control in Indicator IDE left panel"
```

---

## Task 9: i18n — Add translation keys

**Files:**
- Modify: `AxiQuant-Vue3/src/locales/lang/zh-CN.ts`
- Modify: `AxiQuant-Vue3/src/locales/lang/en-US.ts`

- [ ] **Step 1: Add Chinese keys**

Add to the `indicatorIde` section in `zh-CN.ts`:

```typescript
tabCode: '代码',
tabIndicators: '指标库',
tabWatchlist: '自选',
searchIndicator: '搜索指标...',
editIndicator: '编辑',
renameIndicator: '重命名',
copyIndicator: '复制',
renamed: '已重命名',
renameFailed: '重命名失败',
copySuccess: '复制成功',
copyFailed: '复制失败',
pinFailed: '置顶失败',
```

- [ ] **Step 2: Add English keys**

Add to the `indicatorIde` section in `en-US.ts`:

```typescript
tabCode: 'Code',
tabIndicators: 'Indicators',
tabWatchlist: 'Watchlist',
searchIndicator: 'Search indicators...',
editIndicator: 'Edit',
renameIndicator: 'Rename',
copyIndicator: 'Copy',
renamed: 'Renamed',
renameFailed: 'Rename failed',
copySuccess: 'Copied',
copyFailed: 'Copy failed',
pinFailed: 'Pin failed',
```

- [ ] **Step 3: Commit**

```bash
git add AxiQuant-Vue3/src/locales/lang/zh-CN.ts AxiQuant-Vue3/src/locales/lang/en-US.ts
git commit -m "feat(i18n): add translation keys for indicator/watchlist management tabs"
```

---

## Task 10: Manual verification and cleanup

- [ ] **Step 1: Start dev server and verify**

```bash
cd AxiQuant-Vue3 && pnpm dev
```

Open browser at `http://localhost:8889`. Navigate to Indicator IDE. Verify:
- Three-tab segmented control appears at top of left panel
- "Indicators" tab shows list with search, pin, rename, copy, delete
- "Watchlist" tab shows list with search, pin, delete, add
- Double-click indicator → switches to Code tab with code loaded
- Pin/unpin persists after page refresh
- Watchlist select in chart toolbar still works independently

- [ ] **Step 2: Run frontend type check**

```bash
cd AxiQuant-Vue3 && pnpm build
```

Expected: no TypeScript errors

- [ ] **Step 3: Final commit (if any fixes needed)**

```bash
git add -A && git commit -m "fix: address review issues from manual verification"
```
