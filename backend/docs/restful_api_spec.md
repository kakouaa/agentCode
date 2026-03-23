# Medical Multi-Agent RESTful API Specification

## 1. Scope
This document defines:
- RESTful API contracts between frontend, orchestration service, and agent modules.
- Implemented prototype endpoints and status codes.
- Unified structured patient medical record JSON standard.

Current prototype endpoints are exposed directly without a global prefix.

## 2. Common Conventions

### 2.1 Headers
- `Content-Type: application/json`
- `Accept: application/json`
- `X-Request-Id: <uuid>` (optional from client, echoed by server)
- `Authorization: Bearer <token>` (when auth is enabled)

### 2.2 Time and ID Rules
- Time fields: ISO 8601 UTC, e.g. `2026-03-18T07:30:00Z`
- IDs: lowercase snake/camel strings or UUID
- Pagination: `page` (1-based), `page_size` (default 20, max 100)

### 2.3 Success Response
Success payloads return endpoint-specific models directly (no global envelope).

```json
{
  "id": 1,
  "title": "Respiratory consultation",
  "description": "Initial online visit"
}
```

### 2.4 Error Response Envelope
```json
{
  "success": false,
  "meta": {
    "request_id": "ad6b3c56-9ec3-4ce0-b7fc-3ca0f40803d9",
    "timestamp": "2026-03-18T07:30:00Z"
  },
  "data": null,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Request validation failed",
    "details": {
      "path": "/agents/triage/run"
    },
    "field_violations": [
      {
        "field": "patient.age_years",
        "message": "must be between 0 and 130",
        "code": "value_error"
      }
    ],
    "retryable": false
  }
}
```

### 2.5 Standard Error Codes
- `BAD_REQUEST` (400)
- `UNAUTHORIZED` (401)
- `FORBIDDEN` (403)
- `NOT_FOUND` (404)
- `CONFLICT` (409)
- `VALIDATION_ERROR` (422)
- `TOO_MANY_REQUESTS` (429)
- `INTERNAL_SERVER_ERROR` (500)

## 3. Module APIs

## 3.1 Case and Session Module

### POST `/cases`
Create a diagnostic case.

Request:
```json
{
  "title": "Respiratory consultation",
  "description": "Initial online visit"
}
```

Response `201`:
```json
{
  "id": 1,
  "title": "Respiratory consultation",
  "description": "Initial online visit"
}
```

### GET `/cases/{case_id}`
Path params:
- `case_id` integer

Response `200`: case object  
Response `404`: `NOT_FOUND`

### POST `/cases/{case_id}/messages`
Append dialogue message.

Request:
```json
{
  "role": "user",
  "content": "I have had fever and cough for two days."
}
```

Response `201`:
```json
{
  "id": 1,
  "role": "user",
  "content": "I have had fever and cough for two days.",
  "created_at": "2026-03-18T07:35:00Z"
}
```

### GET `/cases`
List cases.

Response `200`: case list

### PUT `/cases/{case_id}`
Update a case.

Response `200`: updated case  
Response `404`: `NOT_FOUND`

### DELETE `/cases/{case_id}`
Delete a case.

Response `200`: `{"deleted": true}`  
Response `404`: `NOT_FOUND`

### GET `/cases/{case_id}/messages`
List messages of a case.

Response `200`: message list  
Response `404`: `NOT_FOUND`

## 3.2 Triage Agent Module

### POST `/agents/triage/run`
Convert free text to structured intake.

Request params:
- `case_id` integer, required
- `patient_input` string, required
- `language` string, optional (`zh-CN` default)

Request:
```json
{
  "case_id": 1,
  "patient_input": "发热两天，伴随咳嗽，无胸痛。",
  "language": "zh-CN"
}
```

Response `200` data:
- `case_id`
- `consultation_record_id`
- `medical_record_id`
- `agent_execution_log_id`
- `triage`

### GET `/agents/triage/{case_id}/latest`
Get latest triage result for a case.

Response `200`: triage run response  
Response `404`: `NOT_FOUND`

## 3.3 Diagnosis Agent Module

### POST `/agents/diagnosis/run`
Generate differential diagnosis and evidence.

Request params:
- `case_id` integer, required
- `patient_input` string, required
- `language` string, optional

