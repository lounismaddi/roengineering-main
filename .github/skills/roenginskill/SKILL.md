python installer_skills_ro.py---
name: reverse-osmosis-hydraulics
description: Hydraulic and process engineering for reverse osmosis (RO) plants (brackish, seawater, reuse). Use for RO sizing, recovery, flux, array/stage design, osmotic pressure and NDP, high-pressure and booster pumps, energy recovery devices, specific energy, pipe sizing, head loss, NPSH, water hammer, CIP and flushing hydraulics, scaling checks, performance normalization, troubleshooting, and code that calculates any of these.
---

# Reverse Osmosis Hydraulic Engineering

## Working rules
- Use SI units: m³/h, bar, mg/L, °C, LMH. State gauge (barg) or absolute (bara).
- Never invent feed water analyses, membrane data or pump curves. Ask for them, or label each assumption.
- Show formula, inputs, result and unit for every calculation.
- Treat the values below as screening values. Final design must be checked against current manufacturer limits and projection software (WAVE, IMSDesign, Toray DS2, Q+ or equivalent).

## Required inputs
1. Required permeate flow and quality (including boron if seawater).
2. Full ion analysis, TDS, pH, temperature range (min, design, max).
3. Water source and pretreatment; SDI15, turbidity, Fe, Mn, SiO2, TOC, chlorine.
4. Brine disposal limits, site elevation, power cost, materials constraints.

If any are missing, list them first, then continue only with stated assumptions.

## Design workflow
1. Check feed water and pretreatment.
2. Select recovery from scaling, osmotic pressure and brine limits.
3. Select membrane and average flux.
4. Size elements, vessels and array.
5. Calculate pressures at minimum and maximum temperature, new and aged membrane.
6. Size pumps, ERD, piping and valves.
7. Check element limits, transients, flushing and CIP.
8. Report with assumptions and open risks.

## Core equations

### Mass balance
- Recovery: `Y = Qp / Qf`
- Concentrate flow: `Qc = Qf - Qp`
- Salt rejection: `R = 1 - Cp / Cf`
- Concentrate TDS: `Cc = (Qf*Cf - Qp*Cp) / Qc`
- Quick concentration factor (full rejection): `CF = 1 / (1 - Y)`
- Average feed-side concentration: `Cfc = Cf * ln(1/(1-Y)) / Y`

### Membrane transport
- Osmotic pressure: `π = φ * Σm_i * R * T` (R = 0.08314 L·bar/mol·K, m_i = molarity of each ion)
- NaCl screening only: about 0.7 to 0.8 bar per 1000 mg/L
- Polarization factor per element: `β = exp(0.7 * Y_element)`; keep β ≤ 1.2
- Net driving pressure: `NDP = (Pf - ΔP/2 - Pp) - (β*π_fc - π_p)`
- Permeate flow: `Qp = A * S * TCF * FF * NDP` (A in LMH/bar, S in m², Qp in L/h)
- Temperature correction: `TCF = exp[K * (1/298 - 1/(273+t))]`, K = 3020 for t ≤ 25 °C, 2640 above
- Average flux: `J = Qp*1000 / S_total` (LMH, with Qp in m³/h)
- Permeate concentration: `Cp = B * β * Cfc * TCF_B / J` (B in LMH)

### Array sizing
- Elements: `N_e = Qp*1000 / (J * S_element)`
- Vessels: `N_v = N_e / elements_per_vessel`, rounded up, then recalculate J
- Typical stages with 6-element vessels: 1 stage for 40-60 % recovery, 2 for 70-80 %, 3 for 85-90 %
- Brackish two-stage vessel ratio: about 2:1
- SWRO is usually single stage, 35-50 % recovery, 6-8 elements per vessel

## Screening limits (8-inch spiral elements)

| Feed source | Average flux, LMH |
|---|---|
| RO permeate (second pass) | 34-43 |
| Well water, SDI < 3 | 27-34 |
| Surface water, SDI < 3 | 22-29 |
| Surface water, SDI < 5 | 20-25 |
| Tertiary effluent after MF/UF | 17-24 |
| Seawater, beach well or UF | 13-20 |
| Seawater, open intake with conventional pretreatment | 12-17 |

