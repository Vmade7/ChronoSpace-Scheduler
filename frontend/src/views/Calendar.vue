<template>
  <div class="page-card">
    <div class="page-header">
      <div class="page-title">我的日历</div>
    </div>
    <el-calendar>
      <template #date-cell="{ data }">
        <div class="cell">
          <div class="cell-day">{{ data.day.split('-')[2] }}</div>
          <div v-for="a in activitiesOf(data.day)" :key="a.id" class="event" @click="$router.push(`/activities/${a.id}`)">
            {{ a.start_time }} {{ a.name }}
          </div>
        </div>
      </template>
    </el-calendar>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import * as api from '../api'

const activities = ref([])

function activitiesOf(day) {
  return activities.value.filter(a => a.date === day)
}

onMounted(async () => {
  const data = await api.getPublicActivities({ page_size: 200 })
  activities.value = data.results || data
})
</script>

<style scoped>
.cell { min-height: 60px; }
.cell-day { font-size: 13px; color: #606266; }
.event {
  font-size: 11px;
  background: #ffa500;
  color: #fff;
  border-radius: 3px;
  padding: 1px 4px;
  margin-top: 2px;
  cursor: pointer;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
</style>
