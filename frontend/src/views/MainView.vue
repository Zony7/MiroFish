<template>
  <div class="main-view">
    <!-- Header -->
    <header class="app-header">
      <div class="header-left">
        <div class="brand" @click="router.push('/')">MIROFISH</div>
      </div>
      
      <div class="header-center">
        <div class="view-switcher">
          <button 
            v-for="mode in ['graph', 'split', 'workbench']" 
            :key="mode"
            class="switch-btn"
            :class="{ active: viewMode === mode }"
            @click="viewMode = mode"
          >
            {{ { graph: '图谱', split: '双栏', workbench: '工作台' }[mode] }}
          </button>
        </div>
      </div>

      <div class="header-right">
        <div class="workflow-step">
          <span class="step-num">Step {{ currentStep }}/5</span>
          <span class="step-name">{{ stepNames[currentStep - 1] }}</span>
        </div>
        <div class="step-divider"></div>
        <span class="status-indicator" :class="statusClass">
          <span class="dot"></span>
          {{ statusText }}
        </span>
      </div>
    </header>

    <!-- Main Content Area -->
    <main class="content-area">
      <!-- Left Panel: Graph -->
      <div class="panel-wrapper left" :style="leftPanelStyle">
        <GraphPanel 
          :graphData="graphData"
          :loading="graphLoading"
          :currentPhase="currentPhase"
          @refresh="refreshGraph"
          @toggle-maximize="toggleMaximize('graph')"
        />
      </div>

      <!-- Right Panel: Step Components -->
      <div class="panel-wrapper right" :style="rightPanelStyle">
        <!-- Step 1: 图谱构建 -->
        <Step1GraphBuild 
          v-if="currentStep === 1"
          :currentPhase="currentPhase"
          :projectData="projectData"
          :ontologyProgress="ontologyProgress"
          :buildProgress="buildProgress"
          :graphData="graphData"
          :systemLogs="systemLogs"
          @next-step="handleNextStep"
        />
        <Step2DiagnosisSetup
          v-else-if="currentStep === 2"
          :projectData="projectData"
          :graphData="graphData"
          :draft="diagnosisDraft"
          :diagnosis="diagnosisData"
          :creatingDiagnosis="creatingDiagnosis"
          @go-back="handleGoBack"
          @update-draft="updateDiagnosisDraft"
          @create-diagnosis="handleCreateDiagnosis"
          @next-step="handleNextStep"
        />
        <Step3DiagnosisRun
          v-else-if="currentStep === 3"
          :diagnosis="diagnosisData"
          :task="diagnosisTask"
          :startingDiagnosis="startingDiagnosis"
          :systemLogs="systemLogs"
          @go-back="handleGoBack"
          @start-diagnosis="handleStartDiagnosis"
          @next-step="handleNextStep"
        />
        <Step4DiagnosisReport
          v-else-if="currentStep === 4"
          :diagnosis="diagnosisData"
          :reportContent="reportContent"
          :reportBuilding="reportBuilding"
          @go-back="handleGoBack"
          @build-report="handleBuildReport"
          @next-step="handleNextStep"
        />
        <Step5DiagnosisArtifacts
          v-else-if="currentStep === 5"
          :diagnosis="diagnosisData"
          :artifacts="diagnosisArtifacts"
          :reportContent="reportContent"
          @go-back="handleGoBack"
        />
      </div>
    </main>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import GraphPanel from '../components/GraphPanel.vue'
import Step1GraphBuild from '../components/Step1GraphBuild.vue'
import Step2DiagnosisSetup from '../components/Step2DiagnosisSetup.vue'
import Step3DiagnosisRun from '../components/Step3DiagnosisRun.vue'
import Step4DiagnosisReport from '../components/Step4DiagnosisReport.vue'
import Step5DiagnosisArtifacts from '../components/Step5DiagnosisArtifacts.vue'
import { generateOntology, getProject, buildGraph, getTaskStatus, getGraphData } from '../api/graph'
import {
  listDiagnoses,
  createDiagnosis,
  startDiagnosis,
  getDiagnosisStatus,
  buildDiagnosisReport,
  getDiagnosisArtifact
} from '../api/diagnosis'
import { getPendingUpload, clearPendingUpload } from '../store/pendingUpload'

