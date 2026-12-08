"""Deterministic BIS IS 10500:2012 & WHO water-quality assessment engine."""

from __future__ import annotations

from dataclasses import dataclass

from app.config import PARAMETER_STANDARDS


@dataclass
class ParameterCheck:
    parameter: str
    label: str
    observed_value: float
    unit: str
    reference_range: str
    source: str
    status: str  # "Normal" | "Caution" | "Abnormal"
    explanation: str


def evaluate_parameters(
    ph: float,
    tds_mg_l: float,
    turbidity_ntu: float,
    temperature_c: float,
) -> tuple[str, list[ParameterCheck], str]:
    """Evaluate sample measurements against BIS IS 10500:2012 and WHO guidelines.

    Returns:
        (assessment_status, parameter_checks, overall_explanation)
    """
    checks: list[ParameterCheck] = []

    # 1. pH
    ph_std = PARAMETER_STANDARDS["ph"]
    if ph < ph_std["acceptable_min"] or ph > ph_std["acceptable_max"]:
        ph_status = "Abnormal"
        ph_exp = (
            f"pH {ph:.2f} lies outside the BIS IS 10500:2012 strict acceptable range "
            f"(6.5–8.5), indicating corrosive acidity or excessive alkalinity."
        )
    elif ph < ph_std["caution_low"] or ph > ph_std["caution_high"]:
        ph_status = "Caution"
        ph_exp = (
            f"pH {ph:.2f} is within 6.5–8.5 but near boundary limits, which can reduce "
            f"chlorine disinfection efficiency."
        )
    else:
        ph_status = "Normal"
        ph_exp = f"pH {ph:.2f} is within the optimal BIS/WHO range (6.5–8.5)."

    checks.append(
        ParameterCheck(
            parameter="ph",
            label=ph_std["label"],
            observed_value=round(ph, 2),
            unit=ph_std["unit"],
            reference_range=ph_std["acceptable_range"],
            source=ph_std["source"],
            status=ph_status,
            explanation=ph_exp,
        )
    )

    # 2. TDS
    tds_std = PARAMETER_STANDARDS["tds_mg_l"]
    if tds_mg_l > tds_std["permissible_max"]:
        tds_status = "Abnormal"
        tds_exp = (
            f"TDS {tds_mg_l:.1f} mg/L exceeds the BIS IS 10500:2012 maximum permissible "
            f"limit of 2000 mg/L, making water unpalatable and unsuitable without treatment."
        )
    elif tds_mg_l > tds_std["acceptable_max"]:
        tds_status = "Caution"
        tds_exp = (
            f"TDS {tds_mg_l:.1f} mg/L exceeds the 500 mg/L acceptable limit (within 2000 mg/L "
            f"permissible fallback), indicating elevated dissolved salts/minerals."
        )
    else:
        tds_status = "Normal"
        tds_exp = f"TDS {tds_mg_l:.1f} mg/L meets the BIS IS 10500:2012 acceptable limit (≤ 500 mg/L)."

    checks.append(
        ParameterCheck(
            parameter="tds_mg_l",
            label=tds_std["label"],
            observed_value=round(tds_mg_l, 2),
            unit=tds_std["unit"],
            reference_range=tds_std["acceptable_range"],
            source=tds_std["source"],
            status=tds_status,
            explanation=tds_exp,
        )
    )

    # 3. Turbidity
    turb_std = PARAMETER_STANDARDS["turbidity_ntu"]
    if turbidity_ntu > turb_std["permissible_max"]:
        turb_status = "Abnormal"
        turb_exp = (
            f"Turbidity {turbidity_ntu:.2f} NTU exceeds the BIS permissible limit of 5.0 NTU. "
            f"Suspended particulates can shield pathogens from disinfection."
        )
    elif turbidity_ntu > turb_std["acceptable_max"]:
        turb_status = "Caution"
        turb_exp = (
            f"Turbidity {turbidity_ntu:.2f} NTU exceeds the 1.0 NTU acceptable limit "
            f"(within 5.0 NTU permissible limit); filtration is advisable."
        )
    else:
        turb_status = "Normal"
        turb_exp = f"Turbidity {turbidity_ntu:.2f} NTU is within the BIS 1.0 NTU acceptable limit."

    checks.append(
        ParameterCheck(
            parameter="turbidity_ntu",
            label=turb_std["label"],
            observed_value=round(turbidity_ntu, 2),
            unit=turb_std["unit"],
            reference_range=turb_std["acceptable_range"],
            source=turb_std["source"],
            status=turb_status,
            explanation=turb_exp,
        )
    )

    # 4. Temperature
    temp_std = PARAMETER_STANDARDS["temperature_c"]
    if temperature_c > temp_std["high_risk_max"] or temperature_c < temp_std["high_risk_min"]:
        temp_status = "Caution"
        temp_exp = (
            f"Temperature {temperature_c:.1f} °C lies outside typical cool supply temperatures; "
            f"warm water (> 32 °C) accelerates microbial growth and chlorine decay."
        )
    elif temperature_c > temp_std["operational_max"] or temperature_c < temp_std["operational_min"]:
        temp_status = "Caution"
        temp_exp = (
            f"Temperature {temperature_c:.1f} °C is moderately elevated/cool relative to the "
            f"10–25 °C WHO operational reference."
        )
    else:
        temp_status = "Normal"
        temp_exp = f"Temperature {temperature_c:.1f} °C is within normal operational range (10–25 °C)."

    checks.append(
        ParameterCheck(
            parameter="temperature_c",
            label=temp_std["label"],
            observed_value=round(temperature_c, 2),
            unit=temp_std["unit"],
            reference_range=temp_std["acceptable_range"],
            source=temp_std["source"],
            status=temp_status,
            explanation=temp_exp,
        )
    )

    abnormal = [c for c in checks if c.status == "Abnormal"]
    caution = [c for c in checks if c.status == "Caution"]

    if abnormal:
        overall_status = "High Risk"
        drivers = ", ".join(f"{c.label} ({c.observed_value} {c.unit})" for c in abnormal)
        summary = (
            f"High Risk under BIS IS 10500:2012 / WHO guidelines due to permissible-limit exceedance in: {drivers}."
        )
    elif caution:
        overall_status = "Moderate Risk"
        drivers = ", ".join(f"{c.label} ({c.observed_value} {c.unit})" for c in caution)
        summary = (
            f"Moderate Risk: parameters remain within maximum permissible bounds but triggered caution flags for: {drivers}."
        )
    else:
        overall_status = "Safe"
        summary = "Safe: all four measured physicochemical parameters fall within BIS IS 10500:2012 and WHO acceptable ranges."

    return overall_status, checks, summary
