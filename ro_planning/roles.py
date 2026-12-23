from enum import Enum


class ResourceRole(str, Enum):
    PROJECT_MANAGER = "PM"
    RO_PROCESS_ENGINEER = "RO"
    CIVIL_ENGINEER = "CIV"
    ELECTRICAL_ENGINEER = "EIA"
    PROCUREMENT_SPECIALIST = "PROC"
    SITE_SUPERVISOR = "SITE"
    COMMISSIONING_ENGINEER = "COMM"
    OPERATIONS_ENGINEER = "OM"


RESOURCE_ROLE_LABELS = {
    ResourceRole.PROJECT_MANAGER: "Chef de projet (générique)",
    ResourceRole.RO_PROCESS_ENGINEER: "Ingénieur procédé RO (générique)",
    ResourceRole.CIVIL_ENGINEER: "Ingénieur génie civil (générique)",
    ResourceRole.ELECTRICAL_ENGINEER: "Ingénieur électricité et automatisme (générique)",
    ResourceRole.PROCUREMENT_SPECIALIST: "Spécialiste achats (générique)",
    ResourceRole.SITE_SUPERVISOR: "Superviseur de travaux (générique)",
    ResourceRole.COMMISSIONING_ENGINEER: "Ingénieur mise en service (générique)",
    ResourceRole.OPERATIONS_ENGINEER: "Ingénieur exploitation-maintenance (générique)",
}
