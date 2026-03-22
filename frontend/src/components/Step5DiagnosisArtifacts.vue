<template>
  <div class="diagnosis-artifacts-panel">
    <div class="toolbar">
      <div class="toolbar-left">
        <span class="toolbar-tag">DIAGNOSIS ARTIFACTS</span>
        <span class="toolbar-id mono">{{ diagnosis?.diagnosis_id || 'NO_DIAGNOSIS' }}</span>
      </div>
      <div class="toolbar-actions">
        <button class="secondary-btn" @click="$emit('go-back')">返回报告</button>
        <button class="secondary-btn" :disabled="!reportContent" @click="downloadReport">下载 Markdown</button>
        <button class="primary-btn" :disabled="!diagnosis?.diagnosis_id" @click="openWorkbench">打开诊断调试台</button>
      </div>
    </div>

    <div class="content-grid">
      <div class="overview-column">
        <div class="overview-card">
          <div class="card-title">诊断结果摘要</div>
          <div class="summary-line">
            <span class="label">当前严重度</span>
            <span class="value" :class="severityClass(diagnosis?.current_severity)">{{ diagnosis?.current_severity || '--' }}</span>
          </div>
          <div class="summary-line">
            <span class="label">证据条数</span>
            <span class="value">{{ evidenceCount }}</span>
          </div>
          <div class="summary-line">
            <span class="label">根因候选</span>
            <span class="value">{{ hypothesisCount }}</span>
          </div>
          <div class="summary-line">
            <span class="label">上下文模式</span>
            <span class="value mono">{{ diagnosis?.context_mode || '--' }}</span>
          </div>
        </div>

        <div class="overview-card">
          <div class="card-title">推荐后续动作</div>
          <ul class="action-list">
            <li>先核对 Top1 候选对应的变更窗口、依赖资源和核心指标。</li>
            <li>把 `evidence.json` 和 `hypotheses.json` 接到你们自己的值班台或工单系统。</li>
            <li>如需更强解释性，再叠加结构化 CloudMonitor / ARMS / SLS 证据。</li>
          </ul>
        </div>
      </div>

      <div class="artifact-column">
        <div
          v-for="item in artifactCards"
          :key="item.key"
          class="artifact-card"
        >
          <div class="artifact-head">
            <div>
              <div class="artifact-title">{{ item.title }}</div>
              <div class="artifact-subtitle">{{ item.subtitle }}</div>
            </div>
          </div>
          <pre class="artifact-content">{{ item.content }}</pre>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'

const props = defineProps({
  diagnosis: { type: Object, default: null },
  artifacts: { type: Object, default: () => ({}) },
  reportContent: { type: String, default: '' }
})

defineEmits(['go-back'])

const router = useRouter()

const evidenceCount = computed(() => props.artifacts?.evidence?.items?.length || props.diagnosis?.evidence_count || 0)
const hypothesisCount = computed(() => props.artifacts?.hypotheses?.items?.length || props.diagnosis?.hypothesis_count || 0)

const pretty = (value) => {
  if (!value) return '暂无数据'
  if (typeof value === 'string') return value
  try {
    return JSON.stringify(value, null, 2)
  } catch {
    return String(value)
  }
}

const artifactCards = computed(() => [
  {
    key: 'severity',
    title: 'severity.json',
    subtitle: '严重度与趋势',
    content: pretty(props.artifacts?.severity)
  },
  {
    key: 'hypotheses',
    title: 'hypotheses.json',
    subtitle: '根因候选排序',
    content: pretty(props.artifacts?.hypotheses)
  },
  {
    key: 'evidence',
    title: 'evidence.json',
    subtitle: '关键证据清单',
    content: pretty(props.artifacts?.evidence)
  },
  {
    key: 'analysisPlan',
    title: 'analysis_plan.json',
    subtitle: '分析计划',
    content: pretty(props.artifacts?.analysisPlan)
  },
  {
    key: 'incidentDossier',
    title: 'incident_dossier.json',
    subtitle: '补充 dossier',
    content: pretty(props.artifacts?.incidentDossier)
  }
])

