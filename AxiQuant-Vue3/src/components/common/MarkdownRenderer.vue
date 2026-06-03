<template>
  <div class="markdown-renderer" v-html="renderedContent"></div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { Marked } from 'marked'
import { markedHighlight } from 'marked-highlight'
import hljs from 'highlight.js'

const marked = new Marked(
  markedHighlight({
    highlight(code: string, lang: string): string {
      if (lang && hljs.getLanguage(lang)) {
        return hljs.highlight(code, { language: lang }).value
      }
      return hljs.highlightAuto(code).value
    },
  }),
)

marked.setOptions({
  breaks: true,
  gfm: true,
})

const props = defineProps<{
  content: string
}>()

const renderedContent = computed(() => {
  if (!props.content) return ''
  return marked.parse(props.content) as string
})
</script>

<style>
.markdown-renderer {
  line-height: 1.7;
  word-break: break-word;
  color: var(--color-foreground);
}

.markdown-renderer h1,
.markdown-renderer h2,
.markdown-renderer h3,
.markdown-renderer h4,
.markdown-renderer h5,
.markdown-renderer h6 {
  margin: 16px 0 8px;
  font-weight: 600;
  line-height: 1.4;
  color: var(--color-foreground);
}

.markdown-renderer h1 { font-size: 20px; }
.markdown-renderer h2 { font-size: 18px; }
.markdown-renderer h3 { font-size: 16px; }

.markdown-renderer p {
  margin: 8px 0;
  color: var(--color-foreground);
}

.markdown-renderer code {
  background: var(--color-muted);
  color: var(--color-foreground);
  padding: 2px 6px;
  border-radius: 3px;
  font-size: 13px;
  font-family: 'SF Mono', 'Fira Code', Consolas, monospace;
}

.markdown-renderer pre {
  background: #1e1e1e;
  color: #d4d4d4;
  padding: 16px;
  border-radius: 6px;
  overflow-x: auto;
  margin: 12px 0;
  font-size: 13px;
  line-height: 1.5;
}

.markdown-renderer pre code {
  background: none;
  padding: 0;
  color: inherit;
  font-size: inherit;
}

.markdown-renderer table {
  border-collapse: collapse;
  width: 100%;
  margin: 12px 0;
}

.markdown-renderer th,
.markdown-renderer td {
  border: 1px solid var(--color-border);
  padding: 8px 12px;
  text-align: left;
}

.markdown-renderer th {
  background: var(--color-muted);
  color: var(--color-foreground);
  font-weight: 600;
}

.markdown-renderer ul,
.markdown-renderer ol {
  padding-left: 24px;
  margin: 8px 0;
}

.markdown-renderer li {
  margin: 4px 0;
}

.markdown-renderer blockquote {
  border-left: 4px solid var(--color-primary);
  padding: 4px 16px;
  margin: 12px 0;
  background: var(--color-active);
  color: var(--color-muted-foreground);
}

.markdown-renderer a {
  color: var(--color-primary);
  text-decoration: none;
}

.markdown-renderer a:hover {
  text-decoration: underline;
}

.markdown-renderer hr {
  border: none;
  border-top: 1px solid var(--color-border);
  margin: 16px 0;
}

.markdown-renderer img {
  max-width: 100%;
  border-radius: 4px;
}
</style>