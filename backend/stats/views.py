"""统计报表 + Excel 导出。

口径说明：
- 场地使用率 = 已占用小时 / 可开放小时（默认每天 08:00-22:00）
- 设备“当前占用率” = (总量 - 可用量) / 总量
- 设备“时间利用率” = 预约数量 × 活动时长 / (总量 × 可开放小时)
"""
from datetime import timedelta

from django.db.models import Count
from django.http import HttpResponse
from django.utils import timezone
from openpyxl import Workbook
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from activities.models import Activity, ActivityStateHistory, ConflictResolutionLog
from common.permissions import IsAdminUser
from resources.models import Equipment, Venue
from stats.services import equipment_utilization, parse_range, venue_utilization


def _range_from_request(request, days=30):
    return parse_range(
        request.query_params.get('start_date'),
        request.query_params.get('end_date'),
        days=days,
    )


class DashboardSummaryView(APIView):
    """首页统计卡片：GET /api/stats/dashboard/"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        start, end = _range_from_request(request, days=30)
        _, venue_summary = venue_utilization(start, end)

        ongoing = Activity.objects.filter(status=Activity.STATUS_IN_PROGRESS).count()
        approved = Activity.objects.filter(status=Activity.STATUS_APPROVED).count()
        pending = Activity.objects.filter(status=Activity.STATUS_PENDING).count()
        pending_conflicts = ConflictResolutionLog.objects.filter(
            resolution_result=ConflictResolutionLog.RESULT_PENDING_MANUAL
        ).count()
        today = timezone.now().date()
        today_activities = Activity.objects.filter(date=today).exclude(
            status__in=[Activity.STATUS_CANCELLED, Activity.STATUS_REJECTED, Activity.STATUS_WITHDRAWN]
        ).count()

        my_integrity = 100
        if hasattr(request.user, 'integrity_record'):
            my_integrity = request.user.integrity_record.integrity_score

        recent = Activity.objects.filter(
            status__in=[Activity.STATUS_APPROVED, Activity.STATUS_IN_PROGRESS]
        ).select_related('venue').order_by('-created_at')[:5]

        return Response({
            'ongoing_count': ongoing,
            'approved_count': approved,
            'pending_count': pending,
            'pending_conflict_count': pending_conflicts,
            'today_activity_count': today_activities,
            'venue_usage_rate': venue_summary['utilization_rate'],
            'venue_booked_hours': venue_summary['booked_hours'],
            'venue_available_hours': venue_summary['available_hours'],
            'venue_usage_period': {
                'start_date': venue_summary['start_date'],
                'end_date': venue_summary['end_date'],
            },
            'my_integrity': my_integrity,
            'total_activities': Activity.objects.count(),
            'total_venues': Venue.objects.count(),
            'total_equipment': Equipment.objects.count(),
            'recent_activities': [
                {'id': a.id, 'name': a.name, 'status': a.status,
                 'date': a.date, 'venue_name': a.venue.name if a.venue else None}
                for a in recent
            ],
        })


class VenueUsageStatsView(APIView):
    """场地时间利用率：GET /api/stats/venue-usage/?start_date=&end_date="""
    permission_classes = [IsAdminUser]

    def get(self, request):
        start, end = _range_from_request(request)
        rows, summary = venue_utilization(start, end)
        # 兼容旧前端：返回数组；summary 通过 header 不传，前端需要时可加 /summary/
        return Response(rows)


class VenueUsageSummaryView(APIView):
    """场地利用率汇总：GET /api/stats/venue-usage/summary/"""
    permission_classes = [IsAdminUser]

    def get(self, request):
        start, end = _range_from_request(request)
        _, summary = venue_utilization(start, end)
        return Response(summary)


class EquipmentUsageStatsView(APIView):
    """设备利用率：GET /api/stats/equipment-usage/?start_date=&end_date="""
    permission_classes = [IsAdminUser]

    def get(self, request):
        start, end = _range_from_request(request)
        rows, _ = equipment_utilization(start, end)
        return Response(rows)


class PeakHoursStatsView(APIView):
    """热门时段分析：GET /api/stats/peak-hours/?start_date=&end_date="""
    permission_classes = [IsAdminUser]

    def get(self, request):
        start, end = _range_from_request(request)
        distribution = {}
        qs = Activity.objects.filter(date__range=(start, end)).exclude(
            status__in=[Activity.STATUS_CANCELLED, Activity.STATUS_REJECTED, Activity.STATUS_WITHDRAWN]
        )
        for a in qs.only('start_time'):
            hour = a.start_time.hour
            distribution[hour] = distribution.get(hour, 0) + 1
        rows = [{'hour': h, 'count': c} for h, c in sorted(distribution.items())]
        return Response(rows)


class DeptSummaryView(APIView):
    """按部门活动量统计：GET /api/stats/dept-summary/?start_date=&end_date="""
    permission_classes = [IsAdminUser]

    def get(self, request):
        start, end = _range_from_request(request)
        rows = (
            Activity.objects.filter(date__range=(start, end))
            .exclude(status__in=[Activity.STATUS_CANCELLED, Activity.STATUS_REJECTED, Activity.STATUS_WITHDRAWN])
            .values('organizer__department')
            .annotate(count=Count('id'))
            .order_by('-count')
        )
        return Response([
            {'department': r['organizer__department'] or '未填写', 'count': r['count']}
            for r in rows
        ])


class MyStatsView(APIView):
    """个人统计（普通用户视角）：GET /api/stats/my-summary/"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        my_activities = Activity.objects.filter(organizer=request.user)
        total_credit_hours = sum(
            float(a.credit_hours or 0) for a in my_activities
            if a.status in [Activity.STATUS_ENDED, Activity.STATUS_IN_PROGRESS]
        )

        return Response({
            'activity_count': my_activities.count(),
            'approved_count': my_activities.filter(status=Activity.STATUS_APPROVED).count(),
            'ended_count': my_activities.filter(status=Activity.STATUS_ENDED).count(),
            'total_credit_hours': round(total_credit_hours, 1),
        })


