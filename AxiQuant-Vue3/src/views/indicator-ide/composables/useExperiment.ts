import { ref } from 'vue'
import { message } from 'ant-design-vue'
import { useI18n } from 'vue-i18n'
import {
  streamAiOptimize,
  runStructuredTune as apiStructuredTune,
  type ExperimentResult,
  type ExperimentCandidate,
} from '@/api/indicator'

export function useExperiment() {
  const { t } = useI18n()

  const experimentRunning = ref(false)
  const experimentRunKind = ref<'llm' | 'structured'>('llm')
  const experimentResult = ref<ExperimentResult | null>(null)
  const experimentCurrentRound = ref(0)
  const experimentMaxRounds = ref(3)
  const experimentProgressPct = ref(0)
  const experimentLiveHint = ref('')
  const experimentRoundScores = ref<number[]>([])
  const tuneMode = ref<'ai' | 'structured'>('structured')
  const structuredTuneMethod = ref<'grid' | 'random' | 'de' | 'tpe'>('grid')
  const disabledSweepDims = ref<string[]>([])

  let abortController: AbortController | null = null

  const hasExperimentResult = ref(false)

  function toggleSweepDimension(key: string) {
    const idx = disabledSweepDims.value.indexOf(key)
    if (idx >= 0) {
      disabledSweepDims.value = [...disabledSweepDims.value.slice(0, idx), ...disabledSweepDims.value.slice(idx + 1)]
    } else {
      disabledSweepDims.value = [...disabledSweepDims.value, key]
    }
  }

  async function runAiExperiment(payload: Record<string, unknown>) {
    experimentRunning.value = true
    experimentRunKind.value = 'llm'
    experimentCurrentRound.value = 0
    experimentProgressPct.value = 0
    experimentRoundScores.value = []
    experimentLiveHint.value = ''

    abortController = new AbortController()

    try {
      const reader = await streamAiOptimize(payload, abortController.signal)
      let buffer = ''
      let lastSseEvent = ''  // track the SSE "event:" line to detect 'done' vs 'progress'

      while (true) {
        const { done, value } = await reader.read()
        if (done) break
        buffer += value

        const lines = buffer.split('\n')
        buffer = lines.pop() || ''

        for (const line of lines) {
          // Track SSE event type: "event: progress" or "event: done"
          if (line.startsWith('event: ')) {
            lastSseEvent = line.slice(7).trim()
            continue
          }
          if (!line.startsWith('data: ')) continue
          const data = line.slice(6)
          if (data === '[DONE]') break
          try {
            const parsed = JSON.parse(data)
            // SSE "event: done" carries the full result dict (no .event key)
            if (lastSseEvent === 'done') {
              experimentResult.value = parsed as ExperimentResult
              lastSseEvent = ''
            } else {
              applyProgress(parsed)
            }
          } catch { /* skip */ }
        }
      }

      // If stream ended but result was never set (e.g. all rounds failed),
      // still mark hasResult so the panel shows the error state
      if (!experimentResult.value) {
        // Build a minimal result from accumulated round data so the panel renders
        experimentResult.value = {
          regime: null,
          generatorHints: null,
          indicatorParams: [],
          rounds: [],
          rankedStrategies: [],
          bestStrategyOutput: null,
          oosValidation: null,
          scoringWeights: null,
          experiment: { totalRounds: 0, totalCandidates: 0, globalBestScore: -1 },
        } as ExperimentResult
      }
      hasExperimentResult.value = true
    } catch (e) {
      if ((e as Error).name !== 'AbortError') {
        message.error(t('indicatorIde.backtestFailed'))
      }
    } finally {
      experimentRunning.value = false
      abortController = null
    }
  }

  async function runStructuredTune(payload: Record<string, unknown>) {
    experimentRunning.value = true
    experimentRunKind.value = 'structured'

    try {
      const result = await apiStructuredTune(payload)
      experimentResult.value = result
      hasExperimentResult.value = true
    } catch {
      message.error(t('indicatorIde.backtestFailed'))
    } finally {
      experimentRunning.value = false
    }
  }

  function applyProgress(event: Record<string, unknown>) {
    // Backend _emit sends {'event': <name>, ...data...}
    // Match the key name the backend uses
    const eventName = event.event as string

    if (eventName === 'regime') {
      const status = event.status as string
      if (status === 'running') {
        experimentLiveHint.value = t('experiment.regimeDetecting')
      } else if (status === 'done') {
        experimentLiveHint.value = ''
      }
    } else if (eventName === 'round_start') {
      experimentCurrentRound.value = event.round as number
      const maxRounds = event.maxRounds as number
      if (maxRounds) experimentMaxRounds.value = maxRounds
      experimentProgressPct.value = ((event.round as number) / experimentMaxRounds.value) * 100
      experimentLiveHint.value = t('experiment.roundRunning', { round: event.round })
    } else if (eventName === 'round_done') {
      const score = event.globalBestScore as number ?? event.best_score as number
      experimentRoundScores.value = [...experimentRoundScores.value, score]
    } else if (eventName === 'hint') {
      experimentLiveHint.value = event.message as string
    } else if (eventName === 'candidate_backtest') {
      // Individual candidate result — no UI update needed, just log
    }
  }

  function cancelExperiment() {
    abortController?.abort()
  }

  function applyCandidate(candidate: ExperimentCandidate, currentCode: string): string {
    let code = currentCode
    for (const [key, value] of Object.entries(candidate.overrides)) {
      const regex = new RegExp(`(#\\s*@strategy\\s+${key}\\s+)\\S+`, 'g')
      if (regex.test(code)) {
        code = code.replace(regex, `$1${value}`)
      } else {
        code = `# @strategy ${key} ${value}\n${code}`
      }
    }
    return code
  }

  return {
    experimentRunning,
    experimentRunKind,
    experimentResult,
    experimentCurrentRound,
    experimentMaxRounds,
    experimentProgressPct,
    experimentLiveHint,
    experimentRoundScores,
    tuneMode,
    structuredTuneMethod,
    disabledSweepDims,
    hasExperimentResult,
    toggleSweepDimension,
    runAiExperiment,
    runStructuredTune,
    cancelExperiment,
    applyCandidate,
  }
}
