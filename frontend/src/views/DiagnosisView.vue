<template>
  <div class="diagnosis-view">
    <header class="app-header">
      <div class="brand" @click="router.push('/')">MIMOROOT</div>
      <div class="header-center">
        <span class="header-tag">Alibaba Cloud Fault Diagnosis</span>
      </div>
      <div class="header-actions">
        <button class="nav-btn" @click="router.push('/')">返回首页</button>
      </div>
    </header>

    <main class="workspace">
      <aside class="sidebar">
        <section class="panel intro-panel">
          <div class="eyebrow">TEXT-FIRST</div>
          <h1>故障诊断工作台</h1>
          <p>支持两种入口：直接选样例 dossier，或者把你的值班摘要/复盘 Markdown 直接贴进来解析，再启动 diagnosis。</p>
        </section>

        <section class="panel">
          <div class="panel-title">输入模式</div>
          <div class="mode-switch">
            <button
              class="mode-btn"
              :class="{ active: inputMode === 'sample' }"
              @click="inputMode = 'sample'"
            >
              样例 Dossier
            </button>
            <button
              class="mode-btn"
              :class="{ active: inputMode === 'manual' }"
              @click="inputMode = 'manual'"
            >
              手工粘贴
            </button>
          </div>
        </section>

        <section v-if="inputMode === 'sample'" class="panel">
          <div class="panel-title">Dossier 样例</div>
          <div class="sample-list">
            <button
              v-for="sample in dossierSamples"
              :key="sample.dossier_name"
              class="sample-card"
              :class="{ active: selectedDossier === sample.dossier_name }"
              @click="selectDossier(sample.dossier_name)"
            >
              <div class="sample-head">
                <span class="sample-severity">{{ sample.severity_hint }}</span>
                <span class="sample-name">{{ sample.dossier_name }}</span>
              </div>
              <div class="sample-title">{{ sample.title }}</div>
              <div class="sample-summary">{{ sample.summary }}</div>
            </button>
          </div>
        </section>

        <section v-else class="panel manual-panel">
          <div class="panel-title">粘贴 Markdown Dossier</div>
          <input
            ref="dossierFileInput"
            type="file"
            accept=".md,.markdown,.txt,.pdf"
            class="hidden-file-input"
            @change="handleDossierFileChange"
          />
          <div class="upload-toolbar">
            <button class="action-btn outline upload-btn" @click="triggerDossierFileSelect">
              上传 dossier 文件
            </button>
            <span class="upload-hint">支持 `.md .txt .pdf`，会自动解析并回填到下方编辑区</span>
          </div>
          <div v-if="uploadedDossierFileName" class="upload-file-chip">
            {{ uploadedDossierFileName }}
          </div>
          <textarea
            v-model="manualDossierMarkdown"
            class="manual-input"
            placeholder="# 故障标题&#10;&#10;## 事件摘要&#10;- 发生了什么&#10;## 影响范围&#10;- 影响对象&#10;## 时间线&#10;- 10:05 发布...&#10;## 观测信号&#10;- 日志...&#10;## 近期变更&#10;- 变更...&#10;## 系统拓扑&#10;- A -> B -> C&#10;## 初步判断&#10;- 最可能根因...&#10;## 已执行动作&#10;- 已回滚..."
          ></textarea>
          <div class="button-row compact">
            <button class="action-btn secondary" :disabled="parsing || !manualDossierMarkdown.trim()" @click="parseManualDossier">
              {{ parsing ? '解析中...' : '解析预览' }}
            </button>
            <button class="action-btn outline" @click="loadStarterTemplate">
              填充模板
            </button>
          </div>
        </section>

        <section class="panel">
          <div class="panel-title">项目上下文</div>
          <label class="field-label">可选项目</label>
          <select v-model="selectedProjectId" class="field-select">
            <option value="">自动创建 sandbox 项目</option>
            <option v-for="project in projects" :key="project.project_id" :value="project.project_id">
              {{ project.name }} / {{ project.project_id }}
            </option>
          </select>
          <label class="field-label">项目名称</label>
          <input v-model="projectName" class="field-input" placeholder="MimoRoot Diagnosis Sandbox" />
          <div class="button-row">
            <button class="action-btn primary" :disabled="!canCreateDiagnosis || creating" @click="createDiagnosisTask">
              {{ creating ? '创建中...' : '创建 Diagnosis' }}
            </button>
            <button class="action-btn" :disabled="!diagnosisId || starting" @click="startDiagnosisTask">
              {{ starting ? '启动中...' : '启动分析' }}
            </button>
          </div>
          <button class="action-btn ghost" :disabled="!diagnosisId || reportLoading" @click="buildReportAction">
            {{ reportLoading ? '生成中...' : '生成报告' }}
          </button>
          <div v-if="error" class="error-box">{{ error }}</div>
        </section>

        <section class="panel preview-panel" v-if="previewPayload">
          <div class="panel-title">输入预览</div>
          <div class="preview-meta">
            <span>{{ previewPayload.context?.incident_title }}</span>
            <span>{{ previewPayload.context?.severity_hint }}</span>
            <span>evidence {{ previewPayload.evidence?.length || 0 }}</span>
          </div>
          <div class="preview-grid">
            <div class="preview-card">
              <div class="preview-card-label">严重度提示</div>
              <div class="preview-card-value severity-chip">{{ previewPayload.context?.severity_hint || 'unknown' }}</div>
            </div>
            <div class="preview-card">
              <div class="preview-card-label">服务 / 资源</div>
              <div class="preview-card-value">{{ previewServices.length }}</div>
            </div>
            <div class="preview-card">
              <div class="preview-card-label">时间线事件</div>
              <div class="preview-card-value">{{ previewTimeline.length }}</div>
            </div>
            <div class="preview-card">
              <div class="preview-card-label">章节命中</div>
              <div class="preview-card-value">{{ previewSectionEntries.length }}</div>
            </div>
          </div>
          <div v-if="previewPayload.context?.incident_summary" class="preview-summary-box">
            <div class="preview-section-title">事件摘要</div>
            <div class="preview-summary-text">{{ previewPayload.context.incident_summary }}</div>
          </div>
          <div v-if="previewPayload.context?.impact_summary" class="preview-summary-box">
            <div class="preview-section-title">影响范围</div>
            <div class="preview-summary-text">{{ previewPayload.context.impact_summary }}</div>
          </div>
          <div v-if="previewServices.length" class="preview-summary-box">
            <div class="preview-section-title">关键服务 / 资源</div>
            <div class="service-chip-list">
              <span v-for="service in previewServices" :key="service" class="service-chip">{{ service }}</span>
            </div>
          </div>
          <div v-if="previewTimeline.length" class="preview-summary-box">
            <div class="preview-section-title">时间线</div>
            <div class="timeline-list">
              <div v-for="(item, index) in previewTimeline" :key="`${item}-${index}`" class="timeline-item">
                <span class="timeline-index">T{{ index + 1 }}</span>
                <span class="timeline-text">{{ item }}</span>
              </div>
            </div>
          </div>
          <div v-if="previewSectionEntries.length" class="preview-summary-box">
            <div class="preview-section-title">章节覆盖</div>
            <div class="section-list">
              <div v-for="([name, content]) in previewSectionEntries" :key="name" class="section-item">
                <span class="section-name">{{ name }}</span>
                <span class="section-length">{{ content.length }} chars</span>
              </div>
            </div>
          </div>
          <pre class="preview-markdown">{{ previewPayload.markdown }}</pre>
        </section>
      </aside>

      <section class="content">
        <div class="status-grid">
          <div class="status-card">
            <div class="status-label">Diagnosis</div>
            <div class="status-value mono">{{ diagnosisId || 'NOT_CREATED' }}</div>
          </div>
          <div class="status-card">
            <div class="status-label">状态</div>
            <div class="status-value">{{ diagnosisState?.status || 'idle' }}</div>
          </div>
          <div class="status-card">
            <div class="status-label">严重度</div>
            <div class="status-value severity">{{ diagnosisState?.current_severity || 'unknown' }}</div>
          </div>
          <div class="status-card">
            <div class="status-label">15/30 分钟</div>
            <div class="status-value">
              {{ diagnosisState?.predicted_severity_15m || '--' }} / {{ diagnosisState?.predicted_severity_30m || '--' }}
            </div>
          </div>
        </div>

        <div class="content-grid">
          <section class="panel result-panel">
            <div class="panel-title">根因候选</div>
            <div v-if="hypotheses.length === 0" class="empty-box">诊断完成后会在这里展示 Top 根因候选。</div>
            <div v-else class="hypothesis-list">
              <div v-for="item in hypotheses" :key="`${item.rank}-${item.candidate_type}`" class="hypothesis-card">
                <div class="hypothesis-rank">#{{ item.rank }}</div>
                <div class="hypothesis-body">
                  <div class="hypothesis-title">{{ item.title }}</div>
                  <div class="hypothesis-meta">
                    <span>confidence {{ item.confidence }}</span>
                    <span>{{ item.candidate_type }}</span>
                  </div>
                  <div class="hypothesis-summary">{{ item.evidence_summary }}</div>
                </div>
              </div>
            </div>
          </section>

          <section class="panel result-panel">
            <div class="panel-title">证据流</div>
            <div v-if="evidence.length === 0" class="empty-box">当前还没有 evidence。</div>
            <div v-else class="evidence-list">
              <div v-for="(item, index) in evidence" :key="`${item.evidence_type}-${index}`" class="evidence-item">
                <div class="evidence-type">{{ item.evidence_type }}</div>
                <div class="evidence-summary">{{ item.summary }}</div>
                <div class="evidence-weight">w={{ item.weight }}</div>
              </div>
            </div>
          </section>
        </div>

        <section class="panel report-panel">
          <div class="panel-title">Diagnosis Report</div>
          <div class="report-meta-row">
            <span>阶段: {{ diagnosisState?.stage || 'created' }}</span>
            <span v-if="taskState">进度: {{ taskState.progress || 0 }}%</span>
            <span v-if="taskState?.message">{{ taskState.message }}</span>
          </div>
          <pre class="report-box">{{ reportMarkdown || '报告尚未生成。诊断完成后点击“生成报告”。' }}</pre>
        </section>
      </section>
    </main>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getProjectList } from '../api/graph'
