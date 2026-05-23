import { createI18n } from 'vue-i18n'
import zhCN from './lang/zh-CN'
import zhTW from './lang/zh-TW'
import enUS from './lang/en-US'
import jaJP from './lang/ja-JP'
import koKR from './lang/ko-KR'
import deDE from './lang/de-DE'
import frFR from './lang/fr-FR'
import arSA from './lang/ar-SA'
import thTH from './lang/th-TH'
import viVN from './lang/vi-VN'

const i18n = createI18n({
  legacy: false,
  locale: 'zh-CN',
  fallbackLocale: 'en-US',
  messages: {
    'zh-CN': zhCN,
    'zh-TW': zhTW,
    'en-US': enUS,
    'ja-JP': jaJP,
    'ko-KR': koKR,
    'de-DE': deDE,
    'fr-FR': frFR,
    'ar-SA': arSA,
    'th-TH': thTH,
    'vi-VN': viVN,
  },
})

export default i18n