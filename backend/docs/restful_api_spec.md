# Medical Multi-Agent RESTful API Specification

## 1. Scope
This document defines:
- RESTful API contracts between frontend, orchestration service, and agent modules.
- Unified request/response/error formats.
- Unified structured patient medical record JSON standard.

Recommended API prefix: `/api/v1`  
Current prototype endpoints can be mapped 1:1 to this prefix.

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

### 2.3 Success Response Envelope
```json
{
  "success": true,
  "meta": {
    "request_id": "ad6b3c56-9ec3-4ce0-b7fc-3ca0f40803d9",
    "timestamp": "2026-03-18T07:30:00Z"
  },
  "data": {},
  "error": null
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
      "path": "/api/v1/triage"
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

### POST `/api/v1/cases`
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

### GET `/api/v1/cases/{case_id}`
Path params:
- `case_id` integer

Response `200`: case object  
Response `404`: `NOT_FOUND`

### POST `/api/v1/cases/{case_id}/messages`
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

## 3.2 Triage Agent Module

### POST `/api/v1/triage`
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
- `chief_complaint`
- `symptom_items[]`
- `triage_level`
- `missing_questions[]`

## 3.3 Diagnosis Agent Module

### POST `/api/v1/diagnosis`
Generate differential diagnosis and evidence.

Request params:
- `case_id` integer, required
- `triage_result` object, required
- `rag_context[]` object, optional

Response `200` data:
- `differential_diagnoses[]`
- `most_likely_diagnosis`
- `reasoning_summary`
- `confidence` (0-1)
- `icd10_codes[]`

## 3.4 Safety Review Agent Module

### POST `/api/v1/review`
Perform safety, consistency, and risk checks.

Request params:
- `case_id` integer, required
- `diagnosis_result` object, required
- `patient_constraints` object, optional

Response `200` data:
- `safety_level` (`low|medium|high|critical`)
- `consistency_checks[]`
- `risk_alerts[]`
- `blocked_recommendations[]`

## 3.5 Report Agent Module

### POST `/api/v1/report`
Generate normalized structured report.

Request params:
- `case_id` integer, required
- `triage_result` object, required
- `diagnosis_result` object, required
- `review_result` object, required

Response `200` data:
- `record` (`StructuredMedicalRecord`)
- `summary_markdown`
- `report_version`

## 3.6 RAG Retrieval Module

### POST `/api/v1/rag/retrieve`
Retrieve medical evidence snippets.

Request params:
- `query` string, required
- `top_k` integer, optional (default 5, max 20)
- `filters` object, optional (`source_type`, `department`, `language`)

Response `200` data:
- `chunks[]`: `{source_id, title, section, snippet, score, source_type, published_at}`

### POST `/api/v1/rag/index`
Upsert documents to vector index.

Request params:
- `documents[]`, required
- `embedding_model`, optional
- `namespace`, optional

Response `202` data:
- `job_id`
- `accepted_count`

## 3.7 Orchestration Module

### POST `/api/v1/cases/{case_id}/runs`
Asynchronously run full multi-agent pipeline.

Request params:
- `note` string, optional
- `mode` string, optional (`full|triage_only|diagnosis_only`)

Response `202`:
```json
{
  "run_id": "73c3536d-8d95-4bea-9279-ef8b32e29c40"
}
```

### GET `/api/v1/cases/{case_id}/runs/{run_id}`
Response data:
- `status` (`queued|running|succeeded|failed`)
- `created_at`, `finished_at`
- `output` (when succeeded)
- `error` (when failed)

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

