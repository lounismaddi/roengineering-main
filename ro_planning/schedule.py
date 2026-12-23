import secrets
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from .schemas import ScheduleActivity, ScheduleProposal

HOURS_PER_DAY = 8


@dataclass(frozen=True)
class ScheduledActivity:
    task_id: int
    activity: ScheduleActivity
    start: datetime
    finish: datetime


@dataclass(frozen=True)
class SchedulePlan:
    project_name: str
    project_code: str
    id_base: int
    start_date: date
    working_days_per_week: int
    proposal: ScheduleProposal
    activities: tuple[ScheduledActivity, ...]

    @property
    def finish(self) -> datetime:
        return max(activity.finish for activity in self.activities)

    @property
    def project_id(self) -> int:
        return self.id_base

    @property
    def calendar_id(self) -> int:
        return self.id_base + 1

    @property
    def project_wbs_id(self) -> int:
        return self.id_base + 2

    def phase_wbs_id(self, phase_number: int) -> int:
        return self.id_base + 2 + phase_number

    def resource_id(self, resource_index: int) -> int:
        return self.id_base + 1000 + resource_index

    def task_resource_id(self, assignment_index: int) -> int:
        return self.id_base + 2000 + assignment_index

    def task_predecessor_id(self, predecessor_index: int) -> int:
        return self.id_base + 3000 + predecessor_index


def _is_workday(day: date, working_days_per_week: int) -> bool:
    return day.weekday() < working_days_per_week


def _next_workday(day: date, working_days_per_week: int) -> date:
    while not _is_workday(day, working_days_per_week):
        day += timedelta(days=1)
    return day


def _finish_workday(
    start_day: date,
    duration_workdays: int,
    working_days_per_week: int,
) -> date:
    day = start_day
    remaining = duration_workdays - 1
    while remaining:
        day += timedelta(days=1)
        if _is_workday(day, working_days_per_week):
            remaining -= 1
    return day


def _topological_activities(
    proposal: ScheduleProposal,
) -> list[ScheduleActivity]:
    by_code = {activity.activity_code: activity for activity in proposal.activities}
    remaining = {
        activity.activity_code: set(activity.predecessors)
        for activity in proposal.activities
    }
    ordered: list[ScheduleActivity] = []
    while remaining:
        ready = sorted(
            code
            for code, predecessors in remaining.items()
            if not predecessors
        )
        if not ready:
            raise ValueError("Le planning contient une boucle de dépendances.")
        for code in ready:
            ordered.append(by_code[code])
            del remaining[code]
        for predecessors in remaining.values():
            predecessors.difference_update(ready)
    return ordered


def compile_schedule(
    project_name: str,
    start_date: date,
    working_days_per_week: int,
    proposal: ScheduleProposal,
    *,
    project_code: str | None = None,
    id_base: int | None = None,
) -> SchedulePlan:
    if working_days_per_week not in (5, 6):
        raise ValueError("Le calendrier doit comporter cinq ou six jours ouvrés.")
    project_code = project_code or (
        f"RO-{start_date:%y%m%d}-{secrets.token_hex(3).upper()}"
    )
    id_base = id_base or secrets.randbelow(800_000_000) + 100_000_000
    first_workday = _next_workday(start_date, working_days_per_week)
    finish_by_code: dict[str, datetime] = {}
    task_id_by_code: dict[str, int] = {}
    scheduled: list[ScheduledActivity] = []

    for index, activity in enumerate(_topological_activities(proposal), start=1):
        task_id = id_base + 100 + index
        task_id_by_code[activity.activity_code] = task_id
        if activity.predecessors:
            predecessor_finish = max(
                finish_by_code[predecessor]
                for predecessor in activity.predecessors
            )
            start_day = _next_workday(
                predecessor_finish.date() + timedelta(days=1),
                working_days_per_week,
            )
        else:
            start_day = first_workday

        finish_day = _finish_workday(
            start_day,
            activity.duration_workdays,
            working_days_per_week,
        )
        start = datetime.combine(start_day, time(8, 0))
        finish = datetime.combine(finish_day, time(16, 0))
        finish_by_code[activity.activity_code] = finish
        scheduled.append(
            ScheduledActivity(
                task_id=task_id,
                activity=activity,
                start=start,
                finish=finish,
            )
        )

    return SchedulePlan(
        project_name=project_name,
        project_code=project_code,
        id_base=id_base,
        start_date=start_date,
        working_days_per_week=working_days_per_week,
        proposal=proposal,
        activities=tuple(scheduled),
    )