import {
  buildDiagnosisReport,
  createDiagnosis,
  getDiagnosisArtifact,
  getDiagnosisStatus,
  getDossierSample,
  listDossierSamples,
  parseDossier,
  parseDossierFile,
  startDiagnosis
} from '../api/diagnosis'

const route = useRoute()
const router = useRouter()

const STARTER_DOSSIER = `# 阿里云故障标题

## 事件摘要
- 故障开始时间：
- 受影响服务 / 资源：
- 用户侧主要症状：

## 影响范围
- 受影响业务：
- 受影响地域 / 可用区：
- 当前严重度判断：

## 时间线
- 10:01 第一个异常信号出现
- 10:05 最近一次发布 / 配置 / 权限 / 网络变更
- 10:08 CloudMonitor / ARMS / SLS 告警触发

## 观测信号
- Metric:
- Trace:
- Log:

## 近期变更
- 应用发布：
- 配置变更：
- 资源变更：
- 权限策略变更：

## 系统拓扑
- 入口 -> 服务 A -> 服务 B
- 服务 A -> Redis / RDS / MQ / OSS / SLB / DNS

## 初步判断
- 最可能根因：
- 第二怀疑方向：

## 已执行动作
- 已回滚：
- 已限流 / 降级：
- 已扩容：
- 仍需观察：`