Response `200` data:
- `case_id`
- `diagnosis_result_id`
- `consultation_record_id`
- `agent_execution_log_id`
- `diagnosis`

### GET `/agents/diagnosis/{case_id}/latest`
Get latest diagnosis result for a case.

Response `200`: diagnosis run response  
Response `404`: `NOT_FOUND`

## 3.4 Safety Review Agent Module

### POST `/agents/review/run`
Perform safety, consistency, and risk checks.

Request params:
- `case_id` integer, required
- `review_input` string, required
- `language` string, optional

Response `200` data:
- `case_id`
- `diagnosis_result_id`
- `consultation_record_id`
- `agent_execution_log_id`
- `review`

### GET `/agents/review/{case_id}/latest`
Get latest review result for a case.

Response `200`: review run response  
Response `404`: `NOT_FOUND`

## 3.5 Report Agent Module

### POST `/agents/report/run`
Generate normalized structured report.

Request params:
- `case_id` integer, required
- `report_input` string, required
- `language` string, optional

Response `200` data:
- `case_id`
- `diagnosis_result_id`
- `medical_record_id`
- `consultation_record_id`
- `agent_execution_log_id`
- `report`

### GET `/agents/report/{case_id}/latest`
Get latest report result for a case.

Response `200`: report run response  
Response `404`: `NOT_FOUND`

## 3.6 RAG Retrieval Module

### POST `/rag/index`
Upsert 文档并完成分块向量索引（ChromaDB）。

Request params:
- `documents[]` required
- `documents[].department` optional
- `documents[].language` optional
- `embedding_model` optional
- `namespace` optional
- `chunk_size` optional (default 500)

Response `202` data:
```json
{
  "job_id": "b7ccefaf-0ce4-4b06-9505-0a5bf90fa1f4",
  "accepted_count": 2
}
```

### POST `/rag/retrieve`
按查询在 ChromaDB 中进行向量召回并返回知识切片。

Request params:
- `query` string, required
- `top_k` integer, optional (default 5, max 20)
- `filters.source_type` optional
- `filters.department` optional
- `filters.language` optional

Response `200` data:
- `chunks[]`: `{source_id, title, section, snippet, score, source_type, published_at}`

## 3.7 Orchestration Module

### POST `/cases/{case_id}/runs`
Asynchronously run full pipeline.

Request params:
- `note` string, optional

Response `202` data:
```json
{
  "run_id": "123"
}
```

### GET `/cases/{case_id}/runs/{run_id}`
Response data:
- `status` (`queued|running|succeeded|failed`)
- `created_at`, `finished_at`
- `output` (when succeeded)
- `error` (when failed)

### GET `/cases/{case_id}/runs`
List all run summaries for a case.

Response `200`: run summary list

## 4. Structured Medical Record JSON Standard

Canonical model: `StructuredMedicalRecord`  
Runtime schema endpoint: `GET /standards/patient-record/schema`  
Runtime example endpoint: `GET /standards/patient-record/example`

## 4.1 Top-Level Fields
- `schema_version` string
- `record_id` string
- `case_id` integer nullable
- `language` string
- `created_at` datetime
- `updated_at` datetime
- `patient` object
- `encounter` object
- `history` object
- `exam` object
- `investigations` object
- `assessment` object
- `review` object
- `plan` object
- `citations[]` object
- `agent_trace[]` object
- `disclaimer` string

## 4.2 Key Nested Objects
- `patient`: demographics and contact info.
- `encounter`: chief complaint and visit context.
- `history`: present illness, past/family/social history, allergies, medication history.
- `exam`: vital signs and physical findings.
- `investigations`: lab and imaging results.
- `assessment`: differential diagnosis list, confidence, ICD-10.
- `review`: safety level and risk controls.
- `plan`: disposition, tests, medication recommendation, follow-up.
- `citations`: RAG evidence references.
- `agent_trace`: step-by-step outputs from triage, diagnosis, review, and report stages.

## 4.3 Validation Rules
- `age_years` in `[0, 130]`
- `triage_level` in `[1, 5]`
- `confidence`, `likelihood`, `relevance_score` in `[0, 1]`
- `spo2_percent` in `[0, 100]`
- Enumerations must use controlled values from schema

## 5. Backward Compatibility
- Additive changes only for minor versions:
  - Add optional fields
  - Add non-breaking enum values
- Breaking changes require `schema_version` and API major version bump
