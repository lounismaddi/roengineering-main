import csv
import io
import uuid
from datetime import datetime
from decimal import Decimal

from .roles import RESOURCE_ROLE_LABELS
from .schedule import SchedulePlan

XER_TARGET_VERSION = "22.12"
XER_ENCODING = "cp1252"


class XerExportError(Exception):
    pass


def _format_date(value: datetime) -> str:
    return value.strftime("%Y-%m-%d %H:%M")


def _format_number(value: Decimal | float | int) -> str:
    return f"{value:.2f}".rstrip("0").rstrip(".")


def _safe_cell(value: object) -> str:
    cell = "" if value is None else str(value)
    if any(character in cell for character in "\t\r\n"):
        raise XerExportError("Une valeur contient un séparateur de fichier XER.")
    return cell


def _write_table(
    writer: csv.writer,
    table_name: str,
    columns: tuple[str, ...],
    rows: list[dict[str, object]],
) -> None:
    writer.writerow(("%T", table_name))
    writer.writerow(("%F", *columns))
    for row in rows:
        writer.writerow(
            ("%R", *(_safe_cell(row.get(column, "")) for column in columns))
        )


def _calendar_data(working_days_per_week: int) -> str:
    day_entries = []
    for xer_day in range(1, 8):
        python_weekday = (xer_day + 5) % 7
        if python_weekday < working_days_per_week:
            day_entries.append(
                f"(0||{xer_day}()((0||0(s|08:00|f|16:00)())))"
            )
        else:
            day_entries.append(f"(0||{xer_day}()())")
    days = "".join(day_entries)
    return (
        "(0||CalendarData()((0||DaysOfWeek()("
        f"{days}"
        "))(0||Exceptions()())))"
    )