const dossierSamples = ref([])
const selectedDossier = ref('')
const selectedSampleDetail = ref(null)
const manualPreview = ref(null)
const projects = ref([])
const selectedProjectId = ref('')
const projectName = ref('MimoRoot Diagnosis Sandbox')
const inputMode = ref('sample')
const manualDossierMarkdown = ref('')
const dossierFileInput = ref(null)
const uploadedDossierFileName = ref('')

const diagnosisId = ref(route.params.diagnosisId || '')
const diagnosisState = ref(null)
const taskState = ref(null)
const evidence = ref([])
const hypotheses = ref([])
const reportMarkdown = ref('')

const creating = ref(false)
const starting = ref(false)
const reportLoading = ref(false)
const parsing = ref(false)
const error = ref('')

let pollTimer = null

const isCompleted = computed(() => diagnosisState.value?.status === 'completed')
const previewPayload = computed(() => inputMode.value === 'manual' ? manualPreview.value : selectedSampleDetail.value)
const previewServices = computed(() => (previewPayload.value?.context?.services || []).slice(0, 12))
const previewTimeline = computed(() => (previewPayload.value?.context?.timeline || []).slice(0, 8))
const previewSectionEntries = computed(() => {
  const sections = previewPayload.value?.parsed?.sections || {}
  return Object.entries(sections)
    .filter(([, content]) => typeof content === 'string' && content.trim())
    .slice(0, 8)
})
const canCreateDiagnosis = computed(() => {
  if (inputMode.value === 'manual') return manualDossierMarkdown.value.trim().length > 0
  return !!selectedDossier.value
})

