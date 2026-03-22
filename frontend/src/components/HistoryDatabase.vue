<template>
  <section class="history-database">
    <div class="section-header">
      <div class="section-line"></div>
      <span class="section-title">诊断记录</span>
      <div class="section-line"></div>
    </div>

    <div class="section-summary">
      <div class="summary-card">
        <span class="summary-value">{{ historyItems.length }}</span>
        <span class="summary-label">故障项目</span>
      </div>
      <div class="summary-card">
        <span class="summary-value">{{ completedCount }}</span>
        <span class="summary-label">已完成 diagnosis</span>
      </div>
      <div class="summary-card">
        <span class="summary-value">{{ graphReadyCount }}</span>
        <span class="summary-label">图谱已完成</span>
      </div>
    </div>

    <div v-if="loading" class="loading-state">
      <span class="loading-spinner"></span>
      <span class="loading-text">加载诊断记录...</span>
    </div>

    <div v-else-if="historyItems.length === 0" class="empty-state">
      <div class="empty-icon">◇</div>
      <div class="empty-title">还没有故障诊断记录</div>
      <div class="empty-desc">上传 dossier 或历史故障材料后，这里会显示图谱构建和 diagnosis 的进度。</div>
    </div>

    <div v-else class="cards-grid">
      <article
        v-for="item in historyItems"
        :key="item.project_id"
        class="history-card"
        @click="selectedItem = item"
      >
        <div class="card-top">
          <span class="card-id mono">{{ formatProjectId(item.project_id) }}</span>
          <div class="card-badges">
            <span class="badge graph" :class="item.graphReady ? 'ready' : 'pending'">{{ item.graphReady ? 'Graph Ready' : 'Graph Pending' }}</span>
            <span class="badge diagnosis" :class="diagnosisBadgeClass(item)">{{ diagnosisBadgeText(item) }}</span>
          </div>
        </div>

        <h3 class="card-title">{{ item.title }}</h3>
        <p class="card-desc">{{ item.description }}</p>

        <div class="meta-grid">
          <div class="meta-item">
            <span class="meta-label">图谱</span>
            <span class="meta-value mono">{{ item.graph_id ? truncateMiddle(item.graph_id, 20) : '--' }}</span>
          </div>
          <div class="meta-item">
            <span class="meta-label">严重度</span>
            <span class="meta-value" :class="severityClass(item.currentSeverity)">{{ item.currentSeverity || '--' }}</span>
          </div>
          <div class="meta-item">
            <span class="meta-label">文件数</span>
            <span class="meta-value">{{ item.fileCount }}</span>
          </div>
          <div class="meta-item">
            <span class="meta-label">更新时间</span>
            <span class="meta-value">{{ formatDateTime(item.updated_at || item.created_at) }}</span>
          </div>
        </div>

        <div class="candidate-block" v-if="item.topCause">
          <span class="candidate-label">Top1 根因候选</span>
          <span class="candidate-title">{{ item.topCause.title }}</span>
          <span class="candidate-confidence">{{ formatConfidence(item.topCause.confidence) }}</span>
        </div>

        <div class="card-footer">
          <button class="card-btn primary" @click.stop="openProcess(item)">打开主流程</button>
          <button
            class="card-btn"
            :disabled="!item.diagnosis_id"
            @click.stop="openWorkbench(item)"
          >
            调试台
          </button>
        </div>
      </article>
    </div>

    <Teleport to="body">
      <Transition name="modal">
        <div v-if="selectedItem" class="modal-overlay" @click.self="selectedItem = null">
          <div class="modal-content">
            <div class="modal-header">
              <div class="modal-title-group">
                <span class="modal-id mono">{{ formatProjectId(selectedItem.project_id) }}</span>
                <h3 class="modal-title">{{ selectedItem.title }}</h3>
              </div>
              <button class="modal-close" @click="selectedItem = null">×</button>
            </div>

            <div class="modal-body">
              <div class="detail-grid">
                <div class="detail-item">
                  <span class="detail-label">Project ID</span>
                  <span class="detail-value mono">{{ selectedItem.project_id }}</span>
                </div>
                <div class="detail-item">
                  <span class="detail-label">Diagnosis ID</span>
                  <span class="detail-value mono">{{ selectedItem.diagnosis_id || '--' }}</span>
                </div>
                <div class="detail-item">
                  <span class="detail-label">Graph ID</span>
                  <span class="detail-value mono">{{ selectedItem.graph_id || '--' }}</span>
                </div>
                <div class="detail-item">
                  <span class="detail-label">当前严重度</span>
                  <span class="detail-value" :class="severityClass(selectedItem.currentSeverity)">{{ selectedItem.currentSeverity || '--' }}</span>
                </div>
              </div>

              <div class="modal-section">
                <div class="section-name">诊断目标</div>
                <div class="section-text">{{ selectedItem.goal || '未提供' }}</div>
              </div>

              <div class="modal-section">
                <div class="section-name">事件摘要</div>
                <div class="section-text">{{ selectedItem.description || '未提供' }}</div>
              </div>

              <div v-if="selectedItem.impactSummary" class="modal-section">
                <div class="section-name">影响摘要</div>
                <div class="section-text">{{ selectedItem.impactSummary }}</div>
              </div>

              <div class="modal-section">
                <div class="section-name">关联文件</div>
                <div v-if="selectedItem.files.length" class="file-list">
                  <div v-for="file in selectedItem.files" :key="file.filename" class="file-chip">
                    <span class="file-tag">{{ fileTypeLabel(file.filename) }}</span>
                    <span class="file-name">{{ file.filename }}</span>
                  </div>
                </div>
                <div v-else class="section-text">暂无关联文件</div>
              </div>

              <div v-if="selectedItem.topCause" class="modal-section">
                <div class="section-name">Top1 根因候选</div>
                <div class="top-cause-card">
                  <div class="top-cause-title">{{ selectedItem.topCause.title }}</div>
                  <div class="top-cause-meta">
                    <span>{{ formatConfidence(selectedItem.topCause.confidence) }}</span>
                    <span class="mono">{{ selectedItem.topCause.candidate_type }}</span>
                  </div>
                  <div class="section-text">{{ selectedItem.topCause.evidence_summary }}</div>
                </div>
              </div>
            </div>

            <div class="modal-actions">
              <button class="card-btn primary" @click="openProcess(selectedItem)">打开主流程</button>
              <button class="card-btn" :disabled="!selectedItem.diagnosis_id" @click="openWorkbench(selectedItem)">打开调试台</button>
            </div>
          </div>
        </div>
      </Transition>
    </Teleport>
  </section>
