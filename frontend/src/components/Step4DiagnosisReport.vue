<template>
  <div class="diagnosis-report-panel">
    <div class="toolbar">
      <div class="toolbar-left">
        <span class="toolbar-tag">RCA REPORT</span>
        <span class="toolbar-id mono">{{ diagnosis?.diagnosis_id || 'NO_DIAGNOSIS' }}</span>
      </div>
      <div class="toolbar-actions">
        <button class="secondary-btn" @click="$emit('go-back')">返回执行面板</button>
        <button
          class="primary-btn"
          :disabled="reportBuilding || !diagnosis"
          @click="$emit('build-report')"
        >
          <span v-if="reportBuilding" class="spinner-sm"></span>
          {{ reportBuilding ? '生成中...' : reportContent ? '重新生成报告' : '生成 RCA 报告' }}
        </button>
        <button
          class="next-btn"
          :disabled="!reportContent"
          @click="$emit('next-step')"
        >
          查看工件 →
        </button>
      </div>
    </div>

    <div class="report-grid">
      <div class="summary-pane">
        <div class="summary-card">
          <div class="summary-title">事件</div>
          <div class="summary-value">{{ diagnosis?.incident_title || '未命名故障' }}</div>
          <p class="summary-text">{{ diagnosis?.incident_summary || '尚未提供事件摘要。' }}</p>
        </div>

        <div class="summary-card">
          <div class="summary-title">严重度</div>
          <div class="severity-line">
            <span class="severity-chip current" :class="severityClass(diagnosis?.current_severity)">当前 {{ diagnosis?.current_severity || '--' }}</span>
            <span class="severity-chip" :class="severityClass(diagnosis?.predicted_severity_15m)">15m {{ diagnosis?.predicted_severity_15m || '--' }}</span>
            <span class="severity-chip" :class="severityClass(diagnosis?.predicted_severity_30m)">30m {{ diagnosis?.predicted_severity_30m || '--' }}</span>
          </div>
          <p class="summary-text">{{ diagnosis?.impact_summary || '诊断完成后会在此展示影响摘要。' }}</p>
        </div>

        <div class="summary-card">
          <div class="summary-title">Top 根因候选</div>
          <div v-if="diagnosis?.top_root_causes?.length" class="cause-list">
            <div v-for="item in diagnosis.top_root_causes.slice(0, 3)" :key="item.rank" class="cause-item">
              <div class="cause-head">
                <span class="rank mono">#{{ item.rank }}</span>
                <span class="confidence">{{ formatConfidence(item.confidence) }}</span>
              </div>
              <div class="cause-name">{{ item.title }}</div>
            </div>
          </div>
          <div v-else class="empty-substate">暂无候选根因。</div>
        </div>
      </div>

      <div class="report-pane">
        <div v-if="reportContent" class="report-content" v-html="renderMarkdown(reportContent)"></div>
        <div v-else class="empty-state">
          <div class="empty-icon">▣</div>
          <div class="empty-title">报告尚未生成</div>
          <div class="empty-desc">完成 diagnosis 后，在这里生成面向值班与复盘使用的 RCA Markdown 报告。</div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
const props = defineProps({
  diagnosis: { type: Object, default: null },
  reportContent: { type: String, default: '' },
  reportBuilding: { type: Boolean, default: false }
})

defineEmits(['build-report', 'next-step', 'go-back'])

const formatConfidence = (value) => {
  if (typeof value !== 'number') return '--'
  return `${Math.round(value * 100)}%`
}

const severityClass = (severity) => {
  if (severity === 'P1') return 'sev-p1'
  if (severity === 'P2') return 'sev-p2'
  if (severity === 'P3') return 'sev-p3'
  return 'sev-p4'
}

const escapeHtml = (content) =>
  content
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')

