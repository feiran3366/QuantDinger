<template>
  <div class="indicator-detail-page">
    <a-page-header
      :title="displayName"
      @back="router.back()"
    >
      <template #tags>
        <a-tag v-if="detail.pricing_type === 'free'" color="green">
          {{ t('indicatorCommunity.freePricing') }}
        </a-tag>
        <a-tag v-else-if="detail.pricing_type === 'paid' && detail.vip_free" color="gold">
          {{ t('indicatorCommunity.vipFree') }}
        </a-tag>
        <a-tag v-else-if="detail.pricing_type === 'paid'" color="orange">
          {{ detail.price }} {{ t('indicatorCommunity.paidPricing') }}
        </a-tag>
      </template>

      <a-descriptions :column="3" bordered size="small" class="detail-meta">
        <a-descriptions-item :label="t('indicatorCommunity.viewCount')">
          {{ detail.view_count }}
        </a-descriptions-item>
        <a-descriptions-item :label="t('indicatorCommunity.purchaseCount')">
          {{ detail.purchase_count }}
        </a-descriptions-item>
        <a-descriptions-item :label="t('indicatorCommunity.avgRating')">
          <a-rate :value="detail.avg_rating" disabled allow-half :count="5" style="font-size: 14px" />
          <span style="margin-left: 4px">({{ detail.rating_count }})</span>
        </a-descriptions-item>
      </a-descriptions>
    </a-page-header>

    <a-card :title="t('indicatorCommunity.indicatorDesc')" class="detail-section">
      <p>{{ displayDescription }}</p>
    </a-card>

    <a-card class="detail-section">
      <template #title>
        {{ t('indicatorCommunity.codePreview') }}
      </template>
      <template #extra>
        <a-button size="small" @click="codeExpanded = !codeExpanded">
          {{ codeExpanded ? t('common.close') : t('common.detail') }}
        </a-button>
      </template>
      <pre v-if="codeExpanded" class="code-block">{{ detail.code }}</pre>
      <p v-else class="code-hint">{{ t('common.click') }}{{ t('common.detail') }}{{ t('indicatorCommunity.codePreview') }}</p>
    </a-card>

    <a-card class="detail-section purchase-section">
      <template #title>
        {{ t('indicatorCommunity.purchase') }}
      </template>
      <a-button
        v-if="!purchased"
        type="primary"
        :loading="purchasing"
        @click="handlePurchase"
      >
        {{ t('indicatorCommunity.purchase') }}
      </a-button>
      <a-tag v-else color="green">{{ t('indicatorCommunity.purchased') }}</a-tag>
    </a-card>

    <a-card :title="t('indicatorCommunity.comments')" class="detail-section">
      <a-list :data-source="comments" :loading="commentsLoading">
        <template #renderItem="{ item }">
          <a-list-item>
            <a-list-item-meta>
              <template #title>
                <span>{{ item.user_nickname }}</span>
                <a-rate :value="item.rating" disabled :count="5" style="font-size: 12px; margin-left: 8px" />
              </template>
              <template #description>
                <span>{{ item.content }}</span>
                <span class="comment-date">{{ formatDate(item.created_at) }}</span>
              </template>
            </a-list-item-meta>
          </a-list-item>
        </template>
        <template #empty>
          <a-empty :description="t('common.noData')" />
        </template>
      </a-list>

      <div v-if="purchased" class="comment-form">
        <a-divider />
        <h4>{{ t('indicatorCommunity.addComment') }}</h4>
        <a-form layout="vertical">
          <a-form-item :label="t('indicatorCommunity.rating')">
            <a-rate v-model:value="commentForm.rating" :count="5" />
          </a-form-item>
          <a-form-item :label="t('indicatorCommunity.content')">
            <a-textarea
              v-model:value="commentForm.content"
              :rows="3"
              :placeholder="t('indicatorCommunity.content')"
            />
          </a-form-item>
          <a-form-item>
            <a-button type="primary" :loading="submittingComment" @click="handleAddComment">
              {{ t('indicatorCommunity.addComment') }}
            </a-button>
          </a-form-item>
        </a-form>
      </div>
    </a-card>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, computed } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { message } from 'ant-design-vue'
