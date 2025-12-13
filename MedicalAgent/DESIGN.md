# 基于 Microsoft Agent Framework 的医疗诊断辅助平台设计

## 1. 项目目标
- **核心价值**：将 Microsoft Agent Framework (MAF) 的自主协同能力应用于临床辅助决策，通过结构化病历、医学知识库和多模态上下文生成可解释的诊疗建议。
- **使用技术**：后端使用 .NET 8/ASP.NET Core + Entity Framework Core + Microsoft.Agent.* 组件，前端使用 Vue 3 + Vite + TypeScript，采用 Azure OpenAI/自建大模型作为 Agent 框架的默认 LLM。
- **适用场景**：门诊智能问诊、远程医疗回访、质控审核辅助。

## 2. 总体架构
```
┌─────────────┐     ┌──────────────────────┐
│ Vue Web APP │────▶│ API Gateway / BFF    │
└─────────────┘     │  ASP.NET Core        │
        ▲           │  • Case/Symptom APIs │
        │           │  • Agent Session API │
        │           └────────┬─────────────┘
        │                    │gRPC/SDK
        │           ┌────────▼─────────┐
        │           │ Agent Orchestror │  Microsoft.Agent.Host
        │           │  • Planner       │
        │           │  • Tool Router   │
        │           └──────┬───────────┘
        │                  │
        │          ┌───────▼─────────┐
        │          │ Clinical Tools  │  (MAF Tools)
        │          │  • Symptom NLU  │
        │          │  • ICD/CPT Coder│
        │          │  • Drug Guard   │
        │          └───────┬─────────┘
        │                  │EF Core
        │       ┌──────────▼──────────┐
        └──────▶│ Data Layer (SQL)    │
                │  • Patient, Cases   │
                │  • Ontologies       │
                └─────────────────────┘
```

## 3. 后端设计（MedicalAgent.ApiService）
### 3.1 主要分层
| 层 | 职责 |
| --- | --- |
| **Presentation** | Minimal APIs/Controllers，对接前端、鉴权、速率限制。|
| **Application** | 用例服务（CaseService、AgentSessionService），聚合仓储与 Agent orchestration。|
| **Domain** | 实体 `Patient`, `DiagnosticCase`, `ClinicalObservation`, `AgentSession`, 值对象 `Symptom`, `VitalSign`。|
| **Infrastructure** | EF Core 仓储、MAF AgentHost 配置、缓存（Redis）等。|

### 3.2 数据模型示例
- `DiagnosticCase`: Id, PatientId, ChiefComplaint, StructuredSymptoms (jsonb), Attachments, Status, AgentPlan, CreatedAt.
- `AgentSession`: Id, DiagnosticCaseId, AgentState (MAF memory snapshot), Messages[], ToolResults[], AssignedPhysicianId.
- `KnowledgeAsset`: Id, Type (Guideline, Drug, Lab), SourceUri, VectorEmbedding.

### 3.3 API 契约
| 方法 | 路径 | 说明 |
| --- | --- | --- |
| `POST /api/cases` | 新建病例，写入主诉/体征，返回 CaseId。|
| `GET /api/cases/{id}` | 查看病例摘要及 Agent 结果。|
| `POST /api/cases/{id}/agent/sessions` | 触发/继续一次 Agent 推理，返回实时流式响应。|
| `GET /api/knowledge/search?q=` | 面向医护的医学知识/指南检索。|
| `POST /api/files` | 上传化验单、影像报告，返回存储地址供 Agent 工具使用。|

### 3.4 Agent Framework 集成
```csharp
builder.Services.AddAgentHost(host =>
{
    host.UseOpenAI(o =>
    {
        o.Endpoint = builder.Configuration["OpenAI:Endpoint"];
        o.Deployment = builder.Configuration["OpenAI:Deployment"];
    });

    host.AddAgent("clinical-dx", agent =>
    {
        agent.AddPlanner(new SequentialPlanner());
        agent.AddTool<SymptomExtractionTool>();
        agent.AddTool<GuidelineRetrieverTool>();
        agent.AddTool<DrugInteractionTool>();
        agent.AddMemory(new VectorMemoryStore("pgvector"));
    });
});
```
- **Tool 设计**：每个工具继承 `ITool`，在 `InvokeAsync` 中调用医院 HIS/FHIR、知识库等。
- **Memory**：短期记忆记录对话/推理步骤，长期记忆写入病例结构化字段和向量库（pgvector/Azure Cognitive Search）。
- **Planner**：优先使用 `SequentialPlanner`，针对复杂流程扩展 `PlanPromptTemplate`，指定「病史采集→体征分析→鉴别诊断→建议」等节点。

