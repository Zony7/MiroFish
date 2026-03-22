import { createRouter, createWebHistory } from 'vue-router'
import Home from '../views/Home.vue'
import Process from '../views/MainView.vue'
import DiagnosisView from '../views/DiagnosisView.vue'

const routes = [
  {
    path: '/',
    name: 'Home',
    component: Home
  },
  {
    path: '/process/:projectId',
    name: 'Process',
    component: Process,
    props: true
  },
  {
    path: '/simulation/:simulationId',
    redirect: '/'
  },
  {
    path: '/simulation/:simulationId/start',
    redirect: '/'
  },
  {
    path: '/report/:reportId',
    redirect: '/'
  },
  {
    path: '/interaction/:reportId',
    redirect: '/'
  },
  {
    path: '/diagnosis/:diagnosisId?',
    name: 'Diagnosis',
    component: DiagnosisView,
    props: true
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

export default router
