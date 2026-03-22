<template>
  <div class="diagnosis-run-panel">
    <div class="scroll-container">
      <div class="step-card">
        <div class="card-header">
          <div class="step-info">
            <span class="step-num">01</span>
            <span class="step-title">启动诊断任务</span>
          </div>
          <span class="status-pill" :class="statusClass">{{ diagnosis?.status || 'not_created' }}</span>
        </div>

        <div v-if="diagnosis" class="card-content">
          <div class="info-grid">
            <div class="info-item">
              <span class="label">Diagnosis ID</span>
              <span class="value mono">{{ diagnosis.diagnosis_id }}</span>
            </div>
            <div class="info-item">
              <span class="label">Graph ID</span>
              <span class="value mono">{{ diagnosis.graph_id || '--' }}</span>
            </div>
            <div class="info-item">
              <span class="label">阶段</span>
              <span class="value">{{ diagnosis.stage || '--' }}</span>
            </div>
            <div class="info-item">
              <span class="label">证据数</span>
              <span class="value">{{ diagnosis.evidence_count || 0 }}</span>
            </div>
          </div>

          <div class="progress-block">
            <div class="progress-head">
              <span>执行进度</span>
              <span class="mono">{{ task?.progress || (diagnosis.status === 'completed' ? 100 : 0) }}%</span>
            </div>
            <div class="progress-track">
              <div class="progress-fill" :style="{ width: `${task?.progress || (diagnosis.status === 'completed' ? 100 : 0)}%` }"></div>
            </div>
            <div class="progress-message">{{ task?.message || diagnosis.impact_summary || '等待启动 diagnosis runner' }}</div>
          </div>

          <div class="actions-row">
            <button class="secondary-btn" @click="$emit('go-back')">返回上下文</button>
            <button
              v-if="diagnosis.status !== 'completed'"
              class="primary-btn"
              :disabled="startingDiagnosis || diagnosis.status === 'running'"
              @click="$emit('start-diagnosis')"
            >
              <span v-if="startingDiagnosis" class="spinner-sm"></span>
              {{ diagnosis.status === 'running' ? '诊断执行中...' : startingDiagnosis ? '启动中...' : '启动诊断' }}
            </button>
            <button
              class="next-btn"
              :disabled="diagnosis.status !== 'completed'"
              @click="$emit('next-step')"
            >
              查看 RCA 报告 →
            </button>
          </div>
        </div>

        <div v-else class="empty-state">
          请先在上一步创建 diagnosis 上下文。
        </div>
      </div>

      <div class="insight-grid">
        <div class="step-card insight-card">
          <div class="mini-title">严重度演化</div>
          <div class="severity-row">
            <div class="severity-card">
              <span class="severity-label">当前</span>
              <span class="severity-value" :class="severityClass(diagnosis?.current_severity)">{{ diagnosis?.current_severity || '--' }}</span>
            </div>
            <div class="severity-card">
              <span class="severity-label">15m</span>
              <span class="severity-value" :class="severityClass(diagnosis?.predicted_severity_15m)">{{ diagnosis?.predicted_severity_15m || '--' }}</span>
            </div>
            <div class="severity-card">
              <span class="severity-label">30m</span>
              <span class="severity-value" :class="severityClass(diagnosis?.predicted_severity_30m)">{{ diagnosis?.predicted_severity_30m || '--' }}</span>
            </div>
          </div>
          <p class="impact-summary">{{ diagnosis?.impact_summary || 'Diagnosis 完成后会在这里显示影响面摘要。' }}</p>
        </div>

        <div class="step-card insight-card">
          <div class="mini-title">Top 根因候选</div>
          <div v-if="diagnosis?.top_root_causes?.length" class="root-causes">
            <div v-for="item in diagnosis.top_root_causes" :key="item.rank" class="cause-card">
              <div class="cause-head">
                <span class="cause-rank">#{{ item.rank }}</span>
                <span class="cause-confidence">{{ formatConfidence(item.confidence) }}</span>
              </div>
              <div class="cause-title">{{ item.title }}</div>
              <div class="cause-desc">{{ item.evidence_summary }}</div>
            </div>
          </div>
          <div v-else class="empty-substate">诊断运行后会展示候选根因排序。</div>
        </div>
      </div>
    </div>

    <div class="system-logs">
      <div class="log-header">
        <span class="log-title">RCA MONITOR</span>
        <span class="log-id">{{ task?.task_id || diagnosis?.task_id || 'NO_TASK' }}</span>
      </div>
      <div class="log-list">
        <div v-for="(log, idx) in recentLogs" :key="idx" class="log-line">
          <span class="log-time">{{ log.time }}</span>
          <span class="log-msg">{{ log.msg }}</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  diagnosis: { type: Object, default: null },
  task: { type: Object, default: null },
  startingDiagnosis: { type: Boolean, default: false },
  systemLogs: { type: Array, default: () => [] }
})

defineEmits(['start-diagnosis', 'next-step', 'go-back'])

const recentLogs = computed(() => props.systemLogs.slice(-10).reverse())

