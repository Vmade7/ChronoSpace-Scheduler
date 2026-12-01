"""安全邮件发送：注册激活、重置密码共用。"""
from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from html import escape


def send_security_email(subject, intro, action_text, action_url, recipient):
    text_body = (
        f"{intro}\n\n{action_text}：{action_url}\n\n"
        "该链接 30 分钟内有效，且只能使用一次。\n"
        "如果这不是你本人的操作，请忽略此邮件。"
    )
    safe_url = escape(action_url)
    html_body = f"""<!DOCTYPE html>
<html><body style="background:#f4f7fa;padding:32px 12px;font-family:Arial,'Microsoft YaHei',sans-serif;">
  <table width="560" style="margin:0 auto;background:#fff;border:1px solid #e4eaf0;border-radius:10px;">
    <tr><td style="padding:28px 32px;">
      <div style="font-size:16px;font-weight:700;color:#0f172a;">ChronoSpace 校园资源调度</div>
      <h2 style="font-size:20px;color:#0f172a;margin:18px 0 10px;">{escape(subject)}</h2>
      <p style="font-size:14px;line-height:1.8;color:#475569;">{escape(intro)}</p>
      <a href="{safe_url}" style="display:inline-block;background:#d97706;color:#fff;padding:12px 28px;border-radius:8px;text-decoration:none;margin:12px 0;">{escape(action_text)}</a>
      <p style="font-size:12px;line-height:1.7;color:#94a3b8;">按钮无法点击时，请复制以下链接到浏览器打开：<br>{safe_url}</p>
      <p style="font-size:12px;color:#94a3b8;">该链接 30 分钟内有效，且只能使用一次。</p>
    </td></tr>
  </table>
</body></html>"""
    message = EmailMultiAlternatives(
        subject, text_body, settings.DEFAULT_FROM_EMAIL, [recipient],
    )
    message.attach_alternative(html_body, 'text/html')
    return message.send(fail_silently=False)
