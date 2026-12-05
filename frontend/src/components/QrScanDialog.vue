<template>
  <el-dialog
    :model-value="modelValue"
    title="扫码核销"
    width="420px"
    @update:model-value="emit('update:modelValue', $event)"
    @opened="start"
    @closed="stop"
  >
    <div class="scan-box">
      <div id="activity-qr-reader" class="reader"></div>
      <p v-if="error" class="scan-error">{{ error }}</p>
      <p v-else class="scan-tip">将报名凭证二维码放入取景框</p>
    </div>
  </el-dialog>
</template>

<script setup>
import { onBeforeUnmount, ref } from 'vue'
import { Html5Qrcode } from 'html5-qrcode'

defineProps({ modelValue: { type: Boolean, default: false } })
const emit = defineEmits(['update:modelValue', 'scan'])
const error = ref('')
let scanner = null

async function start() {
  error.value = ''
  try {
    scanner = new Html5Qrcode('activity-qr-reader')
    await scanner.start(
      { facingMode: 'environment' },
      { fps: 10, qrbox: { width: 230, height: 230 } },
      (text) => {
        emit('scan', text)
        emit('update:modelValue', false)
        stop()
      },
      () => {},
    )
  } catch (e) {
    error.value = '无法打开摄像头，请检查浏览器权限，或手动输入凭证码。'
    stop()
  }
}

async function stop() {
  if (!scanner) return
  try { await scanner.stop() } catch (e) { /* ignore */ }
  try { scanner.clear() } catch (e) { /* ignore */ }
  scanner = null
}

onBeforeUnmount(stop)
</script>

<style scoped>
.scan-box { text-align: center; }
.reader { width: 100%; min-height: 260px; border-radius: 12px; overflow: hidden; background: #0f1b2d; }
.scan-tip { color: #8a96a8; font-size: 12px; margin: 10px 0 0; }
.scan-error { color: #d9534f; font-size: 12px; margin: 10px 0 0; line-height: 1.6; }
</style>