const loadWorkbenchData = async () => {
  try {
    const [sampleRes, projectRes] = await Promise.all([
      listDossierSamples(),
      getProjectList(100)
    ])
    dossierSamples.value = sampleRes.data || []
    projects.value = projectRes.data || []

    if (!selectedDossier.value && dossierSamples.value.length > 0) {
      await selectDossier(dossierSamples.value[0].dossier_name)
    }
  } catch (err) {
    error.value = err.message
  }
}

const loadStarterTemplate = (switchMode = true) => {
  manualDossierMarkdown.value = STARTER_DOSSIER
  uploadedDossierFileName.value = ''
  if (switchMode) {
    inputMode.value = 'manual'
  }
}

const selectDossier = async (dossierName) => {
  inputMode.value = 'sample'
  selectedDossier.value = dossierName
  error.value = ''
  try {
    const res = await getDossierSample(dossierName)
    selectedSampleDetail.value = res.data
  } catch (err) {
    error.value = err.message
  }
}

const parseManualDossier = async () => {
  if (!manualDossierMarkdown.value.trim()) return
  parsing.value = true
  error.value = ''
  inputMode.value = 'manual'
  try {
    const res = await parseDossier({ dossier_markdown: manualDossierMarkdown.value, dossier_name: 'inline_dossier' })
    manualPreview.value = res.data
  } catch (err) {
    error.value = err.message
  } finally {
    parsing.value = false
  }
}

const triggerDossierFileSelect = () => {
  inputMode.value = 'manual'
  dossierFileInput.value?.click()
}

const handleDossierFileChange = async (event) => {
  const file = event.target.files?.[0]
  if (!file) return

  parsing.value = true
  error.value = ''
  inputMode.value = 'manual'

  try {
    const formData = new FormData()
    formData.append('file', file)
    const res = await parseDossierFile(formData)
    uploadedDossierFileName.value = res.data.original_filename || file.name
    manualDossierMarkdown.value = res.data.markdown || ''
    manualPreview.value = res.data
  } catch (err) {
    error.value = err.message
  } finally {
    parsing.value = false
    event.target.value = ''
  }
}

const createDiagnosisTask = async () => {
  if (!canCreateDiagnosis.value) return
  creating.value = true
  error.value = ''

  try {
    const payload = {
      project_id: selectedProjectId.value || undefined,
      project_name: projectName.value || 'MimoRoot Diagnosis Sandbox'
    }

    if (inputMode.value === 'manual') {
      payload.dossier_markdown = manualDossierMarkdown.value
    } else {
      payload.sample_dossier = selectedDossier.value
    }

    const res = await createDiagnosis(payload)
    diagnosisState.value = res.data
    diagnosisId.value = res.data.diagnosis_id
    router.replace({ name: 'Diagnosis', params: { diagnosisId: diagnosisId.value } })
    reportMarkdown.value = ''
    evidence.value = []
    hypotheses.value = []
  } catch (err) {
    error.value = err.message
  } finally {
    creating.value = false
  }
}

const startDiagnosisTask = async () => {
  if (!diagnosisId.value) return
  starting.value = true
  error.value = ''

  try {
    await startDiagnosis({ diagnosis_id: diagnosisId.value })
    startPolling()
  } catch (err) {
    error.value = err.message
  } finally {
    starting.value = false
  }
}

