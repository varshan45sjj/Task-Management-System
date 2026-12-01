from dataclasses import dataclass, field
from datetime import datetime, timezone as dt_timezone
from decimal import Decimal
from typing import Dict, List, Optional

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Count, Q, Sum
from django.utils import timezone

from .models import Notification, SchedulingConfig, Task, TaskDependency, TaskScheduleState


PRIORITY_VALUES = {
    'low': 0.25,
    'medium': 0.50,
    'high': 0.75,
    'critical': 1.00,
}

ACTIVE_STATUSES = ['pending', 'in_progress']


def clamp(value: float, minimum: float = 0.0, maximum: float = 1.0) -> float:
    return max(minimum, min(maximum, float(value)))


@dataclass
class SchedulingResult:
    task: Task
    tps: float
    normalized_priority: float
    deadline_urgency: float
    workload_balance: float
    resource_availability: float
    action: str
    rank: Optional[int]
    is_blocked: bool
    unfinished_prerequisites: List[Task] = field(default_factory=list)
    explanation: str = ''
    assignee_active_tasks: int = 0
    assignee_capacity: int = 0


class SmartflowScheduler:
    """Deterministic SMARTFLOW scheduler implementing TPS = aP + bD + cW + dR."""

    def __init__(self, config: Optional[SchedulingConfig] = None, now=None):
        self.config = config or SchedulingConfig.get_active()
        self.now = now or timezone.now()
        self.weights = self.validate_and_normalize_weights()

    def validate_and_normalize_weights(self) -> Dict[str, float]:
        weights = self.config.normalized_weights()
        if any(value < 0 for value in weights.values()):
            raise ValidationError('Scheduling weights cannot be negative.')
        if sum(weights.values()) <= 0:
            raise ValidationError('At least one scheduling weight must be greater than zero.')
        return weights

    def normalize_priority(self, task: Task, downstream_count: int = 0) -> float:
        base = PRIORITY_VALUES.get(task.priority, PRIORITY_VALUES['medium'])
        boost = min(float(self.config.dependency_boost), downstream_count * float(self.config.dependency_boost))
        return clamp(base + boost)

    def deadline_urgency(self, task: Task) -> float:
        if not task.due_date:
            return 0.0
        seconds_remaining = (task.due_date - self.now).total_seconds()
        if seconds_remaining <= 0:
            return 1.0
        horizon_seconds = max(int(self.config.scheduling_horizon_days), 1) * 24 * 60 * 60
        return clamp(1 - (seconds_remaining / horizon_seconds))

    def workload_balance(self, task: Task, active_counts: Dict[int, int]) -> float:
        if not task.assigned_to_id:
            return 1.0
        profile = getattr(task.assigned_to, 'userprofile', None)
        capacity = getattr(profile, 'capacity', 0) or 0
        if capacity <= 0:
            return 0.0
        active_count = active_counts.get(task.assigned_to_id, 0)
        return clamp((capacity - active_count) / capacity)

    def resource_availability(self, task: Task) -> float:
        required = task.required_resource_units or 0
        if required <= 0:
            return 1.0
        if not task.assigned_to_id:
            return 0.5
        profile = getattr(task.assigned_to, 'userprofile', None)
        available = getattr(profile, 'resource_capacity', 0) or 0
        return clamp(available / required)

    def action_for_score(self, score: float, blocked: bool = False) -> str:
        if blocked:
            return 'blocked'
        if score >= float(self.config.high_threshold):
            return 'high'
        if score >= float(self.config.normal_threshold):
            return 'normal'
        return 'low'

    def calculate_tps(self, p: float, d: float, w: float, r: float) -> float:
        return clamp(
            self.weights['priority'] * p
            + self.weights['deadline'] * d
            + self.weights['workload'] * w
            + self.weights['resource'] * r
        )

    def evaluate(self, queryset=None) -> List[SchedulingResult]:
        tasks = list((queryset or Task.objects.all())
                     .exclude(status__in=['completed', 'cancelled'])
                     .select_related('assigned_to', 'assigned_to__userprofile', 'project', 'category')
                     .prefetch_related('prerequisite_links__prerequisite_task', 'dependent_links__dependent_task'))

        active_counts = dict(
            Task.objects.filter(status__in=ACTIVE_STATUSES, assigned_to__isnull=False)
            .values('assigned_to_id')
            .annotate(count=Count('id'))
            .values_list('assigned_to_id', 'count')
        )
        downstream_counts = dict(
            TaskDependency.objects.filter(prerequisite_task__in=tasks)
            .values('prerequisite_task_id')
            .annotate(count=Count('dependent_task_id'))
            .values_list('prerequisite_task_id', 'count')
        )

        results: List[SchedulingResult] = []
        for task in tasks:
            unfinished = [link.prerequisite_task for link in task.prerequisite_links.all() if link.prerequisite_task.status != 'completed']
            blocked = bool(unfinished)
            p = self.normalize_priority(task, downstream_counts.get(task.id, 0))
            d = self.deadline_urgency(task)
            w = self.workload_balance(task, active_counts)
            r = self.resource_availability(task)
            tps = self.calculate_tps(p, d, w, r)
            action = self.action_for_score(tps, blocked)
            capacity = getattr(getattr(task.assigned_to, 'userprofile', None), 'capacity', 0) if task.assigned_to_id else 0
            assignee_count = active_counts.get(task.assigned_to_id, 0) if task.assigned_to_id else 0
            explanation = self.build_explanation(task, p, d, w, r, tps, action, unfinished, assignee_count, capacity)
            results.append(SchedulingResult(
                task=task,
                tps=tps,
                normalized_priority=p,
                deadline_urgency=d,
                workload_balance=w,
                resource_availability=r,
                action=action,
                rank=None,
                is_blocked=blocked,
                unfinished_prerequisites=unfinished,
                explanation=explanation,
                assignee_active_tasks=assignee_count,
                assignee_capacity=capacity,
            ))

        eligible = [result for result in results if not result.is_blocked]
        eligible.sort(key=lambda result: (-result.tps, result.task.due_date or datetime.max.replace(tzinfo=dt_timezone.utc), result.task.id))
        for index, result in enumerate(eligible, start=1):
            result.rank = index
        return results

    def build_explanation(self, task, p, d, w, r, tps, action, unfinished, active_count, capacity):
        if unfinished:
            blockers = ', '.join(f'#{item.id} {item.title}' for item in unfinished)
            return f'Blocked by unfinished prerequisite(s): {blockers}. TPS {tps:.2f} is informational only until prerequisites complete.'
        assignee = task.assigned_to.username if task.assigned_to else 'unassigned'
        return (
            f'{self.action_label(action)} because TPS={tps:.2f}. '
            f'P={p:.2f}, D={d:.2f}, W={w:.2f}, R={r:.2f}; '
            f'assignee={assignee}, active workload={active_count}/{capacity}.'
        )

    def action_label(self, action):
        return {
            'high': 'High-priority scheduling',
            'normal': 'Normal scheduling',
            'low': 'Low-priority scheduling',
            'blocked': 'Blocked',
        }.get(action, action)