class GovernanceStatsView(APIView):
    """治理统计：冲突率、平均审批时长、冲突分布。

    GET /api/stats/governance/?start_date=&end_date=
    """
    permission_classes = [IsAdminUser]

    def get(self, request):
        start, end = _range_from_request(request)

        submitted = Activity.objects.filter(date__range=(start, end)).exclude(
            status__in=[Activity.STATUS_DRAFT, Activity.STATUS_CANCELLED]
        )
        total_submitted = submitted.count()
        with_conflict = submitted.filter(
            conflict_logs_as_activity__isnull=False
        ).distinct().count()
        conflict_rate = round(with_conflict / total_submitted * 100, 1) if total_submitted else 0.0

        # 平均审批时长（小时）：待审批 -> 已通过
        durations = []
        approve_entries = ActivityStateHistory.objects.filter(
            to_status=Activity.STATUS_APPROVED,
            from_status=Activity.STATUS_PENDING,
            activity__date__range=(start, end),
        ).select_related('activity')
        for h in approve_entries:
            pending = ActivityStateHistory.objects.filter(
                activity=h.activity,
                to_status=Activity.STATUS_PENDING,
                created_at__lt=h.created_at,
            ).order_by('-created_at').first()
            if pending:
                durations.append((h.created_at - pending.created_at).total_seconds() / 3600)
        avg_approval_hours = round(sum(durations) / len(durations), 1) if durations else 0.0

        conflict_by_type = list(
            ConflictResolutionLog.objects.filter(activity__date__range=(start, end))
            .values('conflict_type').annotate(count=Count('id')).order_by('-count')
        )
        conflict_by_severity = list(
            ConflictResolutionLog.objects.filter(activity__date__range=(start, end))
            .values('severity').annotate(count=Count('id')).order_by('-count')
        )

        return Response({
            'conflict_rate': conflict_rate,
            'total_submitted': total_submitted,
            'with_conflict': with_conflict,
            'avg_approval_hours': avg_approval_hours,
            'approved_count': approve_entries.count(),
            'conflict_by_type': conflict_by_type,
            'conflict_by_severity': conflict_by_severity,
        })


class ExportConflictsView(APIView):
    """导出冲突报告 Excel：GET /api/export/conflicts/"""
    permission_classes = [IsAdminUser]

    def get(self, request):
        wb = Workbook()
        ws = wb.active
        ws.title = '冲突报告'
        ws.append(['ID', '活动', '冲突类型', '级别', '冲突对象', '裁决策略', '裁决结果', '原因', '裁决人', '时间'])

        qs = ConflictResolutionLog.objects.select_related('activity', 'conflict_with_activity').all()
        for c in qs:
            ws.append([
                c.id, c.activity.name, c.conflict_type, c.severity,
                c.conflict_with_activity.name if c.conflict_with_activity else '',
                c.get_resolution_strategy_display(), c.get_resolution_result_display(),
                c.reason, c.resolved_by, c.created_at.strftime('%Y-%m-%d %H:%M'),
            ])

        response = HttpResponse(
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = 'attachment; filename=conflicts.xlsx'
        wb.save(response)
        return response


class ExportActivitiesView(APIView):
    """导出 Excel：GET /api/export/activities/"""
    permission_classes = [IsAdminUser]

    def get(self, request):
        wb = Workbook()
        ws = wb.active
        ws.title = '活动数据'
        headers = ['ID', '活动名称', '类型', '场地', '日期', '开始时间', '结束时间',
                   '人数', '组织者', '状态', '学分时长', '优先级']
        ws.append(headers)

        for a in Activity.objects.select_related('venue', 'organizer').all():
            ws.append([
                a.id, a.name, a.get_type_display(), a.venue.name if a.venue else '',
                a.date, a.start_time.strftime('%H:%M'), a.end_time.strftime('%H:%M'),
                a.attendees, a.organizer.name, a.get_status_display(),
                float(a.credit_hours or 0), a.priority,
            ])

        response = HttpResponse(
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = 'attachment; filename=activities.xlsx'
        wb.save(response)
        return response
