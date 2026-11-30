"""多因子加权推荐引擎（可解释版）。

在原四因子加权基础上补充：
- 因子贡献（每个因子对总分的实际贡献）
- 排除理由（容量不足 / 时段冲突 / 类型不符等）
- 反事实建议（降人数、补设备、错峰可提升多少分）
- 策略权重（效率优先 / 公平优先 / 设备优先）

评分仍然是“可解释的规则评分”，不伪装成机器学习。
"""
from dataclasses import dataclass
from datetime import time
from typing import List, Optional

from django.db.models import Count

from activities.models import Activity
from activities.services import find_conflicts
from resources.models import Venue

MAX_END_HOUR = 22
DEFAULT_POLICY = 'balanced'

WEIGHT_PROFILES = {
    'balanced': {
        'label': '均衡策略',
        'capacity': 0.30, 'equipment': 0.25, 'conflict': 0.30, 'usage': 0.15,
    },
    'efficiency': {
        'label': '效率优先',
        'capacity': 0.25, 'equipment': 0.25, 'conflict': 0.35, 'usage': 0.15,
    },
    'fairness': {
        'label': '公平优先',
        'capacity': 0.30, 'equipment': 0.20, 'conflict': 0.25, 'usage': 0.25,
    },
}

FACTOR_LABELS = {
    'capacity': '容量匹配',
    'equipment': '设备满足',
    'conflict': '冲突规避',
    'usage': '使用均衡',
}


@dataclass
class TimeSlot:
    start: time
    end: time
    label: str


def generate_time_slots(duration_hours: int) -> List[TimeSlot]:
    """生成三个标准时段：上午 8 点 / 下午 14 点 / 晚上 18 点。"""
    slots = []
    starts = [('上午', 8), ('下午', 14), ('晚上', 18)]
    for label, start_hour in starts:
        end_hour = start_hour + duration_hours
        if end_hour > MAX_END_HOUR:
            continue
        start = time(start_hour, 0)
        end = time(end_hour, 0)
        slots.append(TimeSlot(
            start=start, end=end,
            label=f'{label} {start.strftime("%H:%M")}-{end.strftime("%H:%M")}',
        ))
    return slots


def map_venue_type(frontend_type: Optional[str]) -> Optional[str]:
    mapping = {
        'LECTURE_HALL': Venue.TYPE_AUDITORIUM,
        'CLASSROOM': Venue.TYPE_CLASSROOM,
        'GYM': Venue.TYPE_PLAYGROUND,
        'AUDITORIUM': Venue.TYPE_AUDITORIUM,
        'OUTDOOR': Venue.TYPE_PLAYGROUND,
        'MEETING_ROOM': Venue.TYPE_MEETING_ROOM,
    }
    if frontend_type is None:
        return None
    return mapping.get(frontend_type, frontend_type)


def map_equipment(equipment: Optional[List[str]]) -> List[str]:
    mapping = {
        'projector': 'has_projector',
        'sound': 'has_sound',
        'mic': 'has_microphone',
        'aircon': 'has_ac',
    }
    return [mapping[e] for e in (equipment or []) if e in mapping]


def _capacity_score(attendees: int, capacity: int) -> float:
    ratio = attendees / capacity if capacity else 0
    if 0.6 <= ratio <= 0.95:
        return 1.0
    if 0.95 < ratio <= 1.2:
        return 0.7
    if ratio > 1.2:
        return 0.2
    return 0.5


def _equipment_score(venue: Venue, equip_checks: List[str], raw_equipment: Optional[List[str]]) -> float:
    if not raw_equipment:
        return venue.equipment_score
    matched = sum(1 for c in equip_checks if getattr(venue, c, False))
    return matched / len(equip_checks) if equip_checks else 0.0


def _missing_equipment(venue: Venue, raw_equipment: Optional[List[str]]) -> List[str]:
    if not raw_equipment:
        return []
    labels = {
        'projector': '投影仪', 'sound': '音响', 'mic': '麦克风', 'aircon': '空调',
    }
    checks = {
        'projector': 'has_projector', 'sound': 'has_sound',
        'mic': 'has_microphone', 'aircon': 'has_ac',
    }
    missing = []
    for raw in raw_equipment:
        check = checks.get(raw)
        if check and not getattr(venue, check, False):
            missing.append(labels.get(raw, raw))
    return missing


