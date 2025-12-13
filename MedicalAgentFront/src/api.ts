import type { AgentResponseDto, CaseSummaryResponse, CreateCaseRequest, RunAgentRequest } from './types'

async function readError(res: Response): Promise<string> {
  const text = await res.text().catch(() => '')
  if (!text) return `${res.status} ${res.statusText}`
  try {
    const json = JSON.parse(text)
    return json.title || json.detail || json.message || text
  } catch {
    return text
  }
}

export async function createCase(payload: CreateCaseRequest): Promise<CaseSummaryResponse> {
  const res = await fetch('/api/cases', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
  if (!res.ok) throw new Error(await readError(res))
  return res.json()
}

export async function getCase(caseId: string): Promise<CaseSummaryResponse> {
  const res = await fetch(`/api/cases/${encodeURIComponent(caseId)}`)
  if (!res.ok) throw new Error(await readError(res))
  return res.json()
}

export async function runAgent(caseId: string, payload: RunAgentRequest): Promise<AgentResponseDto> {
  const res = await fetch(`/api/cases/${encodeURIComponent(caseId)}/agent/runs`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
  if (!res.ok) throw new Error(await readError(res))
  return res.json()
}

