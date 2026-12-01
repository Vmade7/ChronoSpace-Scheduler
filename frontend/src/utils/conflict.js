import { ElMessageBox } from 'element-plus'

/**
 * 把后端 409 的冲突详情展示出来。
 * 返回 true 表示已经处理（调用方不要再重复提示）。
 */
export async function showConflictError(error) {
  const payload = error?.response?.data?.data
  const conflicts = payload?.conflicts || []
  if (!conflicts.length) return false
  const text = conflicts
    .map((c) => `${({ ERROR: '严重冲突', WARNING: '提醒', INFO: '提示' }[c.severity] || '提醒')}：${c.message || c.type || '冲突'}`)
    .join('；')
  await ElMessageBox.alert(text, '存在未裁决冲突', {
    type: 'warning',
    confirmButtonText: '知道了',
  })
  return true
}