def _turnover_score(venue: Venue, date, start, end) -> tuple[float, str]:
    """冲突规避分：无重叠但前后转场太紧时降分，让权重真正有区分度。"""
    same_day = list(
        Activity.objects.filter(
            venue=venue, date=date,
            status__in=[Activity.STATUS_PENDING, Activity.STATUS_APPROVED, Activity.STATUS_IN_PROGRESS],
        ).only('id', 'start_time', 'end_time')
    )
    if not same_day:
        return 1.0, '该时段无冲突，且当天场地空闲'

    min_gap = None
    for a in same_day:
        if a.end_time <= start:
            gap = (start.hour * 60 + start.minute) - (a.end_time.hour * 60 + a.end_time.minute)
        elif a.start_time >= end:
            gap = (a.start_time.hour * 60 + a.start_time.minute) - (end.hour * 60 + end.minute)
        else:
            continue
        min_gap = gap if min_gap is None else min(min_gap, gap)

    if min_gap is None:
        return 1.0, '该时段无冲突'
    if min_gap < 30:
        return 0.65, f'与前后活动仅间隔 {min_gap} 分钟，转场较紧'
    if min_gap < 60:
        return 0.85, f'与前后活动间隔 {min_gap} 分钟，基本可转场'
    return 1.0, f'与前后活动间隔 {min_gap} 分钟，转场充足'


def _factor_contributions(scores: dict, weights: dict) -> list[dict]:
    rows = []
    for key in ('capacity', 'equipment', 'conflict', 'usage'):
        rows.append({
            'key': key,
            'label': FACTOR_LABELS[key],
            'weight': weights[key],
            'score': round(scores[key], 4),
            'contribution': round(weights[key] * scores[key], 4),
        })
    return rows


def _build_reasons(cap_score, eq_score, conflict_score, usage_score,
                   attendees, capacity, equipment_score, turnover_reason):
    reasons = []
    if cap_score >= 1.0:
        ratio = attendees / capacity * 100 if capacity else 0
        reasons.append(f'容量匹配：预计 {attendees} 人 / 容量 {capacity} 人（{ratio:.0f}%），处于最佳区间')
    elif cap_score >= 0.7:
        reasons.append(f'容量偏紧：预计 {attendees} 人 / 容量 {capacity} 人，仍可安排')
    if eq_score >= 1.0:
        reasons.append('设备满足：所需设备齐全')
    elif eq_score >= 0.5:
        reasons.append(f'设备基本满足：满足度 {eq_score * 100:.0f}%')
    if conflict_score >= 1.0:
        reasons.append(turnover_reason)
    else:
        reasons.append(turnover_reason)
    if usage_score >= 0.7:
        reasons.append('使用均衡：该场地近期使用率较低，安排灵活')
    return reasons or ['综合条件较优']


def _build_counterfactuals(venue, attendees, capacity, cap_score, eq_score,
                           missing, conflict_score, weights) -> list[dict]:
    tips = []
    if cap_score < 1.0 and capacity and attendees > capacity * 0.95:
        target = max(1, int(capacity * 0.9))
        delta = round(weights['capacity'] * (1.0 - cap_score), 4)
        tips.append({
            'type': 'REDUCE_ATTENDEES',
            'message': f'把预计人数降到 {target} 人以内，容量分可到 1.0',
            'delta_score': delta,
        })
    if eq_score < 1.0:
        delta = round(weights['equipment'] * (1.0 - eq_score), 4)
        if missing:
            tips.append({
                'type': 'ADD_EQUIPMENT',
                'message': f'补充/更换缺少的设备：{"、".join(missing)}，设备分可到 1.0',
                'delta_score': delta,
            })
        else:
            tips.append({
                'type': 'CHANGE_VENUE',
                'message': '选择设备更齐全的场地，设备分可到 1.0',
                'delta_score': delta,
            })
    if conflict_score < 1.0:
        tips.append({
            'type': 'SHIFT_TIME',
            'message': '把时间错开 30～60 分钟，冲突规避分可到 1.0',
            'delta_score': round(weights['conflict'] * (1.0 - conflict_score), 4),
        })
    return tips


def _build_risks(venue, equipment, missing, conflict_score, turnover_reason):
    risks = []
    requested = set(equipment or [])
    if 'wifi' in requested:
        risks.append('WiFi 需单独申请')
    if 'led' in requested:
        risks.append('LED 屏需单独申请')
    if venue.capacity and venue.capacity < 40:
        risks.append('场地偏小，请确认参与人数')
    if missing:
        risks.append(f'缺少设备：{"、".join(missing)}')
    if conflict_score < 1.0:
        risks.append(turnover_reason)
    return risks or ['无明显风险']


