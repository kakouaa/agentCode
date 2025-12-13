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
  patientName: '1',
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
            症状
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
      </section>

      <section class="card">
        <h2></h2>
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
          <h3>输出</h3>
          <pre class="pre">{{ lastAgentResponse.responseText }}</pre>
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

</style>

