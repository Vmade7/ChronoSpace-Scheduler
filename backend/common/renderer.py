"""统一返回格式 Renderer。

所有成功响应统一包裹为：
    { "code": 0, "message": "success", "data": <原始数据> }

所有错误响应统一包裹为（由统一异常处理器或视图内返回的 detail 生成）：
    { "code": <HTTP 状态码>, "message": <错误信息>, "data": null }
"""
from rest_framework.renderers import JSONRenderer


class UnifiedJSONRenderer(JSONRenderer):
    media_type = 'application/json'
    format = 'json'
    charset = 'utf-8'

    def render(self, data, accepted_media_type=None, renderer_context=None):
        response = renderer_context.get('response') if renderer_context else None
        if response is None:
            return super().render(data, accepted_media_type, renderer_context)

        if response.status_code >= 400:
            # 错误：若已由异常处理器包裹成 {code,message,data} 则原样返回
            if isinstance(data, dict) and 'code' in data and 'message' in data:
                payload = data
            elif isinstance(data, dict) and 'detail' in data:
                # 保留 detail 之外的业务字段（例如 409 的 conflicts），
                # 否则前端只能看到一句错误信息，无法展示冲突证据。
                extra = {k: v for k, v in data.items() if k not in ('detail', 'code', 'message')}
                if data.get('code'):
                    extra['code'] = data['code']
                payload = {
                    'code': response.status_code,
                    'message': str(data['detail']),
                    'data': extra or None,
                }
            elif isinstance(data, dict):
                payload = {
                    'code': response.status_code,
                    'message': '参数校验失败' if response.status_code == 400 else str(data),
                    'data': data,
                }
            else:
                payload = {
                    'code': response.status_code,
                    'message': str(data),
                    'data': None,
                }
        else:
            # 成功：统一包裹
            payload = {'code': 0, 'message': 'success', 'data': data}

        return super().render(payload, accepted_media_type, renderer_context)