def build_xer_bytes(plan: SchedulePlan) -> bytes:
    project_id = plan.project_id
    calendar_id = plan.calendar_id
    project_wbs_id = plan.project_wbs_id
    project_start = min(scheduled.start for scheduled in plan.activities)
    finish = plan.finish
    workdays = plan.working_days_per_week
    calendar_week_hours = workdays * 8
    calendar_month_hours = calendar_week_hours * 52 / 12
    calendar_year_hours = calendar_week_hours * 52
    generated_at = datetime.now().strftime("%Y-%m-%d")

    phase_rows = []
    for phase_number in range(1, 7):
        phase = phase_number
        phase_rows.append(
            {
                "wbs_id": plan.phase_wbs_id(phase),
                "proj_id": project_id,
                "parent_wbs_id": project_wbs_id,
                "wbs_short_name": f"P{phase:02d}",
                "wbs_name": (
                    f"{phase:02d} - "
                    f"{('Faisabilité', 'Conception', 'Achats', 'Réalisation', 'Mise en service', 'Exploitation')[phase - 1]}"
                ),
                "seq_num": phase,
                "proj_node_flag": "N",
                "status_code": "WS_Open",
                "guid": str(uuid.uuid4()),
            }
        )

    role_codes = sorted(
        {
            assignment.role
            for scheduled in plan.activities
            for assignment in scheduled.activity.resources
        },
        key=lambda role: role.value,
    )
    resource_index = {
        role: index for index, role in enumerate(role_codes, start=1)
    }
    resource_ids = {
        role: plan.resource_id(index)
        for role, index in resource_index.items()
    }

    task_rows = []
    task_resource_rows = []
    predecessor_rows = []
    assignment_index = 0
    predecessor_index = 0
    task_ids = {
        scheduled.activity.activity_code: scheduled.task_id
        for scheduled in plan.activities
    }

    for scheduled in plan.activities:
        activity = scheduled.activity
        duration_hours = activity.duration_workdays * 8
        task_rows.append(
            {
                "task_id": scheduled.task_id,
                "proj_id": project_id,
                "wbs_id": plan.phase_wbs_id(activity.phase_number),
                "task_code": activity.activity_code,
                "task_name": activity.name,
                "task_type": "TT_Task",
                "status_code": "TK_NotStart",
                "duration_type": "DT_FixedDrtn",
                "clndr_id": calendar_id,
                "target_start_date": _format_date(scheduled.start),
                "target_end_date": _format_date(scheduled.finish),
                "early_start_date": _format_date(scheduled.start),
                "early_end_date": _format_date(scheduled.finish),
                "target_drtn_hr_cnt": duration_hours,
                "remain_drtn_hr_cnt": duration_hours,
                "phys_complete_pct": "0.0",
                "guid": str(uuid.uuid4()),
                "complete_pct_type": "CP_Drtn",
                "restart_date": _format_date(scheduled.start),
                "reend_date": _format_date(scheduled.finish),
            }
        )
        for assignment in activity.resources:
            assignment_index += 1
            units_per_hour = assignment.units_per_hour
            planned_units = Decimal(duration_hours) * Decimal(str(units_per_hour))
            task_resource_rows.append(
                {
                    "taskrsrc_id": plan.task_resource_id(assignment_index),
                    "proj_id": project_id,
                    "task_id": scheduled.task_id,
                    "rsrc_id": resource_ids[assignment.role],
                    "target_qty": _format_number(planned_units),
                    "remain_qty": _format_number(planned_units),
                    "target_qty_per_hr": _format_number(units_per_hour),
                    "remain_qty_per_hr": _format_number(units_per_hour),
                    "target_start_date": _format_date(scheduled.start),
                    "target_end_date": _format_date(scheduled.finish),
                    "restart_date": _format_date(scheduled.start),
                    "reend_date": _format_date(scheduled.finish),
                    "rsrc_type": "RT_Labor",
                    "cost_qty_link_flag": "Y",
                    "cost_per_qty_source_type": "ST_Rsrc",
                    "rate_type": "COST_PER_QTY",
                    "act_reg_qty": "0",
                    "act_ot_qty": "0",
                    "act_reg_cost": "0",
                    "act_ot_cost": "0",
                }
            )
        for predecessor in activity.predecessors:
            predecessor_index += 1
            predecessor_rows.append(
                {
                    "task_pred_id": plan.task_predecessor_id(predecessor_index),
                    "task_id": scheduled.task_id,
                    "pred_task_id": task_ids[predecessor],
                    "proj_id": project_id,
                    "pred_proj_id": project_id,
                    "pred_type": "PR_FS",
                    "lag_hr_cnt": "0",
                }
            )

    resource_rows = [
        {
            "rsrc_id": resource_ids[role],
            "rsrc_short_name": role.value,
            "rsrc_name": RESOURCE_ROLE_LABELS[role],
            "rsrc_type": "RT_Labor",
            "clndr_id": calendar_id,
            "active_flag": "Y",
            "def_qty_per_hr": "1",
        }
        for role in role_codes
    ]
    resource_rate_rows = [
        {
            "rsrc_rate_id": plan.id_base + 4000 + index,
            "rsrc_id": resource_ids[role],
            "start_date": _format_date(
                min(scheduled.start for scheduled in plan.activities)
            ),
            "max_qty_per_hr": "1",
        }
        for index, role in enumerate(role_codes, start=1)
    ]

    project_fields = (
        "proj_id",
        "proj_short_name",
        "plan_start_date",
        "plan_end_date",
        "clndr_id",
        "guid",
        "scd_end_date",
        "export_flag",
        "def_duration_type",
        "def_task_type",
        "def_complete_pct_type",
        "def_rate_type",
        "critical_path_type",
        "task_code_prefix",
        "def_qty_type",
    )
    project_row = {
        "proj_id": project_id,
        "proj_short_name": plan.project_code,
        "plan_start_date": _format_date(project_start),
        "plan_end_date": _format_date(finish),
        "clndr_id": calendar_id,
        "guid": str(uuid.uuid4()),
        "scd_end_date": _format_date(finish),
        "export_flag": "Y",
        "def_duration_type": "DT_FixedDUR2",
        "def_task_type": "TT_Task",
        "def_complete_pct_type": "CP_Drtn",
        "def_rate_type": "COST_PER_QTY",
        "critical_path_type": "CT_DrivPath",
        "task_code_prefix": "RO",
        "def_qty_type": "QT_Hour",
    }

    stream = io.StringIO(newline="")
    writer = csv.writer(
        stream,
        delimiter="\t",
        lineterminator="\r\n",
        quoting=csv.QUOTE_NONE,
    )
    writer.writerow(
        (
            "ERMHDR",
            XER_TARGET_VERSION,
            generated_at,
            "Project",
            "Alluro Web",
            "Alluro Hydraulics Engineering",
            "Generated",
            "Project Management",
            "",
        )
    )
    _write_table(writer, "PROJECT", project_fields, [project_row])
    _write_table(
        writer,
        "PROJWBS",
        (
            "wbs_id",
            "proj_id",
            "parent_wbs_id",
            "wbs_short_name",
            "wbs_name",
            "seq_num",
            "proj_node_flag",
            "status_code",
            "guid",
        ),
        [
            {
                "wbs_id": project_wbs_id,
                "proj_id": project_id,
                "wbs_short_name": plan.project_code,
                "wbs_name": plan.project_name,
                "seq_num": 1,
                "proj_node_flag": "Y",
                "status_code": "WS_Open",
                "guid": str(uuid.uuid4()),
            },
            *phase_rows,
        ],
    )
    _write_table(
        writer,
        "SCHEDOPTIONS",
        (
            "schedoptions_id",
            "proj_id",
            "sched_retained_logic",
            "sched_progress_override",
            "sched_float_type",
            "sched_calendar_on_relationship_lag",
            "sched_use_project_end_date_for_float",
            "enable_multiple_longest_path_calc",
        ),
        [
            {
                "schedoptions_id": plan.id_base + 9,
                "proj_id": project_id,
                "sched_retained_logic": "Y",
                "sched_progress_override": "N",
                "sched_float_type": "FT_FF",
                "sched_calendar_on_relationship_lag": "rcal_Predecessor",
                "sched_use_project_end_date_for_float": "Y",
                "enable_multiple_longest_path_calc": "N",
            }
        ],
    )
    _write_table(
        writer,
        "CALENDAR",
        (
            "clndr_id",
            "clndr_name",
            "proj_id",
            "default_flag",
            "day_hr_cnt",
            "clndr_data",
            "base_clndr_id",
            "last_chng_date",
            "clndr_type",
            "week_hr_cnt",
            "month_hr_cnt",
            "year_hr_cnt",
            "rsrc_private",
        ),
        [
            {
                "clndr_id": calendar_id,
                "clndr_name": f"RO {workdays} jours - 8 heures",
                "proj_id": project_id,
                "default_flag": "Y",
                "day_hr_cnt": "8",
                "clndr_data": _calendar_data(workdays),
                "clndr_type": "CA_Project",
                "week_hr_cnt": _format_number(calendar_week_hours),
                "month_hr_cnt": _format_number(calendar_month_hours),
                "year_hr_cnt": _format_number(calendar_year_hours),
            }
        ],
    )
    _write_table(
        writer,
        "TASK",
        (
            "task_id",
            "proj_id",
            "wbs_id",
            "task_code",
            "task_name",
            "task_type",
            "status_code",
            "duration_type",
            "clndr_id",
            "target_start_date",
            "target_end_date",
            "early_start_date",
            "early_end_date",
            "target_drtn_hr_cnt",
            "remain_drtn_hr_cnt",
            "act_start_date",
            "act_end_date",
            "cstr_type",
            "cstr_date",
            "phys_complete_pct",
            "guid",
            "complete_pct_type",
            "restart_date",
            "reend_date",
        ),
        task_rows,
    )
    _write_table(
        writer,
        "TASKPRED",
        (
            "task_pred_id",
            "task_id",
            "pred_task_id",
            "proj_id",
            "pred_proj_id",
            "pred_type",
            "lag_hr_cnt",
        ),
        predecessor_rows,
    )
    _write_table(
        writer,
        "RSRC",
        (
            "rsrc_id",
            "rsrc_short_name",
            "rsrc_name",
            "rsrc_type",
            "clndr_id",
            "active_flag",
            "def_qty_per_hr",
        ),
        resource_rows,
    )
    _write_table(
        writer,
        "RSRCRATE",
        (
            "rsrc_rate_id",
            "rsrc_id",
            "start_date",
            "max_qty_per_hr",
            "cost_per_qty",
        ),
        resource_rate_rows,
    )
    _write_table(
        writer,
        "TASKRSRC",
        (
            "taskrsrc_id",
            "proj_id",
            "task_id",
            "rsrc_id",
            "target_qty",
            "remain_qty",
            "target_qty_per_hr",
            "remain_qty_per_hr",
            "cost_per_qty",
            "target_cost",
            "remain_cost",
            "target_start_date",
            "target_end_date",
            "restart_date",
            "reend_date",
            "rsrc_type",
            "cost_qty_link_flag",
            "cost_per_qty_source_type",
            "rate_type",
            "act_reg_qty",
            "act_ot_qty",
            "act_reg_cost",
            "act_ot_cost",
        ),
        task_resource_rows,
    )
    writer.writerow(("%E",))

    try:
        return stream.getvalue().encode(XER_ENCODING)
    except UnicodeEncodeError as exc:
        raise XerExportError(
            "Le planning contient des caractères non compatibles avec l’encodage XER."
        ) from exc


def build_xer_filename(project_name: str) -> str:
    from django.utils.text import slugify

    project_slug = slugify(project_name)[:70] or "planning-osmose-inverse"
    return f"{project_slug}-p6-22.12.xer"
