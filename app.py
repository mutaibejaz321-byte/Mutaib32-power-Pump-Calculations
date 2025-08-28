import gradio as gr
import math

# ----------------------------
# Constants
# ----------------------------
g = 9.81  # gravitational acceleration, m/s²
rho_water = 1000  # reference density (kg/m³)

# ----------------------------
# Helper functions
# ----------------------------
def to_SI_flow(Q, unit):
    """Convert flow rate to m³/s."""
    if unit == "m³/s": return Q
    if unit == "m³/h": return Q / 3600
    if unit == "L/s": return Q / 1000
    if unit == "gpm": return Q * 0.0000630902  # US gallon/min
    return Q

def to_SI_head(H, unit):
    """Convert head to meters."""
    if unit == "m": return H
    if unit == "ft": return H * 0.3048
    return H

def hydraulic_power(rho, Q_m3s, H_m):
    """Return hydraulic power in Watts."""
    return rho * g * Q_m3s * H_m

def shaft_power(P_h, eta):
    """Return shaft power in Watts."""
    return P_h / eta if eta > 0 else float("inf")

def convert_power_units(P_watts):
    """Return power in kW and hp."""
    kW = P_watts / 1000
    hp = P_watts / 745.7
    return kW, hp

def torque_calc(P_s, rpm):
    """Return motor shaft torque in N·m."""
    if rpm <= 0:
        return None
    omega = 2 * math.pi * (rpm / 60)  # rad/s
    return P_s / omega

def calc_npsha(P_atm, P_vap, Hs, Hf, rho):
    """
    Calculate NPSH Available (m).
    NPSHA = (P_atm - P_vap)/(ρg) + Hs - Hf
    Inputs:
      P_atm, P_vap in Pa
      Hs = static suction head (m)
      Hf = suction line losses (m)
      rho = fluid density (kg/m³)
    """
    return (P_atm - P_vap) / (rho * g) + Hs - Hf

# ----------------------------
# Main calculator function
# ----------------------------
def pump_calculator(Q, Q_unit, H, H_unit, rho, eta_pct, rpm, 
                    P_atm, P_vap, Hs, Hf):
    try:
        # Convert units
        Q_si = to_SI_flow(Q, Q_unit)
        H_si = to_SI_head(H, H_unit)
        eta = eta_pct / 100.0

        # Powers
        P_h = hydraulic_power(rho, Q_si, H_si)
        P_s = shaft_power(P_h, eta)
        P_h_kW, P_h_hp = convert_power_units(P_h)
        P_s_kW, P_s_hp = convert_power_units(P_s)

        # Torque
        torque = torque_calc(P_s, rpm) if rpm > 0 else None

        # NPSH
        NPSHA = calc_npsha(P_atm, P_vap, Hs, Hf, rho)

        # Result text
        result = (
            f"🔹 **Hydraulic Power (P_h):** {P_h_kW:.3f} kW | {P_h_hp:.2f} hp\n"
            f"🔹 **Shaft/Brake Power (P_s):** {P_s_kW:.3f} kW | {P_s_hp:.2f} hp (η={eta_pct}%)\n"
        )
        if torque:
            result += f"🔹 **Motor Torque:** {torque:.2f} N·m at {rpm} rpm\n"
        result += f"🔹 **NPSH Available (NPSHA):** {NPSHA:.2f} m\n"
        result += (
            "\n📌 Formulae:\n"
            "- P_h = ρ·g·Q·H\n"
            "- P_s = P_h / η\n"
            "- Torque = P_s / ω,  ω=2πN/60\n"
            "- NPSHA = (P_atm - P_vap)/(ρg) + Hs - Hf"
        )

        return result

    except Exception as e:
        return f"❌ Error: {e}"

# ----------------------------
# Gradio UI
# ----------------------------
with gr.Blocks() as demo:
    gr.Markdown("## 💧 Pump Power & NPSH Calculator (Chemical Engineering – Fluids)")

    with gr.Row():
        Q = gr.Number(value=50, label="Flow Rate")
        Q_unit = gr.Dropdown(["m³/s", "m³/h", "L/s", "gpm"], value="m³/h", label="Flow Unit")

    with gr.Row():
        H = gr.Number(value=30, label="Pump Head")
        H_unit = gr.Dropdown(["m", "ft"], value="m", label="Head Unit")

    rho = gr.Number(value=1000, label="Fluid Density (kg/m³)")
    eta_pct = gr.Slider(1, 100, value=70, step=1, label="Pump Efficiency (%)")
    rpm = gr.Number(value=1450, label="Motor Speed (rpm)", precision=0)

    gr.Markdown("### Suction Conditions (for NPSH)")
    with gr.Row():
        P_atm = gr.Number(value=101325, label="Atmospheric Pressure (Pa)")
        P_vap = gr.Number(value=2339, label="Vapour Pressure (Pa)")  # water at 20°C
    with gr.Row():
        Hs = gr.Number(value=2.0, label="Static Suction Head (m)")
        Hf = gr.Number(value=0.5, label="Suction Line Losses (m)")

    output = gr.Textbox(label="Results", lines=10)

    btn = gr.Button("Calculate")
    btn.click(pump_calculator, [Q, Q_unit, H, H_unit, rho, eta_pct, rpm, P_atm, P_vap, Hs, Hf], output)

demo.launch()