const route = useRoute()
const router = useRouter()

// Layout State
const viewMode = ref('split') // graph | split | workbench

// Step State
const currentStep = ref(1)
const stepNames = ['图谱构建', '诊断上下文', '启动诊断', 'RCA 报告', '诊断工件']

// Data State
const currentProjectId = ref(route.params.projectId)
const loading = ref(false)
const graphLoading = ref(false)
const error = ref('')
const projectData = ref(null)
const graphData = ref(null)
const currentPhase = ref(-1) // -1: Upload, 0: Ontology, 1: Build, 2: Complete
const ontologyProgress = ref(null)
const buildProgress = ref(null)
const systemLogs = ref([])
const diagnosisDraft = ref({
  incidentTitle: '',
  incidentSummary: '',
  diagnosisGoal: '',
  dossierMarkdown: ''
})
const diagnosisData = ref(null)
const diagnosisTask = ref(null)
const diagnosisArtifacts = ref({
  analysisPlan: null,
  evidence: null,
  hypotheses: null,
  severity: null,
  incidentDossier: null
})
const reportContent = ref('')
const creatingDiagnosis = ref(false)
const startingDiagnosis = ref(false)
const reportBuilding = ref(false)
const lastDiagnosisMessage = ref('')

// Polling timers
let pollTimer = null
let graphPollTimer = null
let diagnosisPollTimer = null

// --- Computed Layout Styles ---
const leftPanelStyle = computed(() => {
  if (viewMode.value === 'graph') return { width: '100%', opacity: 1, transform: 'translateX(0)' }
  if (viewMode.value === 'workbench') return { width: '0%', opacity: 0, transform: 'translateX(-20px)' }
  return { width: '50%', opacity: 1, transform: 'translateX(0)' }
})

const rightPanelStyle = computed(() => {
  if (viewMode.value === 'workbench') return { width: '100%', opacity: 1, transform: 'translateX(0)' }
  if (viewMode.value === 'graph') return { width: '0%', opacity: 0, transform: 'translateX(20px)' }
  return { width: '50%', opacity: 1, transform: 'translateX(0)' }
})

// --- Status Computed ---
const statusClass = computed(() => {
  if (error.value) return 'error'
  if (diagnosisData.value?.status === 'completed') return 'completed'
  if (diagnosisData.value?.status === 'running') return 'processing'
  if (currentPhase.value >= 2) return 'completed'
  return 'processing'
})

const statusText = computed(() => {
  if (error.value) return 'Error'
  if (diagnosisData.value?.status === 'completed') return 'Diagnosis Ready'
  if (diagnosisData.value?.status === 'running') return 'Running Diagnosis'
  if (diagnosisData.value?.diagnosis_id) return 'Diagnosis Context Ready'
  if (currentPhase.value >= 2) return 'Ready'
  if (currentPhase.value === 1) return 'Building Graph'
  if (currentPhase.value === 0) return 'Generating Ontology'
  return 'Initializing'
})

// --- Helpers ---
const addLog = (msg) => {
  const time = new Date().toLocaleTimeString('en-US', { hour12: false, hour: '2-digit', minute: '2-digit', second: '2-digit' }) + '.' + new Date().getMilliseconds().toString().padStart(3, '0')
  systemLogs.value.push({ time, msg })
  // Keep last 100 logs
  if (systemLogs.value.length > 100) {
    systemLogs.value.shift()
  }
}

const resetDiagnosisState = () => {
  diagnosisData.value = null
  diagnosisTask.value = null
  diagnosisArtifacts.value = {
    analysisPlan: null,
    evidence: null,
    hypotheses: null,
    severity: null,
    incidentDossier: null
  }
  reportContent.value = ''
  lastDiagnosisMessage.value = ''
}

const initDiagnosisDraft = (project = null) => {
  diagnosisDraft.value = {
    incidentTitle: diagnosisDraft.value.incidentTitle || project?.name || '',
    incidentSummary: diagnosisDraft.value.incidentSummary || '',
    diagnosisGoal:
      diagnosisDraft.value.diagnosisGoal ||
      project?.simulation_requirement ||
      '请基于图谱与上传材料判断严重度、给出根因候选，并预测未来 30 分钟影响扩散趋势。',
    dossierMarkdown: diagnosisDraft.value.dossierMarkdown || ''
  }
}

