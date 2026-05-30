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
          <span v-if="renamingId === ind.id" class="indicator-row-rename">
            <a-input
              v-model:value="renameValue"
              size="small"
              @pressEnter="confirmRename"
              @keyup.esc="cancelRename"
              @blur="confirmRename"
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
import { ref, computed, nextTick } from 'vue'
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
  nextTick(() => {
    const input = document.querySelector('.indicator-row-rename .ant-input') as HTMLInputElement
    if (input) input.focus()
  })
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