const severityClass = (severity) => {
  if (severity === 'P1') return 'sev-p1'
  if (severity === 'P2') return 'sev-p2'
  if (severity === 'P3') return 'sev-p3'
  return 'sev-p4'
}

const downloadReport = () => {
  if (!props.reportContent) return
  const blob = new Blob([props.reportContent], { type: 'text/markdown;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = `${props.diagnosis?.diagnosis_id || 'diagnosis-report'}.md`
  link.click()
  URL.revokeObjectURL(url)
}

const openWorkbench = () => {
  if (!props.diagnosis?.diagnosis_id) return
  router.push({ name: 'Diagnosis', params: { diagnosisId: props.diagnosis.diagnosis_id } })
}
</script>

<style scoped>
.diagnosis-artifacts-panel {
  height: 100%;
  background: #fafafa;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.toolbar,
.toolbar-left,
.toolbar-actions,
.summary-line,
.artifact-head {
  display: flex;
  align-items: center;
}

.toolbar {
  justify-content: space-between;
  gap: 12px;
  padding: 18px 24px;
  border-bottom: 1px solid #ececec;
  background: #fff;
  flex-wrap: wrap;
}

.toolbar-left,
.toolbar-actions {
  gap: 12px;
}

.toolbar-tag,
.mono {
  font-family: 'JetBrains Mono', monospace;
}

.toolbar-tag {
  color: #ff5722;
  font-size: 12px;
  font-weight: 700;
}

.toolbar-id {
  color: #777;
  font-size: 12px;
}

.secondary-btn,
.primary-btn {
  border: none;
  border-radius: 8px;
  padding: 10px 14px;
  font-weight: 700;
  cursor: pointer;
}

.secondary-btn {
  background: #efefef;
  color: #222;
}

.primary-btn {
  background: #111;
  color: #fff;
}

button:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.content-grid {
  flex: 1;
  min-height: 0;
  display: grid;
  grid-template-columns: 320px 1fr;
}

.overview-column,
.artifact-column {
  min-height: 0;
  overflow-y: auto;
}

.overview-column {
  padding: 20px;
  border-right: 1px solid #ececec;
  background: #fff;
  display: grid;
  gap: 16px;
  align-content: start;
}

.overview-card,
.artifact-card {
  background: #fff;
  border: 1px solid #ececec;
  border-radius: 10px;
  padding: 16px;
}

.card-title,
.artifact-title {
  font-weight: 700;
  color: #111;
}

.summary-line {
  justify-content: space-between;
  gap: 16px;
  padding: 10px 0;
  border-bottom: 1px solid #f0f0f0;
}

.summary-line:last-child {
  border-bottom: none;
}

.label {
  color: #777;
  font-size: 13px;
}

.value {
  color: #111;
  font-weight: 700;
}

.sev-p1 { color: #cf1322; }
.sev-p2 { color: #d46b08; }
.sev-p3 { color: #1d39c4; }
.sev-p4 { color: #389e0d; }

.action-list {
  margin: 10px 0 0;
  padding-left: 18px;
  color: #555;
  line-height: 1.8;
}

.artifact-column {
  padding: 20px;
  background: #fcfcfc;
  display: grid;
  gap: 16px;
  align-content: start;
}

.artifact-subtitle {
  margin-top: 4px;
  color: #777;
  font-size: 12px;
}

.artifact-content {
  margin: 12px 0 0;
  padding: 14px;
  background: #111;
  color: #f5f5f5;
  border-radius: 8px;
  overflow-x: auto;
  font-size: 12px;
  line-height: 1.6;
  font-family: 'JetBrains Mono', monospace;
}

@media (max-width: 1100px) {
  .content-grid {
    grid-template-columns: 1fr;
  }
}
</style>
