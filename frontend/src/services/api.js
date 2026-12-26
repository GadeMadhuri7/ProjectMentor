const configuredBaseUrl = (import.meta.env.VITE_API_BASE_URL || '').replace(/\/$/, '')
const apiBaseUrl = configuredBaseUrl.endsWith('/api') || configuredBaseUrl === '/api'
  ? configuredBaseUrl
  : `${configuredBaseUrl}/api`

export async function request(path, options = {}) {
  let response
  const headers = options.body instanceof FormData
    ? { ...options.headers }
    : { 'Content-Type': 'application/json', ...options.headers }

  try {
    response = await fetch(`${apiBaseUrl}${path}`, {
      headers,
      ...options,
    })
  } catch {
    throw new Error('Unable to connect to the ProjectMentor API.')
  }

  if (!response.ok) {
    const body = await response.json().catch(() => null)
    const detail = Array.isArray(body?.detail)
      ? body.detail.map((item) => item.msg || item.message).filter(Boolean).join(' ')
      : body?.detail
    throw new Error(detail || 'The request could not be completed.')
  }

  if (response.status === 204) return null
  return response.json()
}

export function checkHealth() {
  return request('/health')
}

export function analyzeProject(file, projectId) {
  const formData = new FormData()
  formData.append('file', file)
  formData.append('project_id', projectId)
  return request('/projects/analyze', {
    method: 'POST',
    headers: {},
    body: formData,
  })
}

export function generateProjectEmbeddings(projectId) {
  return request(`/projects/${projectId}/embeddings`, {
    method: 'POST',
  })
}

export function askProjectAssistant(projectId, question, conversation) {
  return request(`/projects/${projectId}/assistant`, {
    method: 'POST',
    body: JSON.stringify({ question, conversation }),
  })
}