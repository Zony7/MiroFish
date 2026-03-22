<template>
  <div class="diagnosis-setup-panel">
    <div class="scroll-container">
      <div class="step-card active">
        <div class="card-header">
          <div class="step-info">
            <span class="step-num">01</span>
            <span class="step-title">诊断上下文初始化</span>
          </div>
          <div class="step-status">
            <span class="badge" :class="diagnosis ? 'success' : 'processing'">
              {{ diagnosis ? '已创建' : '待创建' }}
            </span>
          </div>
        </div>

        <div class="card-content">
          <p class="api-note">POST /api/diagnosis/create</p>
          <p class="description">
            基于当前项目材料和已构建图谱，整理故障标题、诊断目标和补充 dossier，形成一次可复用的 diagnosis 上下文。
          </p>

          <div class="stats-grid">
            <div class="stat-card">
              <span class="stat-value">{{ projectData?.project_id || '--' }}</span>
              <span class="stat-label">Project ID</span>
            </div>
            <div class="stat-card">
              <span class="stat-value">{{ projectData?.graph_id || '--' }}</span>
              <span class="stat-label">Graph ID</span>
            </div>
            <div class="stat-card">
              <span class="stat-value">{{ graphStats.nodes }}</span>
              <span class="stat-label">图谱节点</span>
            </div>
            <div class="stat-card">
              <span class="stat-value">{{ graphStats.edges }}</span>
              <span class="stat-label">图谱关系</span>
            </div>
          </div>

          <div class="form-grid">
            <label class="field">
              <span class="field-label">事件标题</span>
              <input
                class="text-input"
                type="text"
                :value="draft.incidentTitle"
                placeholder="例如：阿里云订单链路故障：Redis 超时回归"
                @input="updateField('incidentTitle', $event.target.value)"
              />
            </label>

            <label class="field">
              <span class="field-label">诊断目标</span>
              <textarea
                class="text-area"
                :value="draft.diagnosisGoal"
                rows="4"
                placeholder="例如：判断严重度、给出根因候选，并预测未来 30 分钟影响扩散趋势。"
                @input="updateField('diagnosisGoal', $event.target.value)"
              ></textarea>
            </label>

            <label class="field">
              <span class="field-label">故障摘要</span>
              <textarea
                class="text-area"
                :value="draft.incidentSummary"
                rows="5"
                placeholder="简述当前故障影响、范围、时间窗口和关键信号。"
                @input="updateField('incidentSummary', $event.target.value)"
              ></textarea>
            </label>

            <label class="field">
              <span class="field-label">补充 Dossier（可选）</span>
              <textarea
                class="text-area code-area"
                :value="draft.dossierMarkdown"
                rows="12"
                placeholder="# 事件摘要\n\n## 影响范围\n- ...\n\n## 时间线\n- 10:24 发布配置\n- 10:29 错误率升高"
                @input="updateField('dossierMarkdown', $event.target.value)"
              ></textarea>
            </label>
          </div>

          <div v-if="diagnosis" class="info-card">
            <div class="info-row">
              <span class="info-label">Diagnosis ID</span>
              <span class="info-value mono">{{ diagnosis.diagnosis_id }}</span>
            </div>
            <div class="info-row">
              <span class="info-label">状态</span>
              <span class="info-value">{{ diagnosis.status }} / {{ diagnosis.stage }}</span>
            </div>
            <div class="info-row">
              <span class="info-label">上下文模式</span>
              <span class="info-value">{{ diagnosis.context_mode }}</span>
            </div>
          </div>

          <div class="actions-row">
            <button class="secondary-btn" @click="$emit('go-back')">返回上一步</button>
            <button
              class="primary-btn"
              :disabled="creatingDiagnosis || !projectData?.graph_id"
              @click="$emit('create-diagnosis')"
            >
              <span v-if="creatingDiagnosis" class="spinner-sm"></span>
              {{ creatingDiagnosis ? '创建中...' : diagnosis ? '更新诊断上下文' : '创建诊断上下文' }}
            </button>
            <button
              class="next-btn"
              :disabled="!diagnosis"
              @click="$emit('next-step')"
            >
              进入诊断执行 →
            </button>
          </div>
        </div>
      </div>
    </div>

    <div class="system-logs">
      <div class="log-header">
        <span class="log-title">DIAGNOSIS CONTEXT</span>
        <span class="log-id">{{ diagnosis?.diagnosis_id || 'NO_DIAGNOSIS' }}</span>
      </div>
      <div class="hint-list">
        <div class="hint-item">图谱已构建时，diagnosis 会自动使用 `project_id + graph_id` 拉取上下文。</div>
        <div class="hint-item">补充 dossier 只用于增强证据，不会替代原始项目材料。</div>
        <div class="hint-item">保持标题、摘要、目标明确，能明显提升报告可读性。</div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  projectData: { type: Object, default: null },
  graphData: { type: Object, default: null },
  draft: { type: Object, required: true },
  diagnosis: { type: Object, default: null },
  creatingDiagnosis: { type: Boolean, default: false }
})

