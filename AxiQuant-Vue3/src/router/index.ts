import { createRouter, createWebHashHistory } from 'vue-router'
import type { RouteRecordRaw } from 'vue-router'
import BasicLayout from '@/layouts/BasicLayout.vue'
import UserLayout from '@/layouts/UserLayout.vue'

const routes: RouteRecordRaw[] = [
  {
    path: '/',
    component: BasicLayout,
    redirect: '/agent',
    children: [
      {
        path: 'agent',
        name: 'AgentChat',
        component: () => import('@/views/agent/Index.vue'),
        meta: { title: 'AI 助手', icon: 'MessageOutlined' },
      },
      {
        path: 'sim-strategy',
        name: 'SimStrategy',
        component: () => import('@/views/strategy/SimStrategyList.vue'),
        meta: { title: '模拟策略', icon: 'LineChartOutlined' },
      },
      {
        path: 'sim-strategy/create',
        name: 'SimStrategyCreate',
        component: () => import('@/views/strategy/SimStrategyCreate.vue'),
        meta: { title: '创建模拟策略' },
      },
      {
        path: 'sim-strategy/:id',
        name: 'SimStrategyDetail',
        component: () => import('@/views/strategy/SimStrategyDetail.vue'),
        meta: { title: '模拟策略详情' },
      },
      {
        path: 'indicator-community',
        name: 'IndicatorCommunity',
        component: () => import('@/views/indicator-community/Index.vue'),
        meta: { title: '指标市场', icon: 'AppstoreOutlined' },
      },
      {
        path: 'indicator-community/:id',
        name: 'IndicatorDetail',
        component: () => import('@/views/indicator-community/IndicatorDetail.vue'),
        meta: { title: '指标详情' },
      },
      {
        path: 'indicator-ide',
        name: 'IndicatorIDE',
        component: () => import('@/views/indicator-ide/Index.vue'),
        meta: { title: '指标 IDE', icon: 'CodeOutlined' },
      },
      {
        path: 'settings',
        name: 'Settings',
        component: () => import('@/views/settings/Index.vue'),
        meta: { title: '系统设置', icon: 'SettingOutlined' },
      },
      {
        path: 'billing',
        name: 'Billing',
        component: () => import('@/views/billing/Index.vue'),
        meta: { title: '会员计费', icon: 'CreditCardOutlined' },
      },
      {
        path: 'profile',
        name: 'Profile',
        component: () => import('@/views/profile/Index.vue'),
        meta: { title: '个人中心', icon: 'UserOutlined' },
      },
    ],
  },
  {
    path: '/user',
    component: UserLayout,
    children: [
      {
        path: 'login',
        name: 'Login',
        component: () => import('@/views/user/Login.vue'),
        meta: { title: '登录' },
      },
    ],
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'NotFound',
    component: () => import('@/views/exception/404.vue'),
  },
]

const router = createRouter({
  history: createWebHashHistory(),
  routes,
})

router.beforeEach((to, _from, next) => {
  const token = localStorage.getItem('token')
  if (to.name !== 'Login' && !token) {
    next({ name: 'Login' })
  } else if (to.name === 'Login' && token) {
    next({ name: 'AgentChat' })
  } else {
    next()
  }
})

export default router