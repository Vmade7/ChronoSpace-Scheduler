<template>
  <el-dialog :model-value="modelValue" title="分享报名" width="420px" @update:model-value="emit('update:modelValue', $event)">
    <div class="share-box">
      <p class="share-tip">用手机扫码，或复制链接发给同学报名</p>
      <div class="qr-wrap">
        <img v-if="qrData" :src="qrData" alt="活动报名二维码" class="qr-img" />
        <el-empty v-else description="活动分享码未生成" :image-size="70" />
      </div>
      <el-input :model-value="shareUrl" readonly class="share-url">
        <template #append>
          <el-button @click="copyLink">复制</el-button>
        </template>
      </el-input>
      <div class="share-actions">
        <el-button plain @click="downloadQr">下载二维码</el-button>
        <el-button type="primary" @click="copyLink">复制链接</el-button>
      </div>
    </div>
  </el-dialog>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import QRCode from 'qrcode'

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  activity: { type: Object, default: null },
})
const emit = defineEmits(['update:modelValue'])

const qrData = ref('')
const shareUrl = computed(() => {
  if (!props.activity?.share_code) return ''
  return `${window.location.origin}/r/${props.activity.share_code}`
})

async function renderQr() {
  if (!shareUrl.value) {
    qrData.value = ''
    return
  }
  qrData.value = await QRCode.toDataURL(shareUrl.value, {
    width: 260,
    margin: 1,
    color: { dark: '#0f1b2d', light: '#ffffff' },
  })
}

async function copyLink() {
  if (!shareUrl.value) return ElMessage.warning('分享码未生成')
  try {
    await navigator.clipboard.writeText(shareUrl.value)
    ElMessage.success('报名链接已复制')
  } catch (e) {
    ElMessage.warning('复制失败，请手动复制')
  }
}

function downloadQr() {
  if (!qrData.value) return
  const a = document.createElement('a')
  a.href = qrData.value
  a.download = `${props.activity?.name || '活动'}-报名二维码.png`
  a.click()
}

watch(() => [props.modelValue, props.activity?.share_code], () => {
  if (props.modelValue) renderQr()
}, { immediate: true })
</script>

<style scoped>
.share-box { text-align: center; }
.share-tip { font-size: 13px; color: #7c8ba1; margin: 0 0 16px; }
.qr-wrap { display: flex; justify-content: center; min-height: 260px; align-items: center; }
.qr-img { width: 240px; height: 240px; border-radius: 12px; border: 1px solid #eee8dd; padding: 6px; background: #fff; }
.share-url { margin-top: 16px; }
.share-actions { display: flex; justify-content: center; gap: 10px; margin-top: 16px; }
</style>