- Pressure drop: about 1 bar max per element, 3.5 bar max per vessel.
- Check lead element flux and maximum feed flow, and tail element minimum concentrate flow and β.
- Feed: SDI15 < 5 (target < 3), turbidity < 1 NTU, no measurable free chlorine for polyamide, Fe < 0.05 mg/L.

## Scaling
Evaluate at concentrate conditions, at the worst temperature: LSI (brackish) or S&DSI (high TDS), CaSO4, BaSO4, SrSO4, CaF2 and silica. Take allowable saturation with antiscalant from the antiscalant supplier. State which salt limits recovery.

## Pumps and energy
- Pump power: `P_shaft (kW) = Q * ΔP / (36 * η_pump)`
- Electrical power: `P_el = P_shaft / (η_motor * η_VFD)`
- Specific energy: `SEC = ΣP_el / Qp` (kWh/m³), including intake, pretreatment and booster pumps when stating plant SEC
- Size the HP pump for the worst case (usually low temperature, aged and fouled membrane, highest TDS). Check the high-temperature case for permeate quality and throttling.
- Prefer a VFD over throttling.
- With an isobaric ERD: HP pump flow ≈ Qp + ERD leakage; booster flow ≈ Qc and covers vessel and ERD losses. Include mixing and lubrication flow effects.
- With a turbocharger or Pelton turbine, the HP pump carries the full feed flow.

## Piping and hydraulics
- Head loss: `h_f = f * (L/D) * v²/(2g)`; minor losses `h_m = ΣK * v²/(2g)`
- Friction factor (turbulent): `f = 0.25 / [log10(ε/(3.7D) + 5.74/Re^0.9)]²`
- Typical velocities: suction 0.6-1.5 m/s, discharge and brine 1.5-3 m/s
- `NPSHa = (Ps_abs - Pv)/(ρg) + v_s²/(2g)`, with Ps_abs at the pump suction flange. Require a margin over NPSHr (default: the larger of 1 m or 30 %).
- Water hammer (rapid closure): `ΔP = ρ * a * Δv`. Specify ramp times, slow-acting valves and surge protection.
- Permeate pressure must not exceed feed-side pressure by more than about 0.3 bar, including at shutdown. Check static head on the permeate line.
- Materials: super duplex or equivalent for SWRO high-pressure wetted parts; select brackish alloys from chloride, temperature and pH.

## Sequences and protection
- Start: low-pressure flush and air purge, then ramp the HP pump slowly.
- Stop: ramp down, then flush with permeate.
- Interlocks: low suction pressure, high discharge pressure, high permeate pressure, high ΔP, high ORP or chlorine, high permeate conductivity, low concentrate flow.
- CIP: size pump, tank, cartridge filter and heating from the per-vessel flow given by the membrane maker, one stage at a time.

## Monitoring and troubleshooting
Normalize permeate flow, salt passage and ΔP (ASTM D4516) before judging performance. Investigate or clean at about 10 % loss of normalized flow, 5-10 % rise in salt passage, or 10-15 % rise in ΔP.

| Symptom | Check first |
|---|---|
| Flow down, ΔP up in first stage | Biofouling or particulates |
| Flow down, salt passage up in last stage | Scaling |
| Flow up, salt passage up | Membrane oxidation or mechanical damage |
| Sudden salt passage in one vessel | O-ring or interconnector leak |

## When writing code
- Keep units in variable names (`feed_flow_m3h`, `pressure_bar`).
- Separate input data, physical equations and reporting.
- Reject invalid inputs (Y outside 0-1, negative NDP or flow).
- Iterate pressure and permeate concentration to convergence; calculate element by element for design-level work.
- Add tests that verify water and salt mass balances.

## Output format
1. Inputs and assumptions
2. Calculations
3. Results table: flows, pressures, flux, recovery, TDS, power, SEC
4. Limit checks (pass or fail)
5. Risks and next actions