const renderMarkdown = (content) => {
  if (!content) return ''

  let html = escapeHtml(content)
  html = html.replace(/```(\w*)\n([\s\S]*?)```/g, '<pre class="code-block"><code>$2</code></pre>')
  html = html.replace(/`([^`]+)`/g, '<code class="inline-code">$1</code>')
  html = html.replace(/^#### (.+)$/gm, '<h5 class="md-h5">$1</h5>')
  html = html.replace(/^### (.+)$/gm, '<h4 class="md-h4">$1</h4>')
  html = html.replace(/^## (.+)$/gm, '<h3 class="md-h3">$1</h3>')
  html = html.replace(/^# (.+)$/gm, '<h2 class="md-h2">$1</h2>')
  html = html.replace(/^> (.+)$/gm, '<blockquote class="md-quote">$1</blockquote>')
  html = html.replace(/^(\s*)- (.+)$/gm, '<li class="md-li">$2</li>')
  html = html.replace(/^(\d+)\. (.+)$/gm, '<li class="md-oli">$2</li>')
  html = html.replace(/(<li class="md-li">.*?<\/li>\s*)+/g, '<ul class="md-ul">$&</ul>')
  html = html.replace(/(<li class="md-oli">.*?<\/li>\s*)+/g, '<ol class="md-ol">$&</ol>')
  html = html.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
  html = html.replace(/\*(.+?)\*/g, '<em>$1</em>')
  html = html.replace(/\n\n/g, '</p><p>')
  html = `<p>${html}</p>`
  html = html.replace(/<p><\/p>/g, '')
  html = html.replace(/<p>(<(h\d|ul|ol|pre|blockquote))/g, '$1')
  html = html.replace(/(<\/(h\d|ul|ol|pre|blockquote)>)<\/p>/g, '$1')
  return html
}
</script>

<style scoped>
.diagnosis-report-panel {
  height: 100%;
  background: #fafafa;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.toolbar,
.toolbar-left,
.toolbar-actions,
.severity-line,
.cause-head {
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
.mono,
.rank {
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
.primary-btn,
.next-btn {
  border: none;
  border-radius: 8px;
  padding: 10px 14px;
  font-weight: 700;
  cursor: pointer;
}

.secondary-btn { background: #efefef; color: #222; }
.primary-btn { background: #111; color: #fff; }
.next-btn { background: #ff5722; color: #fff; }

button:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.spinner-sm {
  width: 14px;
  height: 14px;
  border: 2px solid rgba(255, 255, 255, 0.3);
  border-top-color: #fff;
  border-radius: 50%;
  display: inline-block;
  animation: spin 0.9s linear infinite;
  vertical-align: middle;
  margin-right: 8px;
}

.report-grid {
  flex: 1;
  min-height: 0;
  display: grid;
  grid-template-columns: 360px 1fr;
}

.summary-pane,
.report-pane {
  min-height: 0;
}

.summary-pane {
  border-right: 1px solid #ececec;
  background: #fff;
  padding: 20px;
  overflow-y: auto;
  display: grid;
  gap: 16px;
}

.summary-card {
  border: 1px solid #ececec;
  border-radius: 10px;
  padding: 16px;
  background: #fafafa;
}

.summary-title {
  font-size: 12px;
  color: #777;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  margin-bottom: 10px;
}

.summary-value,
.cause-name {
  font-weight: 700;
  color: #111;
}

.summary-text {
  margin: 10px 0 0;
  color: #555;
  line-height: 1.7;
}

.severity-line {
  gap: 8px;
  flex-wrap: wrap;
}

.severity-chip {
  border-radius: 999px;
  padding: 6px 10px;
  font-size: 12px;
  font-weight: 700;
  background: #f0f0f0;
}

.sev-p1 { background: #fff1f0; color: #cf1322; }
.sev-p2 { background: #fff7e6; color: #d46b08; }
.sev-p3 { background: #e6f4ff; color: #1d39c4; }
.sev-p4 { background: #f6ffed; color: #389e0d; }

.cause-list {
  display: grid;
  gap: 12px;
}

.cause-item {
  border-top: 1px solid #ebebeb;
  padding-top: 12px;
}

.cause-item:first-child {
  border-top: none;
  padding-top: 0;
}

.confidence {
  color: #ff5722;
  font-weight: 700;
}

.report-pane {
  overflow-y: auto;
  padding: 28px;
  background: #fcfcfc;
}

.report-content {
  background: #fff;
  border: 1px solid #ececec;
  border-radius: 14px;
  padding: 32px;
  max-width: 920px;
  margin: 0 auto;
  line-height: 1.8;
  color: #222;
  box-shadow: 0 12px 30px rgba(0, 0, 0, 0.05);
}

.empty-state {
  max-width: 680px;
  margin: 80px auto;
  text-align: center;
  color: #666;
}

.empty-icon {
  font-size: 42px;
  margin-bottom: 16px;
  color: #ff5722;
}

.empty-title {
  font-size: 22px;
  font-weight: 700;
  color: #111;
  margin-bottom: 10px;
}

.empty-desc {
  line-height: 1.8;
}

:deep(.md-h2),
:deep(.md-h3),
:deep(.md-h4),
:deep(.md-h5) {
  color: #111;
  margin: 1.2em 0 0.6em;
}

:deep(.md-quote) {
  border-left: 3px solid #ff5722;
  padding-left: 14px;
  color: #555;
  margin: 1em 0;
}

:deep(.md-ul),
:deep(.md-ol) {
  padding-left: 22px;
  margin: 0.8em 0;
}

:deep(.inline-code) {
  background: #f5f5f5;
  padding: 2px 6px;
  border-radius: 4px;
  font-family: 'JetBrains Mono', monospace;
}

:deep(.code-block) {
  background: #111;
  color: #f5f5f5;
  border-radius: 10px;
  padding: 16px;
  overflow-x: auto;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

@media (max-width: 1100px) {
  .report-grid {
    grid-template-columns: 1fr;
  }
}
</style>
