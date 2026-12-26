import { request } from '../services/api'

export function getProjects() {
  return request('/projects')
}

export function getProject(projectId) {
  return request(`/projects/${projectId}`)
}

export function createProject(project) {
  return request('/projects', {
    method: 'POST',
    body: JSON.stringify(project),
  })
}

export function updateProject(projectId, project) {
  return request(`/projects/${projectId}`, {
    method: 'PUT',
    body: JSON.stringify(project),
  })
}

export function patchProject(projectId, project) {
  return request(`/projects/${projectId}`, {
    method: 'PATCH',
    body: JSON.stringify(project),
  })
}

export function deleteProject(projectId) {
  return request(`/projects/${projectId}`, {
    method: 'DELETE',
  })
}