</template>

<script setup>
import { computed, onActivated, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getProjectList } from '../api/graph'
import { listDiagnoses } from '../api/diagnosis'

const router = useRouter()
const route = useRoute()

const loading = ref(true)
const historyItems = ref([])
const selectedItem = ref(null)

const completedCount = computed(() => historyItems.value.filter(item => item.diagnosisStatus === 'completed').length)
const graphReadyCount = computed(() => historyItems.value.filter(item => item.graphReady).length)

const diagnosisBadgeClass = (item) => {
  if (item.diagnosisStatus === 'completed') return 'completed'
  if (item.diagnosisStatus === 'running') return 'running'
  if (item.diagnosis_id) return 'created'
  return 'pending'
}

const diagnosisBadgeText = (item) => {
  if (item.diagnosisStatus === 'completed') return 'Diagnosis Ready'
  if (item.diagnosisStatus === 'running') return 'Diagnosis Running'
  if (item.diagnosis_id) return 'Diagnosis Created'
  return 'Context Pending'
}

const formatProjectId = (projectId) => {
  if (!projectId) return 'PROJ_UNKNOWN'
  return projectId.replace('proj_', 'PROJ_').toUpperCase()
}

const truncateMiddle = (text, maxLength) => {
  if (!text || text.length <= maxLength) return text || ''
  const side = Math.floor((maxLength - 3) / 2)
  return `${text.slice(0, side)}...${text.slice(-side)}`
}