@transaction.atomic
def recalculate_schedules(queryset=None, actor: Optional[User] = None) -> List[SchedulingResult]:
    scheduler = SmartflowScheduler()
    results = scheduler.evaluate(queryset=queryset)
    for result in results:
        details = '; '.join(f'#{task.id} {task.title}' for task in result.unfinished_prerequisites)
        state, _ = TaskScheduleState.objects.select_for_update().get_or_create(task=result.task)
        old_rank = state.rank
        old_action = state.action
        state.previous_rank = old_rank
        state.previous_action = old_action or ''
        state.tps = Decimal(str(round(result.tps, 4)))
        state.normalized_priority = Decimal(str(round(result.normalized_priority, 4)))
        state.deadline_urgency = Decimal(str(round(result.deadline_urgency, 4)))
        state.workload_balance = Decimal(str(round(result.workload_balance, 4)))
        state.resource_availability = Decimal(str(round(result.resource_availability, 4)))
        state.action = result.action
        state.rank = result.rank
        state.is_blocked = result.is_blocked
        state.explanation = result.explanation
        state.unfinished_prerequisite_details = details
        state.save()
        maybe_notify_schedule_change(result.task, old_action, result.action, old_rank, result.rank)
    TaskScheduleState.objects.filter(task__status__in=['completed', 'cancelled']).update(
        rank=None,
        is_blocked=False,
        explanation='Closed task — excluded from active scheduling.',
        unfinished_prerequisite_details='',
    )
    return results


def maybe_notify_schedule_change(task: Task, old_action, new_action, old_rank, new_rank):
    if old_action == new_action and old_rank == new_rank:
        return
    recipients = [task.assigned_to] if task.assigned_to else []
    if task.created_by and task.created_by not in recipients:
        recipients.append(task.created_by)
    message = f'SMARTFLOW updated "{task.title}": {old_action or "new"} -> {new_action}, rank {old_rank or "-"} -> {new_rank or "-"}.'
    for recipient in recipients:
        if not recipient:
            continue
        exists = Notification.objects.filter(recipient=recipient, task=task, message=message).exists()
        if not exists:
            Notification.objects.create(recipient=recipient, task=task, message=message, notification_type='schedule')


def workload_summary():
    users = User.objects.filter(userprofile__role__in=['worker', 'coder']).select_related('userprofile')
    active_counts = dict(Task.objects.filter(status__in=ACTIVE_STATUSES, assigned_to__isnull=False)
                         .values('assigned_to_id').annotate(count=Count('id')).values_list('assigned_to_id', 'count'))
    effort = dict(Task.objects.filter(status__in=ACTIVE_STATUSES, assigned_to__isnull=False)
                  .values('assigned_to_id').annotate(total=Sum('estimated_effort')).values_list('assigned_to_id', 'total'))
    rows = []
    for user in users:
        capacity = user.userprofile.capacity or 0
        count = active_counts.get(user.id, 0)
        utilization = (count / capacity * 100) if capacity else 100
        rows.append({
            'user': user,
            'active_tasks': count,
            'estimated_effort': effort.get(user.id) or 0,
            'capacity': capacity,
            'available_capacity': max(capacity - count, 0),
            'utilization': round(utilization, 1),
            'status': 'overloaded' if capacity and count > capacity else ('underutilized' if capacity and count < capacity else 'full'),
        })
    return rows


def assignment_recommendations(limit=10):
    rows = workload_summary()
    available_users = [row for row in rows if row['available_capacity'] > 0]
    states = TaskScheduleState.objects.filter(task__assigned_to__isnull=True, task__status__in=ACTIVE_STATUSES, is_blocked=False).select_related('task').order_by('rank', '-tps')[:limit]
    recommendations = []
    for state in states:
        suitable = [row for row in available_users if row['user'].userprofile.resource_capacity >= state.task.required_resource_units]
        best = sorted(suitable, key=lambda row: (-row['available_capacity'], row['utilization'], row['user'].id))[:1]
        recommendations.append({'task': state.task, 'state': state, 'recommended_user': best[0]['user'] if best else None})
    return recommendations