const updateDiagnosisDraft = (nextDraft) => {
  diagnosisDraft.value = { ...diagnosisDraft.value, ...nextDraft }
}

// --- Layout Methods ---
const toggleMaximize = (target) => {
  if (viewMode.value === target) {
    viewMode.value = 'split'
  } else {
    viewMode.value = target
  }
}

const handleNextStep = (params = {}) => {
  if (currentStep.value < 5) {
    currentStep.value++
    addLog(`进入 Step ${currentStep.value}: ${stepNames[currentStep.value - 1]}`)
  }
}

const handleGoBack = () => {
  if (currentStep.value > 1) {
    currentStep.value--
    addLog(`返回 Step ${currentStep.value}: ${stepNames[currentStep.value - 1]}`)
  }
}

// --- Data Logic ---

const initProject = async () => {
  addLog('Project view initialized.')
  if (currentProjectId.value === 'new') {
    await handleNewProject()
  } else {
    await loadProject()
  }
}

const handleNewProject = async () => {
  const pending = getPendingUpload()
  if (!pending.isPending || pending.files.length === 0) {
    error.value = 'No pending files found.'
    addLog('Error: No pending files found for new project.')
    return
  }
  
  try {
    loading.value = true
    currentPhase.value = 0
    ontologyProgress.value = { message: 'Uploading and analyzing docs...' }
    addLog('Starting ontology generation: Uploading files...')
    
    const formData = new FormData()
    pending.files.forEach(f => formData.append('files', f))
    formData.append('simulation_requirement', pending.simulationRequirement)
    formData.append('ontology_mode', 'fault_diagnosis')
    formData.append('project_name', 'MimoRoot Fault Diagnosis')
    
    const res = await generateOntology(formData)
    if (res.success) {
      clearPendingUpload()
      currentProjectId.value = res.data.project_id
      projectData.value = res.data
      initDiagnosisDraft(res.data)
      resetDiagnosisState()
      
      router.replace({ name: 'Process', params: { projectId: res.data.project_id } })
      ontologyProgress.value = null
      addLog(`Ontology generated successfully for project ${res.data.project_id}`)
      await startBuildGraph()
    } else {
      error.value = res.error || 'Ontology generation failed'
      addLog(`Error generating ontology: ${error.value}`)
    }
  } catch (err) {
    error.value = err.message
    addLog(`Exception in handleNewProject: ${err.message}`)
  } finally {
    loading.value = false
  }
}

const loadProject = async () => {
  try {
    loading.value = true
    addLog(`Loading project ${currentProjectId.value}...`)
    const res = await getProject(currentProjectId.value)
    if (res.success) {
      projectData.value = res.data
      initDiagnosisDraft(res.data)
      updatePhaseByStatus(res.data.status)
      addLog(`Project loaded. Status: ${res.data.status}`)
      
      if (res.data.status === 'ontology_generated' && !res.data.graph_id) {
        await startBuildGraph()
      } else if (res.data.status === 'graph_building' && res.data.graph_build_task_id) {
        currentPhase.value = 1
        startPollingTask(res.data.graph_build_task_id)
        startGraphPolling()
      } else if (res.data.status === 'graph_completed' && res.data.graph_id) {
        currentPhase.value = 2
        await loadGraph(res.data.graph_id)
        await loadExistingDiagnosis()
      }
    } else {
      error.value = res.error
      addLog(`Error loading project: ${res.error}`)
    }
  } catch (err) {
    error.value = err.message
    addLog(`Exception in loadProject: ${err.message}`)
  } finally {
    loading.value = false
  }
}

const updatePhaseByStatus = (status) => {
  switch (status) {
    case 'created':
    case 'ontology_generated': currentPhase.value = 0; break;
    case 'graph_building': currentPhase.value = 1; break;
    case 'graph_completed': currentPhase.value = 2; break;
    case 'failed': error.value = 'Project failed'; break;
  }
}

