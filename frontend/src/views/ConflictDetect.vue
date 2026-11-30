<template>
  <div class="page-card">
    <div class="page-header">
      <div class="page-title">冲突检测中心</div>
    </div>

    <el-form inline>
      <el-form-item label="场地">
        <el-select v-model="form.venue_id" placeholder="选择场地" filterable clearable style="width: 200px">
          <el-option v-for="v in venues" :key="v.id" :label="v.name" :value="v.id" />
        </el-select>
      </el-form-item>
      <el-form-item label="日期">
        <el-date-picker v-model="form.date" type="date" value-format="YYYY-MM-DD" />
      </el-form-item>
      <el-form-item label="开始时间">
        <el-time-picker v-model="form.start_time" value-format="HH:mm" />
      </el-form-item>
      <el-form-item label="结束时间">
        <el-time-picker v-model="form.end_time" value-format="HH:mm" />
      </el-form-item>
      <el-form-item>
        <el-button type="primary" @click="onCheck"><el-icon><Warning /></el-icon> 执行冲突检测</el-button>
      </el-form-item>
    </el-form>

    <el-alert v-if="checked" :type="hasConflict ? 'error' : 'success'" :closable="false" show-icon style="margin-bottom: 16px">
      <template #title>{{ hasConflict ? `检测到 ${conflictDetails.length || conflicts.length} 条冲突` : '该时段无冲突' }}</template>
      <div v-for="(c, i) in conflictDetails" :key="i">
        [{{ c.severity }}] {{ c.message }}
        <span v-if="c.suggestion" class="suggestion">（{{ c.suggestion }}）</span>
      </div>
    </el-alert>

    <el-table :data="conflicts" border>
      <el-table-column prop="name" label="冲突活动" min-width="160" />
      <el-table-column prop="organizer_name" label="组织者" width="120" />
      <el-table-column prop="date" label="日期" width="110" />
      <el-table-column prop="start_time" label="开始" width="90" />
      <el-table-column prop="end_time" label="结束" width="90" />
      <el-table-column label="状态" width="90">
        <template #default="{ row }">
          <el-tag size="small">{{ row.status }}</el-tag>
        </template>
      </el-table-column>
    </el-table>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import * as api from '../api'

const venues = ref([])
const checked = ref(false)
const hasConflict = ref(false)
const conflicts = ref([])
const conflictDetails = ref([])
const form = reactive({ venue_id: null, date: '', start_time: '', end_time: '' })

async function onCheck() {
  if (!form.date || !form.start_time || !form.end_time) return ElMessage.warning('请填写日期和时间')
  const res = await api.checkConflict(form)
  checked.value = true
  hasConflict.value = res.has_conflict
  conflicts.value = res.conflicts || []
  conflictDetails.value = res.conflict_details || []
}

onMounted(async () => {
  const data = await api.getVenues({ page_size: 100 })
  venues.value = data.results || data
})
</script>

<style scoped>
.suggestion { color: #909399; font-size: 12px; }
</style>
