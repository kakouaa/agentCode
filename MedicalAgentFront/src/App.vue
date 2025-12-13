<script setup lang="ts">
import { computed, ref } from 'vue'
import { createCase, getCase, runAgent } from './api'
import type { AgentMessage, AgentResponseDto, CaseSummaryResponse, CreateCaseRequest } from './types'


const caseId = ref<string>('')
const caseData = ref<CaseSummaryResponse | null>(null)

const creating = ref(false)
const running = ref(false)
const errorText = ref<string>('')

const form = ref<CreateCaseRequest>({
  patientName: '测试病人',
  age: 30,
  gender: '男',
  chiefComplaint: '发热伴咳嗽',
  reportedSymptoms: ['发热', '咳嗽'],
})

const prompt = ref('请总结患者情况，并给出需要补充询问的信息与初步分诊建议。')
const lastAgentResponse = ref<AgentResponseDto | null>(null)

const timeline = computed<AgentMessage[]>(() => {
  const t = lastAgentResponse.value?.timeline ?? caseData.value?.timeline ?? []
  return [...t].sort((a, b) => a.timestamp.localeCompare(b.timestamp))
})

async function onCreateCase() {
  errorText.value = ''
  creating.value = true
  lastAgentResponse.value = null
  try {
    const created = await createCase({
      ...form.value,
      reportedSymptoms: form.value.reportedSymptoms.filter(Boolean),
    })
    caseId.value = created.id
    caseData.value = created
  } catch (e: any) {
    errorText.value = e?.message ?? String(e)
  } finally {
    creating.value = false
  }
}

async function onRefreshCase() {
  if (!caseId.value) return
  errorText.value = ''
  try {
    caseData.value = await getCase(caseId.value)
  } catch (e: any) {
    errorText.value = e?.message ?? String(e)
  }
}

async function onRunAgent() {
  if (!caseId.value) {
    errorText.value = '请先创建病例（Case）'
    return
  }
  errorText.value = ''
  running.value = true
  try {
    lastAgentResponse.value = await runAgent(caseId.value, { prompt: prompt.value })
    await onRefreshCase()
  } catch (e: any) {
    errorText.value = e?.message ?? String(e)
  } finally {
    running.value = false
  }
}
</script>

<template>
  <div class="page">
    <header class="header">
      <div>
        <h1 class="title"></h1>

      </div>
    </header>

    <main class="grid">
      <section class="card">
        <h2> 创建病例</h2>
        <div class="form">
          <label>
            病人姓名
            <input v-model="form.patientName" />
          </label>
          <label>
            年龄
            <input v-model.number="form.age" type="number" min="0" max="120" />
          </label>
          <label>
            性别
            <input v-model="form.gender" placeholder="男/女/其他" />
          </label>
          <label class="span2">
            主诉
            <input v-model="form.chiefComplaint" />
          </label>
          <label class="span2">
            症状（逗号分隔）
            <input
              :value="form.reportedSymptoms.join(',')"
              @input="form.reportedSymptoms = String(($event.target as HTMLInputElement).value).split(',').map(s => s.trim()).filter(Boolean)"
              placeholder="发热, 咳嗽, 胸痛"
            />
          </label>
        </div>
        <div class="row">
          <button class="btn primary" :disabled="creating" @click="onCreateCase">
            {{ creating ? '创建中...' : '创建病例' }}
          </button>
          <button class="btn" :disabled="!caseId" @click="onRefreshCase">刷新病例</button>
        </div>
        <div v-if="caseId" class="kv">
          <div><span>CaseId</span><code>{{ caseId }}</code></div>
          <div><span>Status</span><code>{{ caseData?.status }}</code></div>
        </div>
      </section>

      <section class="card">
        <h2>2) 调用大模型（Qwen）</h2>
        <label class="span2">
          输入（Prompt）
          <textarea v-model="prompt" rows="5" />
        </label>
        <div class="row">
          <button class="btn primary" :disabled="running" @click="onRunAgent">
            {{ running ? '调用中...' : '调用 Agent' }}
          </button>
        </div>
        <div v-if="lastAgentResponse" class="result">
          <h3>输出（模型回复）</h3>
          <pre class="pre">{{ lastAgentResponse.responseText }}</pre>
        </div>
      </section>

      <section class="card span2">
        <h2>3) 对话记录 / Timeline</h2>
        <div v-if="timeline.length === 0" class="muted">暂无记录（先创建病例并调用一次 Agent）</div>
        <div v-else class="timeline">
          <div v-for="(m, idx) in timeline" :key="idx" class="msg" :class="m.role">
            <div class="meta">
              <span class="role">{{ m.role }}</span>
              <span class="time">{{ m.timestamp }}</span>
              <span v-if="m.toolName" class="tool">tool: {{ m.toolName }}</span>
            </div>
            <pre class="pre">{{ m.content }}</pre>
          </div>
        </div>
      </section>

      <section v-if="errorText" class="card span2 danger">
        <h2>错误</h2>
        <pre class="pre">{{ errorText }}</pre>
      </section>
    </main>
  </div>