const fetchDiagnosisArtifacts = async () => {
  if (!diagnosisId.value) return

  try {
    const [evidenceRes, hypothesesRes, reportRes] = await Promise.all([
      getDiagnosisArtifact(diagnosisId.value, 'evidence.json').catch(() => null),
      getDiagnosisArtifact(diagnosisId.value, 'hypotheses.json').catch(() => null),
      getDiagnosisArtifact(diagnosisId.value, 'report.md').catch(() => null)
    ])

    evidence.value = evidenceRes?.data?.items || []
    hypotheses.value = hypothesesRes?.data?.items || []
    reportMarkdown.value = reportRes?.data?.content || reportMarkdown.value
  } catch (err) {
    error.value = err.message
  }
}

const refreshStatus = async () => {
  if (!diagnosisId.value) return

  try {
    const res = await getDiagnosisStatus(diagnosisId.value)
    diagnosisState.value = res.data.diagnosis
    taskState.value = res.data.task

    if (isCompleted.value) {
      stopPolling()
      await fetchDiagnosisArtifacts()
    }
  } catch (err) {
    error.value = err.message
    stopPolling()
  }
}

const buildReportAction = async () => {
  if (!diagnosisId.value) return
  reportLoading.value = true
  error.value = ''
  try {
    const res = await buildDiagnosisReport({ diagnosis_id: diagnosisId.value })
    reportMarkdown.value = res.data.markdown || ''
  } catch (err) {
    error.value = err.message
  } finally {
    reportLoading.value = false
  }
}

const startPolling = () => {
  stopPolling()
  refreshStatus()
  pollTimer = window.setInterval(refreshStatus, 2000)
}

const stopPolling = () => {
  if (pollTimer) {
    window.clearInterval(pollTimer)
    pollTimer = null
  }
}

watch(() => route.params.diagnosisId, async (newId) => {
  if (!newId) return
  diagnosisId.value = newId
  await refreshStatus()
  await fetchDiagnosisArtifacts()
  if (!isCompleted.value) startPolling()
}, { immediate: true })

onMounted(() => {
  loadWorkbenchData()
  loadStarterTemplate(false)
})

onBeforeUnmount(() => {
  stopPolling()
})
</script>

<style scoped>
.diagnosis-view {
  min-height: 100vh;
  background:
    radial-gradient(circle at top left, rgba(214, 110, 47, 0.14), transparent 36%),
    radial-gradient(circle at bottom right, rgba(20, 92, 143, 0.12), transparent 32%),
    #f7f3ec;
  color: #1f2933;
  font-family: 'Space Grotesk', 'Noto Sans SC', system-ui, sans-serif;
}

.app-header {
  height: 64px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;
  border-bottom: 1px solid rgba(31, 41, 51, 0.1);
  background: rgba(247, 243, 236, 0.88);
  backdrop-filter: blur(12px);
  position: sticky;
  top: 0;
  z-index: 10;
}

.brand {
  font-family: 'JetBrains Mono', monospace;
  font-weight: 800;
  letter-spacing: 0.08em;
  cursor: pointer;
}