const formatDateTime = (value) => {
  if (!value) return '--'
  try {
    const date = new Date(value)
    const datePart = date.toISOString().slice(0, 10)
    const hours = String(date.getHours()).padStart(2, '0')
    const minutes = String(date.getMinutes()).padStart(2, '0')
    return `${datePart} ${hours}:${minutes}`
  } catch {
    return value
  }
}

const severityClass = (severity) => {
  if (severity === 'P1') return 'sev-p1'
  if (severity === 'P2') return 'sev-p2'
  if (severity === 'P3') return 'sev-p3'
  if (severity === 'P4') return 'sev-p4'
  return ''
}

const formatConfidence = (value) => {
  if (typeof value !== 'number') return '--'
  return `${Math.round(value * 100)}%`
}

const fileTypeLabel = (filename) => {
  if (!filename) return 'FILE'
  const ext = filename.split('.').pop()?.toUpperCase()
  return ext || 'FILE'
}

const openProcess = (item) => {
  if (!item?.project_id) return
  selectedItem.value = null
  router.push({
    name: 'Process',
    params: { projectId: item.project_id }
  })
}

const openWorkbench = (item) => {
  if (!item?.diagnosis_id) return
  selectedItem.value = null
  router.push({
    name: 'Diagnosis',
    params: { diagnosisId: item.diagnosis_id }
  })
}

const buildHistoryItems = (projects, diagnoses) => {
  const projectMap = new Map()

  projects
    .filter(project => project.scenario_type === 'fault_diagnosis')
    .forEach(project => {
      projectMap.set(project.project_id, {
        project_id: project.project_id,
        title: project.name || '未命名故障项目',
        description: project.analysis_summary || project.simulation_requirement || '暂无摘要',
        goal: project.simulation_requirement || '',
        created_at: project.created_at,
        updated_at: project.updated_at,
        files: project.files || [],
        fileCount: (project.files || []).length,
        graph_id: project.graph_id || '',
        graphReady: project.status === 'graph_completed' && !!project.graph_id,
        currentSeverity: '',
        diagnosis_id: '',
        diagnosisStatus: '',
        impactSummary: '',
        topCause: null
      })
    })

  diagnoses.forEach(diagnosis => {
    if (!diagnosis.project_id) return
    const base = projectMap.get(diagnosis.project_id) || {
      project_id: diagnosis.project_id,
      title: diagnosis.incident_title || '未命名故障项目',
      description: diagnosis.incident_summary || '暂无摘要',
      goal: diagnosis.diagnosis_goal || '',
      created_at: diagnosis.created_at,
      updated_at: diagnosis.updated_at,
      files: [],
      fileCount: 0,
      graph_id: diagnosis.graph_id || '',
      graphReady: !!diagnosis.graph_id,
      currentSeverity: '',
      diagnosis_id: '',
      diagnosisStatus: '',
      impactSummary: '',
      topCause: null
    }

    const isNewer = !base.diagnosis_id || new Date(diagnosis.updated_at || diagnosis.created_at) > new Date(base.updated_at || base.created_at)
    if (!isNewer) return

    projectMap.set(diagnosis.project_id, {
      ...base,
      title: diagnosis.incident_title || base.title,
      description: diagnosis.incident_summary || base.description,
      goal: diagnosis.diagnosis_goal || base.goal,
      updated_at: diagnosis.updated_at || base.updated_at,
      graph_id: diagnosis.graph_id || base.graph_id,
      graphReady: !!(diagnosis.graph_id || base.graph_id),
      currentSeverity: diagnosis.current_severity || '',
      diagnosis_id: diagnosis.diagnosis_id,
      diagnosisStatus: diagnosis.status,
      impactSummary: diagnosis.impact_summary || '',
      topCause: diagnosis.top_root_causes?.[0] || null
    })
  })

  return Array.from(projectMap.values()).sort((a, b) => new Date(b.updated_at || b.created_at) - new Date(a.updated_at || a.created_at))
}

