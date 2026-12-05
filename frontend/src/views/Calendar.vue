<template>
  <div class="page-card">
    <div class="page-header">
      <div>
        <div class="page-title">我的日历</div>
        <div class="page-subtitle">我组织的活动 + 我报名的活动</div>
      </div>
      <div class="legend">
        <span><i class="dot mine"></i>我组织的</span>
        <span><i class="dot registered"></i>我报名的</span>
      </div>
    </div>

    <el-calendar v-loading="loading">
      <template #date-cell="{ data }">
        <div class="cell">
          <div class="cell-day">{{ data.day.split('-')[2] }}</div>
          <div
            v-for="event in eventsOf(data.day)"
            :key="event.key"
            class="event"
            :class="event.kind"
            @click="$router.push(`/activities/${event.activityId}`)"
          >
            <span class="event-time">{{ event.start }}</span>
            <span class="event-name">{{ event.name }}</span>
          </div>
        </div>
      </template>
    </el-calendar>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useAuthStore } from '../stores/auth'
import * as api from '../api'

const auth = useAuthStore()
const loading = ref(false)
const events = ref([])

const activeRegistrationStatuses = new Set(['PENDING', 'APPROVED', 'WAITLIST', 'CHECKED_IN'])

function eventsOf(day) {
  return events.value.filter(e => e.date === day)
}

async function load() {
  loading.value = true
  try {
    const [activitiesData, registrationsData] = await Promise.all([
      api.getActivities({ page_size: 200 }),
      api.getMyRegistrations(),
    ])
    const activities = activitiesData.results || activitiesData
    const registrations = registrationsData.results || []
    const byActivity = new Map()

    for (const activity of activities) {
      if (activity.organizer !== auth.user?.id) continue
      byActivity.set(activity.id, {
        key: `mine-${activity.id}`,
        activityId: activity.id,
        date: activity.date,
        start: activity.start_time?.slice(0, 5) || '',
        name: activity.name,
        kind: 'mine',
      })
    }

    for (const reg of registrations) {
      if (!activeRegistrationStatuses.has(reg.status)) continue
      if (byActivity.has(reg.activity)) continue
      byActivity.set(reg.activity, {
        key: `reg-${reg.id}`,
        activityId: reg.activity,
        date: reg.activity_date,
        start: reg.activity_start_time?.slice(0, 5) || '',
        name: reg.activity_name,
        kind: 'registered',
      })
    }

    events.value = [...byActivity.values()]
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.page-subtitle { color: #8a96a8; font-size: 12px; margin-top: 6px; }
.legend { display: flex; gap: 16px; color: #7c8ba1; font-size: 12px; align-items: center; }
.dot { display: inline-block; width: 8px; height: 8px; border-radius: 50%; margin-right: 5px; }
.dot.mine { background: #f5a623; }
.dot.registered { background: #4d8fbd; }
.cell { min-height: 72px; }
.cell-day { font-size: 13px; color: #606266; margin-bottom: 4px; }
.event {
  display: flex;
  gap: 4px;
  font-size: 11px;
  color: #fff;
  border-radius: 5px;
  padding: 3px 5px;
  margin-top: 3px;
  cursor: pointer;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.event.mine { background: #e89a1a; }
.event.registered { background: #4d8fbd; }
.event-time { opacity: .84; flex: none; }
.event-name { overflow: hidden; text-overflow: ellipsis; }
</style>