</template>

<style scoped>
.page {
  max-width: 1100px;
  margin: 0 auto;
  padding: 24px;
}

.header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.title {
  margin: 0;
  font-size: 22px;
}

.subtitle {
  margin: 6px 0 0;
  color: #a8b2c1;
  font-size: 13px;
}

.grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
}

.card {
  background: rgba(255, 255, 255, 0.06);
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 12px;
  padding: 14px;
}

.card h2 {
  margin: 0 0 10px;
  font-size: 16px;
}

.span2 {
  grid-column: span 2;
}

.form {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
}

label {
  display: flex;
  flex-direction: column;
  gap: 6px;
  font-size: 13px;
  color: #cdd6e2;
}

input,
textarea {
  background: rgba(0, 0, 0, 0.25);
  border: 1px solid rgba(255, 255, 255, 0.14);
  border-radius: 10px;
  padding: 10px 10px;
  color: #e9ecf1;
  outline: none;
}

textarea {
  resize: vertical;
}

.row {
  display: flex;
  gap: 10px;
  margin-top: 10px;
}

.btn {
  background: rgba(255, 255, 255, 0.08);
  border: 1px solid rgba(255, 255, 255, 0.14);
  border-radius: 10px;
  padding: 10px 12px;
  color: #e9ecf1;
}

.btn.primary {
  background: rgba(72, 132, 255, 0.3);
  border-color: rgba(72, 132, 255, 0.6);
}

.btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.kv {
  margin-top: 10px;
  display: grid;
  gap: 6px;
  font-size: 13px;
}

.kv > div {
  display: flex;
  gap: 10px;
  align-items: center;
}

.kv span {
  width: 70px;
  color: #a8b2c1;
}

.result {
  margin-top: 10px;
}

.timeline {
  display: grid;
  gap: 10px;
}

.msg {
  border-radius: 12px;
  padding: 10px;
  border: 1px solid rgba(255, 255, 255, 0.1);
  background: rgba(0, 0, 0, 0.22);
}

.msg.user {
  border-color: rgba(255, 255, 255, 0.18);
}

.msg.assistant {
  border-color: rgba(72, 132, 255, 0.35);
}

.meta {
  display: flex;
  gap: 10px;
  align-items: center;
  margin-bottom: 6px;
  color: #a8b2c1;
  font-size: 12px;
}

.role {
  font-weight: 600;
  color: #e9ecf1;
}

.tool {
  margin-left: auto;
  color: #8fb3ff;
}

.pre {
  margin: 0;
  white-space: pre-wrap;
  word-break: break-word;
  line-height: 1.5;
  color: #e9ecf1;
}

.muted {
  color: #a8b2c1;
}

.danger {
  border-color: rgba(255, 90, 90, 0.6);
  background: rgba(255, 90, 90, 0.08);
}
</style>