const loadHistory = async () => {
  try {
    loading.value = true
    const [projectsRes, diagnosesRes] = await Promise.all([
      getProjectList(24),
      listDiagnoses(200)
    ])

    const projects = projectsRes.success ? projectsRes.data || [] : []
    const diagnoses = diagnosesRes.success ? diagnosesRes.data || [] : []
    historyItems.value = buildHistoryItems(projects, diagnoses)
  } catch (error) {
    console.error('加载诊断记录失败:', error)
    historyItems.value = []
  } finally {
    loading.value = false
  }
}

watch(
  () => route.path,
  (nextPath) => {
    if (nextPath === '/') {
      loadHistory()
    }
  }
)

onMounted(() => {
  loadHistory()
})

onActivated(() => {
  loadHistory()
})
</script>

<style scoped>
.history-database {
  margin-top: 48px;
  padding-bottom: 32px;
}

.section-header,
.section-summary,
.card-top,
.card-badges,
.meta-grid,
.candidate-block,
.card-footer,
.modal-header,
.modal-actions,
.detail-grid,
.summary-line,
.top-cause-meta {
  display: flex;
  align-items: center;
}

.section-header {
  gap: 18px;
  margin-bottom: 24px;
}

.section-line {
  flex: 1;
  height: 1px;
  background: linear-gradient(90deg, transparent, rgba(0, 0, 0, 0.18), transparent);
}

.section-title {
  font-family: 'JetBrains Mono', monospace;
  font-size: 13px;
  letter-spacing: 0.24em;
  color: #333;
  text-transform: uppercase;
}

.section-summary {
  gap: 14px;
  margin-bottom: 24px;
  flex-wrap: wrap;
}

.summary-card {
  min-width: 150px;
  background: #fff;
  border: 1px solid #ececec;
  border-radius: 10px;
  padding: 14px 16px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.summary-value {
  font-family: 'JetBrains Mono', monospace;
  font-size: 24px;
  font-weight: 800;
  color: #111;
}

.summary-label {
  color: #777;
  font-size: 12px;
  text-transform: uppercase;
  letter-spacing: 0.04em;
}

.cards-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
  gap: 18px;
}

.history-card {
  background: #fff;
  border: 1px solid #ececec;
  border-radius: 14px;
  padding: 18px;
  cursor: pointer;
  transition: transform 0.25s ease, box-shadow 0.25s ease, border-color 0.25s ease;
}

.history-card:hover {
  transform: translateY(-4px);
  border-color: #111;
  box-shadow: 0 12px 28px rgba(0, 0, 0, 0.08);
}

.card-top,
.card-footer,
.modal-header,
.modal-actions,
.summary-line {
  justify-content: space-between;
}

.card-top {
  gap: 10px;
  margin-bottom: 14px;
}

.card-badges {
  gap: 8px;
  flex-wrap: wrap;
  justify-content: flex-end;
}

.mono {
  font-family: 'JetBrains Mono', monospace;
}

.card-id {
  color: #888;
  font-size: 12px;
}

.badge {
  border-radius: 999px;
  padding: 5px 9px;
  font-size: 11px;
  font-weight: 700;
}

.badge.pending {
  background: #f2f2f2;
  color: #666;
}

.badge.ready,
.badge.completed {
  background: #edf8f0;
  color: #1f7a39;
}

.badge.running {
  background: #fff0ea;
  color: #d9480f;
}

.badge.created {
  background: #fff7e6;
  color: #d48806;
}

.card-title {
  margin: 0 0 10px;
  font-size: 20px;
  line-height: 1.4;
  color: #111;
}