.header-tag {
  font-size: 12px;
  padding: 8px 12px;
  border-radius: 999px;
  background: #102a43;
  color: #f7f3ec;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.nav-btn,
.action-btn,
.sample-card,
.field-select,
.field-input,
.mode-btn {
  font: inherit;
}

.nav-btn {
  border: 1px solid rgba(16, 42, 67, 0.18);
  background: #fff;
  border-radius: 999px;
  padding: 10px 14px;
  cursor: pointer;
}

.workspace {
  display: grid;
  grid-template-columns: 420px 1fr;
  gap: 18px;
  padding: 20px;
}

.sidebar,
.content {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.panel {
  background: rgba(255, 255, 255, 0.86);
  border: 1px solid rgba(16, 42, 67, 0.08);
  border-radius: 24px;
  padding: 20px;
  box-shadow: 0 16px 40px rgba(16, 42, 67, 0.08);
}

.intro-panel h1 {
  margin: 8px 0 10px;
  font-size: 30px;
  line-height: 1.05;
}

.intro-panel p {
  margin: 0;
  color: #52606d;
  line-height: 1.6;
}

.eyebrow,
.panel-title,
.status-label,
.evidence-type,
.sample-severity,
.sample-name,
.field-label {
  font-family: 'JetBrains Mono', monospace;
}

.eyebrow {
  color: #b44d12;
  letter-spacing: 0.1em;
  font-size: 12px;
}

.panel-title {
  margin-bottom: 14px;
  font-size: 13px;
  color: #243b53;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.mode-switch {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
}

.mode-btn {
  border: 1px solid rgba(16, 42, 67, 0.12);
  background: #fff;
  border-radius: 14px;
  padding: 12px;
  cursor: pointer;
  font-weight: 700;
}

.mode-btn.active {
  background: #102a43;
  color: #fff;
}

.sample-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
  max-height: 420px;
  overflow: auto;
}

.sample-card {
  width: 100%;
  text-align: left;
  border: 1px solid rgba(16, 42, 67, 0.08);
  background: linear-gradient(180deg, #fff 0%, #f9f5ef 100%);
  border-radius: 18px;
  padding: 14px;
  cursor: pointer;
}

.sample-card.active {
  border-color: #b44d12;
  box-shadow: 0 0 0 2px rgba(180, 77, 18, 0.14);
}

.sample-head {
  display: flex;
  justify-content: space-between;
  gap: 8px;
  font-size: 11px;
  color: #7b8794;
}

.sample-title {
  margin-top: 8px;
  font-weight: 700;
  line-height: 1.35;
}

.sample-summary {
  margin-top: 8px;
  font-size: 13px;
  color: #52606d;
  line-height: 1.5;
}

.hidden-file-input {
  display: none;
}

.upload-toolbar {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 10px;
  margin-bottom: 12px;
}

.upload-btn {
  margin-top: 0;
  width: auto;
}

.upload-hint {
  font-size: 12px;
  color: #7b8794;
  line-height: 1.4;
}

.upload-file-chip {
  display: inline-flex;
  align-items: center;
  max-width: 100%;
  margin-bottom: 12px;
  padding: 8px 12px;
  border-radius: 999px;
  background: #f9f5ef;
  color: #102a43;
  font-size: 12px;
  font-family: 'JetBrains Mono', monospace;
}

.manual-input {
  width: 100%;
  min-height: 320px;
  border: 1px solid rgba(16, 42, 67, 0.12);
  border-radius: 18px;
  padding: 14px;
  background: #fcfbf9;
  color: #102a43;
  font: 13px/1.55 'JetBrains Mono', 'Noto Sans SC', monospace;
  resize: vertical;
}

.field-label {
  display: block;
  margin: 10px 0 8px;
  font-size: 12px;
  color: #7b8794;
}

.field-select,
.field-input {
  width: 100%;
  border: 1px solid rgba(16, 42, 67, 0.12);
  border-radius: 14px;
  padding: 12px 14px;
  background: #fff;
}

.button-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
  margin-top: 14px;
}

.button-row.compact {
  margin-top: 12px;
}

.action-btn {
  margin-top: 10px;
  width: 100%;
  border: none;
  border-radius: 14px;
  padding: 13px 16px;
  background: #102a43;
  color: #fff;
  cursor: pointer;
  font-weight: 700;
}

.action-btn.primary {
  background: linear-gradient(135deg, #b44d12 0%, #d97706 100%);
}

.action-btn.ghost,
.action-btn.secondary {
  background: #486581;
}

.action-btn.outline {
  background: transparent;
  color: #102a43;
  border: 1px solid rgba(16, 42, 67, 0.16);
}

.action-btn:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.error-box {
  margin-top: 12px;
  border-radius: 14px;
  padding: 12px;
  background: #fff1f2;
  color: #9f1239;
  font-size: 13px;
}

.preview-panel {
  min-height: 280px;
}

.preview-meta,
.report-meta-row,
.hypothesis-meta {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
  color: #7b8794;
  font-size: 12px;
}

.preview-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
  margin-top: 14px;
}

.preview-card,
.preview-summary-box {
  border: 1px solid rgba(16, 42, 67, 0.08);
  background: linear-gradient(180deg, #fff 0%, #fcfaf6 100%);
  border-radius: 18px;
  padding: 14px;
}

.preview-card-label,
.preview-section-title,
.section-name {
  font-family: 'JetBrains Mono', monospace;
}

.preview-card-label {
  font-size: 11px;
  color: #7b8794;
  text-transform: uppercase;
  letter-spacing: 0.08em;
}

.preview-card-value {
  margin-top: 10px;
  font-size: 24px;
  font-weight: 700;
  color: #102a43;
}

.severity-chip {
  color: #b44d12;
}

.preview-summary-box {
  margin-top: 12px;
}

.preview-section-title {
  font-size: 12px;
  color: #243b53;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.preview-summary-text {
  margin-top: 10px;
  color: #52606d;
  line-height: 1.6;
}

.service-chip-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 12px;
}

.service-chip {
  display: inline-flex;
  align-items: center;
  padding: 8px 10px;
  border-radius: 999px;
  background: #f5efe6;
  color: #102a43;
  font-size: 12px;
  font-family: 'JetBrains Mono', monospace;
}

.timeline-list,
.section-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin-top: 12px;
}