const emit = defineEmits(['update-draft', 'create-diagnosis', 'next-step', 'go-back'])

const graphStats = computed(() => ({
  nodes: props.graphData?.node_count || props.graphData?.nodes?.length || 0,
  edges: props.graphData?.edge_count || props.graphData?.edges?.length || 0
}))

const updateField = (key, value) => {
  emit('update-draft', {
    ...props.draft,
    [key]: value
  })
}
</script>

<style scoped>
.diagnosis-setup-panel {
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
}

.step-card {
  background: #fff;
  border-radius: 8px;
  padding: 20px;
  border: 1px solid #e8e8e8;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.04);
}

.step-card.active {
  border-color: #ff5722;
  box-shadow: 0 8px 20px rgba(255, 87, 34, 0.08);
}

.card-header,
.step-info,
.step-status,
.actions-row,
.info-row,
.log-header {
  display: flex;
  align-items: center;
}

.card-header {
  justify-content: space-between;
  margin-bottom: 16px;
}

.step-info {
  gap: 12px;
}

.step-num {
  font-family: 'JetBrains Mono', monospace;
  color: #999;
  font-weight: 700;
}

.step-title,
.log-title {
  font-weight: 700;
  color: #111;
}

.badge {
  padding: 5px 10px;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 700;
}

.badge.success {
  background: #edf8f0;
  color: #1f7a39;
}

.badge.processing {
  background: #fff0ea;
  color: #d9480f;
}

.api-note {
  margin: 0 0 8px;
  font-family: 'JetBrains Mono', monospace;
  font-size: 12px;
  color: #777;
}

.description {
  margin: 0 0 18px;
  color: #555;
  line-height: 1.7;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 12px;
  margin-bottom: 18px;
}

.stat-card {
  background: #111;
  color: #fff;
  border-radius: 8px;
  padding: 14px;
  min-height: 78px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}

.stat-value {
  font-family: 'JetBrains Mono', monospace;
  font-size: 13px;
  word-break: break-all;
}

.stat-label {
  color: rgba(255, 255, 255, 0.72);
  font-size: 12px;
}

.form-grid {
  display: grid;
  gap: 16px;
}

.field {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.field-label {
  font-size: 12px;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  color: #777;
  font-weight: 700;
}

.text-input,
.text-area {
  width: 100%;
  border: 1px solid #dedede;
  border-radius: 8px;
  padding: 12px 14px;
  background: #fff;
  font: inherit;
  color: #111;
  resize: vertical;
  box-sizing: border-box;
}

.text-input:focus,
.text-area:focus {
  outline: none;
  border-color: #ff5722;
  box-shadow: 0 0 0 3px rgba(255, 87, 34, 0.1);
}

.code-area {
  font-family: 'JetBrains Mono', monospace;
  font-size: 13px;
  line-height: 1.6;
}

.info-card {
  margin-top: 18px;
  background: #f6f6f6;
  border-radius: 8px;
  padding: 14px;
  border: 1px solid #ebebeb;
}

.info-row {
  justify-content: space-between;
  gap: 16px;
  padding: 6px 0;
  border-bottom: 1px solid #ececec;
}

.info-row:last-child {
  border-bottom: none;
}

.info-label {
  color: #777;
  font-size: 13px;
}

.info-value {
  color: #111;
  text-align: right;
  word-break: break-all;
}

.mono,
.log-id {
  font-family: 'JetBrains Mono', monospace;
}

.actions-row {
  justify-content: flex-end;
  gap: 12px;
  margin-top: 20px;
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
  transition: transform 0.2s ease, opacity 0.2s ease, background 0.2s ease;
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

.system-logs {
  border-top: 1px solid #ececec;
  background: #fff;
  padding: 14px 24px 18px;
}

.log-header {
  justify-content: space-between;
  margin-bottom: 10px;
}

.log-id {
  color: #888;
  font-size: 12px;
}

.hint-list {
  display: grid;
  gap: 8px;
}

.hint-item {
  font-size: 13px;
  color: #555;
  line-height: 1.6;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

@media (max-width: 1100px) {
  .stats-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
</style>