const startBuildGraph = async () => {
  try {
    currentPhase.value = 1
    buildProgress.value = { progress: 0, message: 'Starting build...' }
    addLog('Initiating graph build...')
    
    const res = await buildGraph({ project_id: currentProjectId.value })
    if (res.success) {
      addLog(`Graph build task started. Task ID: ${res.data.task_id}`)
      startGraphPolling()
      startPollingTask(res.data.task_id)
    } else {
      error.value = res.error
      addLog(`Error starting build: ${res.error}`)
    }
  } catch (err) {
    error.value = err.message
    addLog(`Exception in startBuildGraph: ${err.message}`)
  }
}

const startGraphPolling = () => {
  addLog('Started polling for graph data...')
  fetchGraphData()
  graphPollTimer = setInterval(fetchGraphData, 10000)
}

const fetchGraphData = async () => {
  try {
    // Refresh project info to check for graph_id
    const projRes = await getProject(currentProjectId.value)
    if (projRes.success && projRes.data.graph_id) {
      const gRes = await getGraphData(projRes.data.graph_id)
      if (gRes.success) {
        graphData.value = gRes.data
        const nodeCount = gRes.data.node_count || gRes.data.nodes?.length || 0
        const edgeCount = gRes.data.edge_count || gRes.data.edges?.length || 0
        addLog(`Graph data refreshed. Nodes: ${nodeCount}, Edges: ${edgeCount}`)
      }
    }
  } catch (err) {
    console.warn('Graph fetch error:', err)
  }
}

const startPollingTask = (taskId) => {
  pollTaskStatus(taskId)
  pollTimer = setInterval(() => pollTaskStatus(taskId), 2000)
}

const pollTaskStatus = async (taskId) => {
  try {
    const res = await getTaskStatus(taskId)
    if (res.success) {
      const task = res.data
      
      // Log progress message if it changed
      if (task.message && task.message !== buildProgress.value?.message) {
        addLog(task.message)
      }
      
      buildProgress.value = { progress: task.progress || 0, message: task.message }
      
      if (task.status === 'completed') {
        addLog('Graph build task completed.')
        stopPolling()
        stopGraphPolling() // Stop polling, do final load
        currentPhase.value = 2
        
        // Final load
        const projRes = await getProject(currentProjectId.value)
        if (projRes.success && projRes.data.graph_id) {
            projectData.value = projRes.data
            initDiagnosisDraft(projRes.data)
            await loadGraph(projRes.data.graph_id)
            await loadExistingDiagnosis()
        }
      } else if (task.status === 'failed') {
        stopPolling()
        error.value = task.error
        addLog(`Graph build task failed: ${task.error}`)
      }
    }
  } catch (e) {
    console.error(e)
  }
}

const loadGraph = async (graphId) => {
  graphLoading.value = true
  addLog(`Loading full graph data: ${graphId}`)
  try {
    const res = await getGraphData(graphId)
    if (res.success) {
      graphData.value = res.data
      addLog('Graph data loaded successfully.')
    } else {
      addLog(`Failed to load graph data: ${res.error}`)
    }
  } catch (e) {
    addLog(`Exception loading graph: ${e.message}`)
  } finally {
    graphLoading.value = false
  }
}

const refreshGraph = () => {
  if (projectData.value?.graph_id) {
    addLog('Manual graph refresh triggered.')
    loadGraph(projectData.value.graph_id)
  }
}

const loadExistingDiagnosis = async () => {
  if (!currentProjectId.value || currentProjectId.value === 'new') return

  try {
    const res = await listDiagnoses(100)
    const match = (res.data || []).find(item => item.project_id === currentProjectId.value)
    if (!match) return

    diagnosisData.value = match
    diagnosisDraft.value = {
      ...diagnosisDraft.value,
      incidentTitle: match.incident_title || diagnosisDraft.value.incidentTitle,
      incidentSummary: match.incident_summary || diagnosisDraft.value.incidentSummary,
      diagnosisGoal: match.diagnosis_goal || diagnosisDraft.value.diagnosisGoal
    }
    addLog(`Loaded existing diagnosis: ${match.diagnosis_id}`)

    if (match.status === 'running' || match.status === 'preparing') {
      currentStep.value = 3
      startDiagnosisPolling(match.diagnosis_id)
      return
    }

    if (match.status === 'completed') {
      currentStep.value = 4
      await loadDiagnosisArtifacts(match.diagnosis_id)
      return
    }

    currentStep.value = 2
  } catch (err) {
    console.warn('Failed to load existing diagnosis:', err)
  }
}