.timeline-item,
.section-item {
  display: grid;
  grid-template-columns: auto 1fr;
  gap: 10px;
  align-items: start;
}

.timeline-index,
.section-length {
  font-family: 'JetBrains Mono', monospace;
  font-size: 11px;
  color: #7b8794;
}

.timeline-text {
  color: #52606d;
  line-height: 1.5;
}

.section-item {
  grid-template-columns: 1fr auto;
}

.preview-markdown,
.report-box {
  margin-top: 14px;
  padding: 16px;
  border-radius: 18px;
  background: #0f1720;
  color: #eef2f7;
  overflow: auto;
  white-space: pre-wrap;
  line-height: 1.55;
  font-size: 13px;
}

.status-grid,
.content-grid {
  display: grid;
  gap: 18px;
}

.status-grid {
  grid-template-columns: repeat(4, minmax(0, 1fr));
}

.status-card {
  background: rgba(255, 255, 255, 0.92);
  border: 1px solid rgba(16, 42, 67, 0.08);
  border-radius: 22px;
  padding: 18px;
}

.status-label {
  font-size: 12px;
  color: #7b8794;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.status-value {
  margin-top: 12px;
  font-size: 22px;
  font-weight: 700;
}

.status-value.mono {
  font-family: 'JetBrains Mono', monospace;
  font-size: 18px;
}

.status-value.severity {
  color: #b44d12;
}

.content-grid {
  grid-template-columns: 1fr 1fr;
}

.empty-box {
  border-radius: 16px;
  padding: 18px;
  background: #f9f5ef;
  color: #7b8794;
}

.hypothesis-list,
.evidence-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.hypothesis-card,
.evidence-item {
  display: grid;
  gap: 12px;
  border: 1px solid rgba(16, 42, 67, 0.08);
  border-radius: 18px;
  padding: 14px;
  background: linear-gradient(180deg, #fff 0%, #fcfaf6 100%);
}

.hypothesis-card {
  grid-template-columns: 56px 1fr;
}

.hypothesis-rank {
  width: 44px;
  height: 44px;
  border-radius: 14px;
  display: grid;
  place-items: center;
  background: #102a43;
  color: #fff;
  font-family: 'JetBrains Mono', monospace;
}

.hypothesis-title {
  font-weight: 700;
  font-size: 16px;
}

.hypothesis-summary,
.evidence-summary {
  color: #52606d;
  line-height: 1.5;
}

.evidence-item {
  grid-template-columns: 180px 1fr auto;
  align-items: start;
}

.evidence-type {
  font-size: 11px;
  color: #b44d12;
  text-transform: uppercase;
  letter-spacing: 0.08em;
}

.evidence-weight {
  font-family: 'JetBrains Mono', monospace;
  color: #7b8794;
}

.report-panel {
  min-height: 320px;
}

@media (max-width: 1200px) {
  .workspace,
  .content-grid,
  .status-grid {
    grid-template-columns: 1fr;
  }

  .preview-grid {
    grid-template-columns: 1fr 1fr;
  }
}

@media (max-width: 720px) {
  .preview-grid {
    grid-template-columns: 1fr;
  }
}
</style>
