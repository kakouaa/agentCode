# Triage Agent (Microsoft Agent Framework)

## What Is Implemented
- A triage agent endpoint is added:
  - `POST /agents/triage/run`
- The endpoint runs Microsoft Agent Framework (Azure provider) flow:
  - `AzureOpenAIResponsesClient(...).as_agent(...).run(...)`
- File:
  - `backend/app/triage_agent.py`

## Request
```json
{
  "patient_input": "发热两天，伴咳嗽，体温38.5",
  "language": "zh-CN",
  "case_id": 1
}
```

## Response
```json
{
  "framework": "Microsoft Agent Framework",
  "agent_name": "TriageAgent",
  "result": {
    "chief_complaint": "发热两天伴咳嗽",
    "symptoms": [
      { "name": "发热", "duration": "2天", "severity": "中等" }
    ],
    "risk_level": "medium",
    "recommended_department": "呼吸内科",
    "missing_information": ["基础病史", "过敏史"],
    "triage_notes": "..."
  }
}
```

## Required Environment Variables
- `AZURE_AI_PROJECT_ENDPOINT`
- `AZURE_OPENAI_RESPONSES_DEPLOYMENT_NAME`

Optional:
- Use existing `.env` loader in `backend/app/db.py`; place values in project `.env`.

## Runtime Requirements
- `agent-framework` requires Python `>=3.10`.
- Current project interpreter is `3.9`, so real MAF execution will fail until Python is upgraded.

## Local Mock Mode
- If `patient_input` starts with `[mock]`, endpoint returns mock output for frontend integration.
- Example:
```json
{
  "patient_input": "[mock] 发热两天",
  "language": "zh-CN"
}
```

