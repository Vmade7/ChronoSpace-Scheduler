"""统一异常处理：把 DRF 各类异常转换成 {code, message, data} 结构。"""
from rest_framework.views import exception_handler
from rest_framework.response import Response


def unified_exception_handler(exc, context):
    response = exception_handler(exc, context)

    if response is None:
        # DRF 无法处理的异常（如未捕获的代码错误）→ 500
        return Response(
            {'code': 500, 'message': '服务器内部错误', 'data': None},
            status=500,
        )

    data = response.data
    if isinstance(data, dict):
        if 'detail' in data:
            detail = data['detail']
            message = detail if isinstance(detail, str) else str(detail)
            # 保留 detail 之外的业务字段（例如冲突列表）
            payload = {k: v for k, v in data.items() if k not in ('detail', 'code', 'message')} or None
        else:
            # 字段级校验错误，把具体字段错误放进 data 供前端提示
            message = '参数校验失败'
            payload = data
    elif isinstance(data, list):
        message = '请求错误'
        payload = data
    else:
        message = str(data)
        payload = None

    return Response(
        {'code': response.status_code, 'message': message, 'data': payload},
        status=response.status_code,
    )