### 3.5 Agent Session API 伪代码
```csharp
[HttpPost("cases/{caseId}/agent/sessions")]
public async IAsyncEnumerable<AgentEventDto> RunAgent(Guid caseId, [FromBody] AgentRequest req)
{
    var caseContext = await _caseService.LoadAsync(caseId);
    await foreach (var evt in _agentRunner.StreamAsync("clinical-dx", caseContext.ToAgentState(), req.Instructions))
    {
        yield return AgentEventDto.From(evt);
    }
}
```

## 4. 前端设计（Vue 3）
### 4.1 技术栈
- Vite + Vue 3 + TypeScript + Pinia + Vue Router。
- UI：Element Plus 或 Ant Design Vue，实现医疗表单与表格。
- 与 ASP.NET API 通过 `fetch`/Axios + MSAL 进行身份认证，SignalR 用于 Agent 流式事件。

### 4.2 页面/模块
| 页面 | 功能 |
| --- | --- |
| **Patient Intake** | 填写主诉、体征、过敏史，支持模板/自动补全。|
| **Case Workspace** | 左侧展示对话/Agent输出，右侧提供结构化病历、检验结果上传。|
| **Agent Timeline** | 可视化 Plan 中每个 Tool 的调用状态、耗时、结果。|
| **Knowledge Search** | 指南、药品说明书、科研文章检索对话。|

### 4.3 与 Agent 的实时交互
```ts
const connection = new HubConnectionBuilder()
  .withUrl("/hubs/agentstream")
  .build();
connection.on("AgentEvent", evt => timelineStore.add(evt));
await connection.start();
await http.post(`/api/cases/${caseId}/agent/sessions`, payload);
```
- 消息分类型渲染：Plan step start/end、Tool调用、LLM输出、最终总结。
- 支持医生对 Agent 建议进行「采纳/驳回」，以更新 Case 状态并回传模型用于 Reinforcement。

## 5. 安全与合规
- **身份认证**：Azure AD B2C / Microsoft Entra ID；后端使用 `AddMicrosoftIdentityWebApi` 验证 JWT。
- **权限模型**：医生、质控、管理员三种角色；病例访问按科室/患者授权。
- **审计**：Agent 每一步工具调用、LLM 提示词与返回值落盘，方便合规审计。
- **数据脱敏**：上传至 LLM 的病历内容在 Agent Tool 内做字段掩码；对外只返回经审批的摘要。

## 6. 部署方案
- **Dev**：`dotnet run MedicalAgent.AppHost` 启动 API+Vue SSR 代理，Vue 通过 `npm run dev -- --host`.
- **Prod**：使用 Azure Container Apps / AKS。
  - 容器 A：`medicalagent-api`（ASP.NET + Agent Host）
  - 容器 B：`medicalagent-web`（Node 构建 → Nginx 静态部署）
  - Observability：OpenTelemetry → Azure Monitor / Prometheus。

## 7. 迭代计划
1. **MVP (2~3 周)**：病例 CRUD、Agent 单回合推理、Vue Intake + Timeline、基础权限。
2. **增强 (4~6 周)**：知识检索工具、图像/报告解析、Plan 可视化、医生反馈采集。
3. **合规与性能 (6+ 周)**：审计与报表、可解释性模版、模型效果评估 (BLEU/ROUGE + 医生打分)。

## 8. 关键实现建议
- 把 Agent Framework 的工具看作微服务适配层：封装对 FHIR、药典 API、知识库的调用；借助 `ToolContext` 注入 EF DbContext/缓存。
- 用 `IHostedService` 定时对 Agent 产生的病例结构化信息做质控校验，再回写 `CaseReviewResult`。
- 在 Vue 端用 `Composable` 统一封装与 Agent 的流式交互和状态管理，便于未来迁移到移动端。
- 编写自动化测试：后端用 `WebApplicationFactory` + `AgentHostTestServer`，前端用 Vitest + Cypress，对关键流程（病例创建→Agent响应→医生确认）做端到端验证。