const readArtifact = async (diagnosisId, artifactName) => {
  try {
    const res = await getDiagnosisArtifact(diagnosisId, artifactName)
    return res.data
  } catch {
    return null
  }
}

const loadDiagnosisArtifacts = async (diagnosisId) => {
  const [analysisPlan, evidence, hypotheses, severity, incidentDossier, reportArtifact] = await Promise.all([
    readArtifact(diagnosisId, 'analysis_plan.json'),
    readArtifact(diagnosisId, 'evidence.json'),
    readArtifact(diagnosisId, 'hypotheses.json'),
    readArtifact(diagnosisId, 'severity.json'),
    readArtifact(diagnosisId, 'incident_dossier.json'),
    readArtifact(diagnosisId, 'report.md')
  ])

  diagnosisArtifacts.value = {
    analysisPlan,
    evidence,
    hypotheses,
    severity,
    incidentDossier
  }

  if (reportArtifact?.content) {
    reportContent.value = reportArtifact.content
  }
}

const handleCreateDiagnosis = async () => {
  if (!projectData.value?.project_id || !projectData.value?.graph_id) return

  try {
    creatingDiagnosis.value = true
    addLog('Creating diagnosis context...')
    const res = await createDiagnosis({
      project_id: projectData.value.project_id,
      graph_id: projectData.value.graph_id,
      incident_title: diagnosisDraft.value.incidentTitle || projectData.value.name || 'Unnamed Incident',
      incident_summary: diagnosisDraft.value.incidentSummary || '',
      diagnosis_goal: diagnosisDraft.value.diagnosisGoal || '',
      dossier_markdown: diagnosisDraft.value.dossierMarkdown || ''
    })

    diagnosisData.value = res.data.diagnosis
    diagnosisTask.value = null
    diagnosisArtifacts.value = {
      analysisPlan: null,
      evidence: null,
      hypotheses: null,
      severity: null,
      incidentDossier: null
    }
    reportContent.value = ''
    addLog(`Diagnosis context ready: ${diagnosisData.value?.diagnosis_id}`)
  } catch (err) {
    error.value = err.message
    addLog(`Create diagnosis failed: ${err.message}`)
  } finally {
    creatingDiagnosis.value = false
  }
}

const startDiagnosisPolling = (diagnosisId) => {
  stopDiagnosisPolling()
  pollDiagnosis(diagnosisId)
  diagnosisPollTimer = setInterval(() => pollDiagnosis(diagnosisId), 3000)
}

const handleStartDiagnosis = async () => {
  if (!diagnosisData.value?.diagnosis_id) return

  try {
    startingDiagnosis.value = true
    addLog(`Starting diagnosis run: ${diagnosisData.value.diagnosis_id}`)
    const res = await startDiagnosis({ diagnosis_id: diagnosisData.value.diagnosis_id })
    diagnosisData.value = res.data.diagnosis || diagnosisData.value
    diagnosisTask.value = {
      ...(diagnosisTask.value || {}),
      task_id: res.data.task_id,
      progress: 0,
      status: 'running',
      message: res.data.message
    }
    currentStep.value = 3
    startDiagnosisPolling(diagnosisData.value.diagnosis_id)
  } catch (err) {
    error.value = err.message
    addLog(`Start diagnosis failed: ${err.message}`)
    startingDiagnosis.value = false
  }
}

const pollDiagnosis = async (diagnosisId) => {
  try {
    const res = await getDiagnosisStatus(diagnosisId)
    const nextDiagnosis = res.data.diagnosis
    const nextTask = res.data.task

    diagnosisData.value = nextDiagnosis
    diagnosisTask.value = nextTask

    if (nextTask?.message && nextTask.message !== lastDiagnosisMessage.value) {
      addLog(nextTask.message)
      lastDiagnosisMessage.value = nextTask.message
    }

    if (nextDiagnosis?.status === 'completed') {
      stopDiagnosisPolling()
      startingDiagnosis.value = false
      currentStep.value = 4
      addLog('Diagnosis run completed.')
      await loadDiagnosisArtifacts(diagnosisId)
    } else if (nextDiagnosis?.status === 'failed') {
      stopDiagnosisPolling()
      startingDiagnosis.value = false
      error.value = nextDiagnosis.error || nextTask?.error || 'Diagnosis failed'
      addLog(`Diagnosis failed: ${error.value}`)
    }
  } catch (err) {
    console.warn('Diagnosis polling failed:', err)
  }
}

