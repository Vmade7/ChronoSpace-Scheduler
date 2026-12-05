<template>
  <el-dialog :model-value="modelValue" title="报名凭证" width="400px" @update:model-value="emit('update:modelValue', $event)">
    <div class="ticket-dialog">
      <p class="ticket-activity">{{ registration?.activity_name }}</p>
      <p class="ticket-hint">活动当天向组织者出示此二维码，或提供凭证码</p>
      <div class="ticket-qr-wrap">
        <img v-if="qrData" :src="qrData" alt="报名凭证二维码" class="ticket-qr" />
        <el-empty v-else description="凭证未生成" :image-size="60" />
      </div>
      <div class="ticket-code">{{ registration?.ticket_code }}</div>
      <div class="ticket-actions">
        <el-button plain @click="copyCode">复制凭证码</el-button>
        <el-button type="primary" @click="downloadQr">保存二维码</el-button>
      </div>
      <p class="ticket-note">核销后状态会变成“已核销”，请勿重复使用。</p>
    </div>
  </el-dialog>
</template>

<script setup>
import { ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import QRCode from 'qrcode'

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  registration: { type: Object, default: null },
})
const emit = defineEmits(['update:modelValue'])
const qrData = ref('')

async function render() {
  if (!props.registration?.ticket_code) {
    qrData.value = ''
    return
  }
  qrData.value = await QRCode.toDataURL(props.registration.ticket_code, {
    width: 220,
    margin: 1,
    color: { dark: '#0f1b2d', light: '#ffffff' },
  })
}
async function copyCode() {
  if (!props.registration?.ticket_code) return
  try {
    await navigator.clipboard.writeText(props.registration.ticket_code)
    ElMessage.success('凭证码已复制')
  } catch (e) {
    ElMessage.warning('复制失败，请手动记录')
  }
}
function downloadQr() {
  if (!qrData.value) return
  const a = document.createElement('a')
  a.href = qrData.value
  a.download = `${props.registration?.activity_name || '活动'}-报名凭证.png`
  a.click()
}

watch(() => [props.modelValue, props.registration?.ticket_code], () => {
  if (props.modelValue) render()
}, { immediate: true })
</script>

<style scoped>
.ticket-dialog { text-align: center; }
.ticket-activity { font-size: 16px; font-weight: 700; color: #0f1b2d; margin: 0 0 6px; }
.ticket-hint { font-size: 12px; color: #8a96a8; margin: 0 0 16px; }
.ticket-qr-wrap { display: flex; justify-content: center; min-height: 220px; align-items: center; }
.ticket-qr { width: 210px; height: 210px; padding: 6px; border: 1px solid #eee8dd; border-radius: 12px; background: #fff; }
.ticket-code { margin-top: 14px; font-size: 18px; letter-spacing: .08em; font-weight: 700; color: #a86308; word-break: break-all; }
.ticket-actions { display: flex; justify-content: center; gap: 10px; margin-top: 16px; }
.ticket-note { font-size: 11px; color: #a39a8c; margin: 14px 0 0; }
</style>