import {
  getIndicatorDetail,
  purchaseIndicator,
  getMyPurchases,
  getComments,
  addComment,
} from '@/api/community'
import type { IndicatorDetail, PurchaseItem, Comment } from '@/api/community'

const router = useRouter()
const route = useRoute()
const { t, locale } = useI18n()

const detail = ref<IndicatorDetail>({
  id: 0,
  name: '',
  description: '',
  pricing_type: 'free',
  price: 0,
  vip_free: 0,
  purchase_count: 0,
  avg_rating: 0,
  rating_count: 0,
  view_count: 0,
  code: '',
  user_id: 0,
})

const purchased = ref<boolean>(false)
const purchasing = ref<boolean>(false)
const codeExpanded = ref<boolean>(false)
const comments = ref<Comment[]>([])
const commentsLoading = ref<boolean>(false)
const submittingComment = ref<boolean>(false)

const commentForm = reactive<{ rating: number; content: string }>({
  rating: 5,
  content: '',
})

const displayName = computed<string>(() => {
  if (detail.value.name_i18n && detail.value.name_i18n[locale.value]) {
    return detail.value.name_i18n[locale.value]
  }
  return detail.value.name
})

const displayDescription = computed<string>(() => {
  if (detail.value.description_i18n && detail.value.description_i18n[locale.value]) {
    return detail.value.description_i18n[locale.value]
  }
  return detail.value.description
})

function formatDate(dateStr: string): string {
  return new Date(dateStr).toLocaleDateString()
}

async function fetchDetail(): Promise<void> {
  const id = Number(route.params.id)
  try {
    const res = await getIndicatorDetail(id)
    detail.value = res as unknown as IndicatorDetail
  } catch {
    message.error(t('common.fail'))
  }
}

async function checkPurchased(): Promise<void> {
  try {
    const purchases = await getMyPurchases() as unknown as PurchaseItem[]
    const id = Number(route.params.id)
    purchased.value = purchases.some((p) => p.indicator_id === id)
  } catch {
    // silently ignore — may not have purchased anything
  }
}

async function fetchComments(): Promise<void> {
  commentsLoading.value = true
  const id = Number(route.params.id)
  try {
    comments.value = await getComments(id) as unknown as Comment[]
  } catch {
    message.error(t('common.fail'))
  } finally {
    commentsLoading.value = false
  }
}

async function handlePurchase(): Promise<void> {
  purchasing.value = true
  const id = Number(route.params.id)
  try {
    await purchaseIndicator(id)
    message.success(t('indicatorCommunity.purchaseSuccess'))
    purchased.value = true
  } catch (err: unknown) {
    const error = err as { response?: { data?: { msg?: string } } }
    if (error?.response?.data?.msg?.includes('insufficient')) {
      message.error(t('indicatorCommunity.insufficientCredits'))
    } else {
      message.error(t('indicatorCommunity.purchaseFail'))
    }
  } finally {
    purchasing.value = false
  }
}

async function handleAddComment(): Promise<void> {
  if (!commentForm.content.trim()) {
    message.warning(t('indicatorCommunity.content'))
    return
  }
  submittingComment.value = true
  const id = Number(route.params.id)
  try {
    await addComment(id, { rating: commentForm.rating, content: commentForm.content.trim() })
    message.success(t('indicatorCommunity.commentAdded'))
    commentForm.rating = 5
    commentForm.content = ''
    await fetchComments()
  } catch {
    message.error(t('indicatorCommunity.commentAddFail'))
  } finally {
    submittingComment.value = false
  }
}

onMounted(async () => {
  await fetchDetail()
  await checkPurchased()
  await fetchComments()
})
</script>

<style scoped>
.indicator-detail-page {
  padding: 16px;
}

.detail-section {
  margin-bottom: 16px;
}

.code-block {
  background: var(--color-muted);
  color: var(--color-foreground);
  padding: 12px;
  border-radius: 4px;
  font-family: 'Menlo', 'Monaco', 'Courier New', monospace;
  font-size: 13px;
  overflow-x: auto;
  white-space: pre-wrap;
}

.code-hint {
  color: var(--color-muted-foreground);
}

.comment-date {
  color: var(--color-muted-foreground);
  margin-left: 8px;
}

.comment-form {
  margin-top: 16px;
}

.purchase-section {
  text-align: center;
}
</style>