const handleBuildReport = async () => {
  if (!diagnosisData.value?.diagnosis_id) return

  try {
    reportBuilding.value = true
    addLog(`Building diagnosis report: ${diagnosisData.value.diagnosis_id}`)
    const res = await buildDiagnosisReport({ diagnosis_id: diagnosisData.value.diagnosis_id })
    reportContent.value = res.data.markdown || ''
    addLog('Diagnosis report generated.')
    await loadDiagnosisArtifacts(diagnosisData.value.diagnosis_id)
    currentStep.value = 4
  } catch (err) {
    error.value = err.message
    addLog(`Build report failed: ${err.message}`)
  } finally {
    reportBuilding.value = false
  }
}

const stopPolling = () => {
  if (pollTimer) {
    clearInterval(pollTimer)
    pollTimer = null
  }
}

const stopGraphPolling = () => {
  if (graphPollTimer) {
    clearInterval(graphPollTimer)
    graphPollTimer = null
    addLog('Graph polling stopped.')
  }
}

const stopDiagnosisPolling = () => {
  if (diagnosisPollTimer) {
    clearInterval(diagnosisPollTimer)
    diagnosisPollTimer = null
  }
}

onMounted(() => {
  initProject()
})

onUnmounted(() => {
  stopPolling()
  stopGraphPolling()
  stopDiagnosisPolling()
})
</script>

<style scoped>
.main-view {
  height: 100vh;
  display: flex;
  flex-direction: column;
  background: #FFF;
  overflow: hidden;
  font-family: 'Space Grotesk', 'Noto Sans SC', system-ui, sans-serif;
}

/* Header */
.app-header {
  height: 60px;
  border-bottom: 1px solid #EAEAEA;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;
  background: #FFF;
  z-index: 100;
  position: relative;
}

.header-center {
  position: absolute;
  left: 50%;
  transform: translateX(-50%);
}

.brand {
  font-family: 'JetBrains Mono', monospace;
  font-weight: 800;
  font-size: 18px;
  letter-spacing: 1px;
  cursor: pointer;
}

.view-switcher {
  display: flex;
  background: #F5F5F5;
  padding: 4px;
  border-radius: 6px;
  gap: 4px;
}

.switch-btn {
  border: none;
  background: transparent;
  padding: 6px 16px;
  font-size: 12px;
  font-weight: 600;
  color: #666;
  border-radius: 4px;
  cursor: pointer;
  transition: all 0.2s;
}

.switch-btn.active {
  background: #FFF;
  color: #000;
  box-shadow: 0 2px 4px rgba(0,0,0,0.05);
}

.status-indicator {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
  color: #666;
  font-weight: 500;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 16px;
}

.workflow-step {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
}

.step-num {
  font-family: 'JetBrains Mono', monospace;
  font-weight: 700;
  color: #999;
}

.step-name {
  font-weight: 700;
  color: #000;
}

.step-divider {
  width: 1px;
  height: 14px;
  background-color: #E0E0E0;
}

.dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #CCC;
}

.status-indicator.processing .dot { background: #FF5722; animation: pulse 1s infinite; }
.status-indicator.completed .dot { background: #4CAF50; }
.status-indicator.error .dot { background: #F44336; }

@keyframes pulse { 50% { opacity: 0.5; } }

/* Content */
.content-area {
  flex: 1;
  display: flex;
  position: relative;
  overflow: hidden;
}

.panel-wrapper {
  height: 100%;
  overflow: hidden;
  transition: width 0.4s cubic-bezier(0.25, 0.8, 0.25, 1), opacity 0.3s ease, transform 0.3s ease;
  will-change: width, opacity, transform;
}

.panel-wrapper.left {
  border-right: 1px solid #EAEAEA;
}
</style>
