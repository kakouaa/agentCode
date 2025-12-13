export type CreateCaseRequest = {
  patientName: string
  age: number
  gender?: string | null
  chiefComplaint: string
  reportedSymptoms: string[]
}

export type AgentMessage = {
  role: string
  content: string
  timestamp: string
  toolName?: string | null
}

export type CaseSummaryResponse = {
  id: string
  patientName: string
  age: number
  gender?: string | null
  chiefComplaint: string
  reportedSymptoms: string[]
  status: string
  createdAt: string
  updatedAt?: string | null
  timeline: AgentMessage[]
}

export type RunAgentRequest = {
  prompt: string
}

export type AgentResponseDto = {
  caseId: string
  responseText: string
  timeline: AgentMessage[]
}

