import service, { requestWithRetry } from './index'

export function listDiagnoses(limit = 50) {
  return service({
    url: '/api/diagnosis/list',
    method: 'get',
    params: { limit }
  })
}

export function listDossierSamples() {
  return service({
    url: '/api/diagnosis/dossier-samples',
    method: 'get'
  })
}

export function getDossierSample(dossierName) {
  return service({
    url: `/api/diagnosis/dossier-samples/${dossierName}`,
    method: 'get'
  })
}

export function parseDossier(data) {
  return requestWithRetry(() =>
    service({
      url: '/api/diagnosis/dossier/parse',
      method: 'post',
      data
    })
  )
}

export function parseDossierFile(formData) {
  return requestWithRetry(() =>
    service({
      url: '/api/diagnosis/dossier/parse-file',
      method: 'post',
      data: formData,
      headers: {
        'Content-Type': 'multipart/form-data'
      }
    })
  )
}

export function createDiagnosis(data) {
  return requestWithRetry(() =>
    service({
      url: '/api/diagnosis/create',
      method: 'post',
      data
    })
  )
}

export function startDiagnosis(data) {
  return requestWithRetry(() =>
    service({
      url: '/api/diagnosis/start',
      method: 'post',
      data
    })
  )
}

export function getDiagnosisStatus(diagnosisId) {
  return service({
    url: `/api/diagnosis/status/${diagnosisId}`,
    method: 'get'
  })
}

export function buildDiagnosisReport(data) {
  return requestWithRetry(() =>
    service({
      url: '/api/diagnosis/report',
      method: 'post',
      data
    })
  )
}

export function getDiagnosisArtifact(diagnosisId, artifactName) {
  return service({
    url: `/api/diagnosis/artifacts/${diagnosisId}/${artifactName}`,
    method: 'get'
  })
}