const statusClass = computed(() => {
  if (!props.diagnosis) return 'pending'
  if (props.diagnosis.status === 'completed') return 'success'
  if (props.diagnosis.status === 'running') return 'processing'
  if (props.diagnosis.status === 'failed') return 'danger'
  return 'pending'
})

const severityClass = (severity) => {
  if (severity === 'P1') return 'sev-p1'
  if (severity === 'P2') return 'sev-p2'
  if (severity === 'P3') return 'sev-p3'
  return 'sev-p4'
}

const formatConfidence = (value) => {
  if (typeof value !== 'number') return '--'
  return `${Math.round(value * 100)}%`
}
</script>

<style scoped>
.diagnosis-run-panel {
  height: 100%;
  background: #fafafa;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.scroll-container {
  flex: 1;
  overflow-y: auto;
  padding: 24px;
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.step-card {
  background: #fff;
  border-radius: 8px;
  border: 1px solid #e8e8e8;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.04);
  padding: 20px;
}

.card-header,
.step-info,
.progress-head,
.actions-row,
.log-header,
.cause-head {
  display: flex;
  align-items: center;
}

.card-header,
.progress-head,
.log-header,
.cause-head {
  justify-content: space-between;
}

.step-info {
  gap: 12px;
}

.step-num,
.mono,
.log-id,
.cause-rank {
  font-family: 'JetBrains Mono', monospace;
}

.step-num {
  color: #999;
  font-weight: 700;
}

.step-title,
.log-title,
.mini-title {
  font-weight: 700;
  color: #111;
}

.status-pill {
  padding: 6px 10px;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 700;
  text-transform: uppercase;
}

.status-pill.success {
  background: #edf8f0;
  color: #1f7a39;
}

.status-pill.processing {
  background: #fff0ea;
  color: #d9480f;
}

.status-pill.pending {
  background: #f2f2f2;
  color: #666;
}

.status-pill.danger {
  background: #fff1f0;
  color: #cf1322;
}

.info-grid,
.severity-row,
.insight-grid {
  display: grid;
  gap: 12px;
}

.info-grid {
  grid-template-columns: repeat(4, minmax(0, 1fr));
  margin-bottom: 18px;
}

.info-item,
.severity-card {
  border: 1px solid #ededed;
  border-radius: 8px;
  padding: 14px;
  background: #fafafa;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.label,
.severity-label {
  color: #777;
  font-size: 12px;
  text-transform: uppercase;
  letter-spacing: 0.04em;
}

.value {
  color: #111;
  word-break: break-all;
}

.progress-block {
  margin-bottom: 18px;
}

.progress-track {
  width: 100%;
  height: 10px;
  border-radius: 999px;
  background: #ececec;
  overflow: hidden;
  margin: 8px 0 10px;
}

.progress-fill {
  height: 100%;
  background: linear-gradient(90deg, #ff5722, #ff8a50);
  transition: width 0.3s ease;
}

.progress-message,
.impact-summary,
.cause-desc,
.empty-state,
.empty-substate {
  color: #555;
  line-height: 1.7;
}

.actions-row {
  gap: 12px;
  justify-content: flex-end;
  flex-wrap: wrap;
}

.secondary-btn,
.primary-btn,
.next-btn {
  border: none;
  border-radius: 8px;
  padding: 12px 16px;
  cursor: pointer;
  font-weight: 700;
}

.secondary-btn {
  background: #efefef;
  color: #222;
}

.primary-btn {
  background: #111;
  color: #fff;
}

.next-btn {
  background: #ff5722;
  color: #fff;
}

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

.insight-grid {
  grid-template-columns: 1.1fr 1.4fr;
}

.root-causes {
  display: grid;
  gap: 10px;
}

.cause-card {
  border: 1px solid #ededed;
  border-radius: 8px;
  padding: 14px;
  background: #fafafa;
}

.cause-confidence {
  color: #ff5722;
  font-weight: 700;
}

.cause-title {
  margin: 10px 0 6px;
  font-weight: 700;
  color: #111;
}

.severity-row {
  grid-template-columns: repeat(3, minmax(0, 1fr));
  margin-bottom: 12px;
}

.severity-value {
  font-size: 22px;
  font-weight: 800;
}

.sev-p1 { color: #cf1322; }
.sev-p2 { color: #d46b08; }
.sev-p3 { color: #1d39c4; }
.sev-p4 { color: #389e0d; }

.system-logs {
  border-top: 1px solid #ececec;
  background: #fff;
  padding: 14px 24px 18px;
}

.log-list {
  display: grid;
  gap: 6px;
  max-height: 140px;
  overflow-y: auto;
}

.log-line {
  display: grid;
  grid-template-columns: 110px 1fr;
  gap: 12px;
  font-size: 12px;
}

.log-time {
  color: #999;
  font-family: 'JetBrains Mono', monospace;
}

.log-msg {
  color: #444;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

@media (max-width: 1100px) {
  .info-grid,
  .insight-grid {
    grid-template-columns: 1fr;
  }
}
</style>
