from collections import defaultdict, deque
from decimal import Decimal
from typing import Any, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .roles import ResourceRole


def _decimal_json_schema(schema: dict[str, Any]) -> None:
    schema.pop("anyOf", None)
    schema["type"] = "number"


class ResourceAssignment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: ResourceRole
    units_per_hour: Decimal = Field(
        ge=Decimal("0.05"),
        le=1,
        max_digits=4,
        decimal_places=2,
        description="Affectation en équivalent temps plein, entre 0.05 et 1.",
        json_schema_extra=_decimal_json_schema,
    )

    @property
    def role_label(self) -> str:
        from .roles import RESOURCE_ROLE_LABELS

        return RESOURCE_ROLE_LABELS[self.role]

    @property
    def fte_percent(self) -> int:
        return int(self.units_per_hour * 100)


class ScheduleActivity(BaseModel):
    model_config = ConfigDict(extra="forbid")

    activity_code: str = Field(pattern=r"^[A-Z][A-Z0-9_-]{1,19}$")
    phase_number: int = Field(ge=1, le=6)
    name: str = Field(min_length=3, max_length=80)
    duration_workdays: int = Field(ge=1, le=260)
    predecessors: list[str] = Field(default_factory=list, max_length=8)
    resources: list[ResourceAssignment] = Field(min_length=1, max_length=8)

    @model_validator(mode="after")
    def validate_xer_text_and_resource_roles(self) -> Self:
        if any(character in self.name for character in "\t\r\n"):
            raise ValueError("Le nom d’activité contient un séparateur XER interdit.")
        roles = [assignment.role for assignment in self.resources]
        if len(roles) != len(set(roles)):
            raise ValueError("Une ressource ne peut être affectée deux fois à la même activité.")
        return self


class ScheduleProposal(BaseModel):
    model_config = ConfigDict(extra="forbid")

    assumptions: list[str] = Field(min_length=1, max_length=10)
    activities: list[ScheduleActivity] = Field(min_length=6, max_length=48)

    @model_validator(mode="after")
    def validate_phases_and_dependencies(self) -> Self:
        codes = [activity.activity_code for activity in self.activities]
        if len(codes) != len(set(codes)):
            raise ValueError("Les codes d’activité doivent être uniques.")

        phase_by_code = {
            activity.activity_code: activity.phase_number
            for activity in self.activities
        }
        if set(phase_by_code.values()) != set(range(1, 7)):
            raise ValueError("Le planning doit contenir au moins une activité par phase.")

        adjacency: dict[str, list[str]] = defaultdict(list)
        in_degree = {code: 0 for code in codes}
        for activity in self.activities:
            if len(activity.predecessors) != len(set(activity.predecessors)):
                raise ValueError("Une activité ne peut pas répéter un prédécesseur.")
            for predecessor in activity.predecessors:
                if predecessor not in phase_by_code or predecessor == activity.activity_code:
                    raise ValueError("Le planning contient un prédécesseur inconnu ou invalide.")
                if phase_by_code[predecessor] > activity.phase_number:
                    raise ValueError("Une phase ne peut dépendre d’une phase ultérieure.")
                adjacency[predecessor].append(activity.activity_code)
                in_degree[activity.activity_code] += 1
            if activity.phase_number > 1 and not activity.predecessors:
                raise ValueError(
                    "Une activité après la phase 1 doit avoir un prédécesseur."
                )

        for phase_number in range(2, 7):
            has_previous_phase_link = any(
                activity.phase_number == phase_number
                and any(
                    phase_by_code[predecessor] == phase_number - 1
                    for predecessor in activity.predecessors
                )
                for activity in self.activities
            )
            if not has_previous_phase_link:
                raise ValueError(
                    "Chaque phase doit être reliée à la phase précédente."
                )

        ready = deque(code for code in codes if in_degree[code] == 0)
        visited = 0
        while ready:
            predecessor = ready.popleft()
            visited += 1
            for successor in adjacency[predecessor]:
                in_degree[successor] -= 1
                if in_degree[successor] == 0:
                    ready.append(successor)
        if visited != len(codes):
            raise ValueError("Le planning contient une boucle de dépendances.")
        return self


class AnalysisFinding(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=3, max_length=100)
    observation: str = Field(min_length=10, max_length=600)
    implication: str = Field(min_length=10, max_length=600)


class AnalysisRecommendation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    priority: Literal["haute", "moyenne", "basse"]
    action: str = Field(min_length=10, max_length=400)
    rationale: str = Field(min_length=10, max_length=600)


class DimensioningProposal(BaseModel):
    model_config = ConfigDict(extra="forbid")

    equipment: str = Field(min_length=3, max_length=100)
    proposal: str = Field(min_length=3, max_length=300)
    unit: str = Field(min_length=1, max_length=30)
    basis: str = Field(min_length=10, max_length=500)
    limitations: str = Field(min_length=10, max_length=500)


class AnalysisCitation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reference_id: Literal["ro_screening_basis"]
    section: str = Field(min_length=2, max_length=120)


class ROAnalysis(BaseModel):
    model_config = ConfigDict(extra="forbid")

    summary: str = Field(min_length=20, max_length=1000)
    findings: list[AnalysisFinding] = Field(min_length=1, max_length=8)
    recommendations: list[AnalysisRecommendation] = Field(
        min_length=1,
        max_length=8,
    )
    dimensioning_proposals: list[DimensioningProposal] = Field(
        min_length=1,
        max_length=8,
    )
    missing_inputs: list[str] = Field(max_length=20)
    citations: list[AnalysisCitation] = Field(min_length=1, max_length=5)
