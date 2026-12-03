<template>
  <div class="page-card">
    <div class="page-header">
      <div class="page-title">智能推荐</div>
      <el-tag v-if="policyLabel" type="info">{{ policyLabel }}</el-tag>
    </div>

    <el-form label-width="110px" style="max-width: 720px">
      <el-form-item label="期望日期">
        <el-date-picker v-model="form.date" type="date" value-format="YYYY-MM-DD" placeholder="选择日期" />
      </el-form-item>
      <el-form-item label="活动时长(小时)">
        <el-input-number v-model="form.duration" :min="1" :max="8" />
      </el-form-item>
      <el-form-item label="参与人数">
        <el-input-number v-model="form.attendees" :min="1" />
      </el-form-item>
      <el-form-item label="场地类型">
        <el-select v-model="form.venue_type" placeholder="不限" clearable>
          <el-option label="教室" value="CLASSROOM" />
          <el-option label="报告厅" value="LECTURE_HALL" />
          <el-option label="会议室" value="MEETING_ROOM" />
          <el-option label="操场/户外" value="OUTDOOR" />
        </el-select>
      </el-form-item>
      <el-form-item label="必需设备">
        <el-checkbox-group v-model="form.equipment">
          <el-checkbox value="projector">投影仪</el-checkbox>
          <el-checkbox value="sound">音响</el-checkbox>
          <el-checkbox value="mic">麦克风</el-checkbox>
          <el-checkbox value="aircon">空调</el-checkbox>
        </el-checkbox-group>
      </el-form-item>
      <el-form-item label="推荐策略">
        <el-radio-group v-model="form.policy">
          <el-radio-button value="balanced">均衡</el-radio-button>
          <el-radio-button value="efficiency">效率优先</el-radio-button>
          <el-radio-button value="fairness">公平优先</el-radio-button>
        </el-radio-group>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" size="large" :loading="loading" @click="onRecommend">
          <el-icon><MagicStick /></el-icon> 开始智能推荐
        </el-button>
      </el-form-item>
    </el-form>

    <el-empty v-if="results.length === 0 && searched" description="暂无推荐结果，请调整条件" />

    <el-row :gutter="16">
      <el-col :xs="24" :sm="24" :md="8" v-for="(r, idx) in results" :key="idx">
        <el-card class="result-card" shadow="hover">
          <div class="rank-badge">{{ idx + 1 }}</div>
          <h3>{{ r.venue.name }}</h3>
          <div class="score">综合得分：<b>{{ (r.total_score * 100).toFixed(0) }}</b> 分</div>
          <div class="slot">{{ r.slot_label }}</div>
          <el-tag size="small" type="info">{{ r.venue.type }}</el-tag>
          <span class="cap">容纳 {{ r.venue.capacity }} 人</span>

          <el-divider />
          <div class="reason-title">因子贡献</div>
          <div v-for="f in r.factor_contributions" :key="f.key" class="factor-row">
            <div class="factor-label">
              <span>{{ f.label }}</span>
              <span class="factor-num">{{ f.contribution.toFixed(2) }}</span>
            </div>
            <el-progress :percentage="Math.round(f.score * 100)" :stroke-width="6" :show-text="false" />
          </div>

          <div class="reason-title">推荐理由</div>
          <ul class="reasons">
            <li v-for="(reason, i) in r.reasons" :key="i">{{ reason }}</li>
          </ul>
          <div class="reason-title risk">风险提示</div>
          <ul class="reasons">
            <li v-for="(risk, i) in r.risks" :key="i" class="risk-text">{{ risk }}</li>
          </ul>
          <div v-if="r.counterfactuals && r.counterfactuals.length" class="reason-title hint">如果调整</div>
          <ul v-if="r.counterfactuals && r.counterfactuals.length" class="reasons">
            <li v-for="(tip, i) in r.counterfactuals" :key="i" class="hint-text">
              {{ tip.message }}（+{{ tip.delta_score.toFixed(2) }} 分）
            </li>
          </ul>
          <el-button v-if="auth.isOrganizer" type="primary" size="small" @click="adopt(r)">采纳此方案</el-button>
          <el-tag v-else size="small" type="info">需组织者权限才能采纳</el-tag>
        </el-card>
      </el-col>
    </el-row>

    <el-card v-if="excluded.length" shadow="never" class="excluded-card">
      <template #header>未进入推荐的原因（{{ excluded.length }}）</template>
      <div v-for="e in excluded" :key="`${e.venue_id}-${e.reason_code}`" class="excluded-row">
        <b>{{ e.venue_name }}</b>
        <el-tag size="small" type="warning">{{ e.reason_code }}</el-tag>
        <span>{{ e.reason }}</span>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '../stores/auth'
import * as api from '../api'

const router = useRouter()
const auth = useAuthStore()
const loading = ref(false)
const searched = ref(false)
const results = ref([])
const excluded = ref([])
const policyLabel = ref('')

const form = reactive({
  date: '', duration: 2, attendees: 30, venue_type: '', equipment: [], policy: 'balanced',
})

async function onRecommend() {
  if (!form.date) return ElMessage.warning('请选择期望日期')
  loading.value = true
  searched.value = true
  try {
    const data = await api.recommend({
      date: form.date,
      duration: form.duration,
      attendees: form.attendees,
      venue_type: form.venue_type,
      equipment: form.equipment.join(','),
      policy: form.policy,
    })
    results.value = data.results || []
    excluded.value = data.excluded || []
    policyLabel.value = data.policy_label || ''
    if (results.value.length === 0) ElMessage.info('未找到合适方案')
  } finally {
    loading.value = false
  }
}

function adopt(r) {
  router.push({
    path: '/activities/create',
    query: {
      venue: r.venue.id,
      date: r.date,
      start: r.start_time,
      end: r.end_time,
      attendees: form.attendees,
    },
  })
}
</script>

<style scoped>
.result-card { position: relative; height: 100%; margin-bottom: 16px; }
.rank-badge {
  position: absolute; top: 12px; right: 12px;
  width: 32px; height: 32px; border-radius: 50%;
  background: #ffa500; color: #fff; display: flex;
  align-items: center; justify-content: center; font-weight: 700;
}
.score { color: #ff7b00; margin: 8px 0; }
.slot { margin-bottom: 8px; color: #606266; }
.cap { margin-left: 8px; font-size: 12px; color: #909399; }
.reason-title { font-weight: 600; font-size: 13px; margin: 12px 0 6px; }
.reason-title.risk { color: #e6a23c; }
.reason-title.hint { color: #409eff; }
.reasons { padding-left: 18px; font-size: 13px; color: #606266; margin: 0; }
.risk-text { color: #e6a23c; }
.hint-text { color: #409eff; }
.factor-row { margin-bottom: 8px; }
.factor-label { display: flex; justify-content: space-between; font-size: 12px; color: #606266; margin-bottom: 2px; }
.factor-num { font-weight: 600; color: #303133; }
.excluded-card { margin-top: 8px; }
.excluded-row { display: flex; align-items: center; gap: 8px; padding: 6px 0; font-size: 13px; color: #606266; }
</style>