.card-desc {
  margin: 0 0 16px;
  color: #555;
  line-height: 1.7;
  display: -webkit-box;
  -webkit-line-clamp: 4;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.meta-grid {
  gap: 10px 12px;
  flex-wrap: wrap;
  margin-bottom: 16px;
}

.meta-item {
  min-width: calc(50% - 6px);
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.meta-label,
.section-name {
  color: #777;
  font-size: 12px;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.meta-value {
  color: #111;
  font-weight: 600;
  word-break: break-all;
}

.sev-p1 { color: #cf1322; }
.sev-p2 { color: #d46b08; }
.sev-p3 { color: #1d39c4; }
.sev-p4 { color: #389e0d; }

.candidate-block {
  gap: 10px;
  flex-wrap: wrap;
  margin-bottom: 16px;
  border: 1px dashed #e6e6e6;
  border-radius: 10px;
  padding: 12px;
  background: #fafafa;
}

.candidate-label {
  color: #777;
  font-size: 12px;
}

.candidate-title {
  flex: 1;
  color: #111;
  font-weight: 700;
}

.candidate-confidence {
  color: #ff5722;
  font-weight: 700;
}

.card-footer {
  gap: 12px;
}

.card-btn {
  border: none;
  border-radius: 8px;
  padding: 10px 14px;
  font-weight: 700;
  cursor: pointer;
  background: #efefef;
  color: #222;
}

.card-btn.primary {
  background: #111;
  color: #fff;
}

.card-btn:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.loading-state,
.empty-state {
  min-height: 220px;
  border: 1px solid #ececec;
  border-radius: 16px;
  background: #fff;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 10px;
  color: #666;
}

.loading-spinner {
  width: 22px;
  height: 22px;
  border: 2px solid rgba(0, 0, 0, 0.15);
  border-top-color: #111;
  border-radius: 50%;
  animation: spin 0.9s linear infinite;
}

.empty-icon {
  font-size: 30px;
  color: #ff5722;
}

.empty-title {
  color: #111;
  font-size: 20px;
  font-weight: 700;
}

.empty-desc {
  max-width: 520px;
  text-align: center;
  line-height: 1.8;
}

.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.38);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px;
  z-index: 3000;
}

.modal-content {
  width: min(860px, 100%);
  max-height: 86vh;
  overflow: auto;
  background: #fff;
  border-radius: 18px;
  padding: 24px;
  box-shadow: 0 30px 80px rgba(0, 0, 0, 0.2);
}

.modal-title-group {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.modal-id {
  color: #888;
  font-size: 12px;
}

.modal-title {
  margin: 0;
  color: #111;
  font-size: 24px;
}

.modal-close {
  border: none;
  background: transparent;
  font-size: 28px;
  cursor: pointer;
  color: #666;
}

.modal-body {
  display: grid;
  gap: 18px;
  margin: 20px 0;
}

.detail-grid {
  gap: 14px;
  flex-wrap: wrap;
}

.detail-item {
  min-width: calc(50% - 7px);
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 14px;
  border-radius: 10px;
  background: #fafafa;
  border: 1px solid #ececec;
}

.detail-label {
  color: #777;
  font-size: 12px;
  text-transform: uppercase;
}

.detail-value,
.section-text {
  color: #111;
  line-height: 1.7;
  word-break: break-word;
}

.modal-section {
  display: grid;
  gap: 10px;
}

.file-list {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.file-chip {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  border: 1px solid #ececec;
  border-radius: 999px;
  padding: 8px 12px;
  background: #fafafa;
}

.file-tag {
  font-family: 'JetBrains Mono', monospace;
  font-size: 11px;
  color: #ff5722;
}

.top-cause-card {
  border: 1px solid #ececec;
  border-radius: 10px;
  padding: 14px;
  background: #fafafa;
}

.top-cause-title {
  font-weight: 700;
  color: #111;
  margin-bottom: 8px;
}

.top-cause-meta {
  gap: 10px;
  margin-bottom: 8px;
  color: #777;
  font-size: 12px;
}

.modal-enter-active,
.modal-leave-active {
  transition: opacity 0.2s ease;
}

.modal-enter-active .modal-content,
.modal-leave-active .modal-content {
  transition: transform 0.2s ease, opacity 0.2s ease;
}

.modal-enter-from,
.modal-leave-to {
  opacity: 0;
}

.modal-enter-from .modal-content,
.modal-leave-to .modal-content {
  transform: translateY(12px);
  opacity: 0;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

@media (max-width: 900px) {
  .detail-item,
  .meta-item {
    min-width: 100%;
  }
}
</style>