def recommend_venues(date, duration, attendees, venue_type=None, equipment=None,
                     policy=DEFAULT_POLICY):
    """主入口：返回 Top 3 推荐方案 + 排除理由 + 策略权重。"""
    weights = WEIGHT_PROFILES.get(policy, WEIGHT_PROFILES[DEFAULT_POLICY])
    slots = generate_time_slots(duration)
    db_venue_type = map_venue_type(venue_type)
    equip_checks = map_equipment(equipment)

    venues = Venue.objects.filter(status=Venue.STATUS_AVAILABLE)
    if db_venue_type:
        venues = venues.filter(type=db_venue_type)
    venues = list(venues.order_by('-capacity'))

    usage_map = dict(
        Activity.objects.exclude(status__in=['CANCELLED', 'REJECTED'])
        .values('venue_id').annotate(cnt=Count('id'))
        .values_list('venue_id', 'cnt')
    )
    max_usage = max(usage_map.values(), default=1)

    results = []
    excluded = []

    for venue in venues:
        if venue.capacity is None or venue.capacity < attendees:
            excluded.append({
                'venue_id': venue.id,
                'venue_name': venue.name,
                'reason_code': 'CAPACITY_EXCEEDED',
                'reason': f'容量 {venue.capacity} 人，小于预计人数 {attendees} 人',
            })
            continue

        candidates = []
        slot_conflicts = []
        for slot in slots:
            conflicts = find_conflicts(venue.id, date, slot.start, slot.end)
            if conflicts:
                slot_conflicts.append({
                    'slot': slot.label,
                    'conflicts': [a.name for a in conflicts],
                })
                continue

            cap_score = _capacity_score(attendees, venue.capacity)
            eq_score = _equipment_score(venue, equip_checks, equipment)
            conflict_score, turnover_reason = _turnover_score(venue, date, slot.start, slot.end)
            usage = usage_map.get(venue.id, 0)
            usage_score = 1.0 - (usage / max(max_usage, 1))

            scores = {
                'capacity': cap_score,
                'equipment': eq_score,
                'conflict': conflict_score,
                'usage': usage_score,
            }
            total = sum(weights[k] * scores[k] for k in scores)
            missing = _missing_equipment(venue, equipment)

            candidates.append({
                'venue': venue,
                'total_score': round(total, 4),
                'capacity_score': round(cap_score, 4),
                'equipment_score': round(eq_score, 4),
                'conflict_score': round(conflict_score, 4),
                'usage_score': round(usage_score, 4),
                'date': str(date),
                'start_time': slot.start.strftime('%H:%M'),
                'end_time': slot.end.strftime('%H:%M'),
                'slot_label': slot.label,
                'factor_contributions': _factor_contributions(scores, weights),
                'reasons': _build_reasons(
                    cap_score, eq_score, conflict_score, usage_score,
                    attendees, venue.capacity, eq_score, turnover_reason,
                ),
                'risks': _build_risks(venue, equipment, missing, conflict_score, turnover_reason),
                'counterfactuals': _build_counterfactuals(
                    venue, attendees, venue.capacity, cap_score, eq_score,
                    missing, conflict_score, weights,
                ),
                'missing_equipment': missing,
            })

        if not candidates:
            detail = '; '.join(
                f'{x["slot"]} 与 {"、".join(x["conflicts"])} 冲突' for x in slot_conflicts
            )
            excluded.append({
                'venue_id': venue.id,
                'venue_name': venue.name,
                'reason_code': 'NO_AVAILABLE_SLOT',
                'reason': detail or '三个标准时段均不可用',
            })
            continue

        # 同一场地取总分最高的时段，而不是“第一个无冲突时段”
        results.append(max(candidates, key=lambda x: x['total_score']))

    results.sort(key=lambda r: r['total_score'], reverse=True)
    excluded.sort(key=lambda x: (x['reason_code'], x['venue_name']))

    return {
        'results': results[:3],
        'excluded': excluded[:10],
        'policy': policy,
        'policy_label': weights['label'],
        'weights': {k: weights[k] for k in ('capacity', 'equipment', 'conflict', 'usage')},
    }
