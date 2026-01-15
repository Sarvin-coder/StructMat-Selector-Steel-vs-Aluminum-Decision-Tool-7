import streamlit as st
import pandas as pd

# ---------------------------------------------------------
# Steel vs Aluminium Structural Material Selection Tool
# Simple Interactive Version + Bar/Line Graphs
# ---------------------------------------------------------

st.set_page_config(page_title="Steel vs Aluminium Tool", page_icon="⚙️", layout="centered")

st.title("⚙️ Steel vs Aluminium Structural Material Selection Tool")
st.write("Users enter data → the app calculates using formulas → compares steel vs aluminium and recommends the better option.")

# -----------------------------
# Material property data (fixed typical values)
# -----------------------------
steel = {
    "name": "Steel",
    "tensile_strength": 400,   # MPa
    "yield_strength": 250,     # MPa
    "E": 200,                  # GPa
    "density": 7850,           # kg/m^3
    "cost": 3.0,               # RM/kg
    "corrosion_rating": 2      # /5
}

aluminum = {
    "name": "Aluminium",
    "tensile_strength": 310,   # MPa
    "yield_strength": 275,     # MPa
    "E": 69,                   # GPa
    "density": 2700,           # kg/m^3
    "cost": 12.0,              # RM/kg
    "corrosion_rating": 5      # /5
}

# ---------------------------------------------------------
# Helper: Beam formula calculations (slides)
# ---------------------------------------------------------
def beam_udl_calc(L, w_kN_m, b, h, mat):
    w = w_kN_m * 1000.0  # N/m
    Mmax = (w * (L ** 2)) / 8.0  # N·m
    I = (b * (h ** 3)) / 12.0  # m^4
    c = h / 2.0
    sigma_Pa = (Mmax * c) / I
    sigma_MPa = sigma_Pa / 1e6

    sigma_y = mat["yield_strength"]  # MPa
    fos = sigma_y / sigma_MPa if sigma_MPa > 0 else float("inf")

    E = mat["E"] * 1e9  # Pa
    delta_m = (5 * w * (L ** 4)) / (384 * E * I)
    delta_mm = delta_m * 1000.0

    delta_allow_mm = (L / 360.0) * 1000.0
    pass_deflection = delta_mm <= delta_allow_mm

    V = b * h * L
    mass = mat["density"] * V
    total_cost = mass * mat["cost"]

    return {
        "Mmax (N·m)": Mmax,
        "I (m⁴)": I,
        "Stress (MPa)": sigma_MPa,
        "FOS": fos,
        "Deflection (mm)": delta_mm,
        "Allowable (mm)": delta_allow_mm,
        "PASS (Deflection)": pass_deflection,
        "Volume (m³)": V,
        "Mass (kg)": mass,
        "Cost (RM)": total_cost
    }

# ---------------------------------------------------------
# Application 1: Beam Design (UDL) + Graphs
# ---------------------------------------------------------
def application_1_beam():
    st.subheader("Application 1: Beam Design (Simply Supported Beam + UDL)")
    st.write("Enter span, UDL, and beam dimensions. The tool calculates results for **steel and aluminium** and compares them.")

    col1, col2 = st.columns(2)
    with col1:
        L = st.number_input("Span L (m)", value=6.0, min_value=0.1)
        w = st.number_input("UDL w (kN/m)", value=12.0, min_value=0.0)
    with col2:
        b = st.number_input("Width b (m)", value=0.10, min_value=0.001)
        h = st.number_input("Height h (m)", value=0.20, min_value=0.001)

    if st.button("Run Beam Calculation ✅"):
        s = beam_udl_calc(L, w, b, h, steel)
        a = beam_udl_calc(L, w, b, h, aluminum)

        # Table output
        df = pd.DataFrame({
            "Metric": list(s.keys()),
            "Steel": list(s.values()),
            "Aluminium": list(a.values())
        })
        st.dataframe(df, hide_index=True)

        # ---- Bar chart comparisons (simple)
        st.markdown("### 📊 Bar Graph Comparison")
        bar_df = pd.DataFrame({
            "Steel": {
                "Stress (MPa)": s["Stress (MPa)"],
                "FOS": s["FOS"],
                "Deflection (mm)": s["Deflection (mm)"],
                "Mass (kg)": s["Mass (kg)"],
                "Cost (RM)": s["Cost (RM)"]
            },
            "Aluminium": {
                "Stress (MPa)": a["Stress (MPa)"],
                "FOS": a["FOS"],
                "Deflection (mm)": a["Deflection (mm)"],
                "Mass (kg)": a["Mass (kg)"],
                "Cost (RM)": a["Cost (RM)"]
            }
        })
        st.bar_chart(bar_df)

        # ---- Line graph: deflection vs span (very easy and nice)
        st.markdown("### 📈 Line Graph: Deflection vs Span (Same load & section)")
        spans = [L * 0.5, L * 0.75, L, L * 1.25, L * 1.5]
        steel_def = [beam_udl_calc(x, w, b, h, steel)["Deflection (mm)"] for x in spans]
        alu_def = [beam_udl_calc(x, w, b, h, aluminum)["Deflection (mm)"] for x in spans]
        line_df = pd.DataFrame({"Steel": steel_def, "Aluminium": alu_def}, index=spans)
        line_df.index.name = "Span (m)"
        st.line_chart(line_df)

        # Recommendation logic (simple and clear)
        st.markdown("### ✅ Recommendation")
        if s["PASS (Deflection)"] and not a["PASS (Deflection)"]:
            st.success("✅ Recommendation: **STEEL** (Aluminium fails deflection limit).")
        elif a["PASS (Deflection)"] and not s["PASS (Deflection)"]:
            st.success("✅ Recommendation: **ALUMINIUM** (Steel fails deflection limit).")
        else:
            # if both pass, choose cheaper
            if s["Cost (RM)"] < a["Cost (RM)"]:
                st.success("✅ Recommendation: **STEEL** (both pass, steel is cheaper).")
            else:
                st.success("✅ Recommendation: **ALUMINIUM** (both pass, aluminium is lighter).")

# ---------------------------------------------------------
# Application 2: Weight-based (interactive)
# ---------------------------------------------------------
def application_2_weight():
    st.subheader("Application 2: Weight-Based Selection")
    st.write("Enter geometry → the app calculates mass and recommends the lighter material.")

    L = st.number_input("Length L (m)", value=6.0, min_value=0.1, key="wL")
    b = st.number_input("Width b (m)", value=0.10, min_value=0.001, key="wb")
    h = st.number_input("Height h (m)", value=0.20, min_value=0.001, key="wh")

    if st.button("Run Weight Comparison ✅"):
        V = b * h * L
        ms = steel["density"] * V
        ma = aluminum["density"] * V

        st.write(f"Steel mass: **{ms:.2f} kg**")
        st.write(f"Aluminium mass: **{ma:.2f} kg**")

        st.bar_chart(pd.DataFrame({"Mass (kg)": {"Steel": ms, "Aluminium": ma}}))

        if ma < ms:
            st.success("✅ Recommendation: **ALUMINIUM** (lighter).")
        else:
            st.success("✅ Recommendation: **STEEL**.")

# ---------------------------------------------------------
# Application 3: Cost-based (interactive)
# ---------------------------------------------------------
def application_3_cost():
    st.subheader("Application 3: Cost-Based Selection")
    st.write("Enter geometry → the app estimates total cost and recommends the cheaper material.")

    L = st.number_input("Length L (m)", value=6.0, min_value=0.1, key="cL")
    b = st.number_input("Width b (m)", value=0.10, min_value=0.001, key="cb")
    h = st.number_input("Height h (m)", value=0.20, min_value=0.001, key="ch")

    if st.button("Run Cost Comparison ✅"):
        V = b * h * L
        steel_total = (steel["density"] * V) * steel["cost"]
        alu_total = (aluminum["density"] * V) * aluminum["cost"]

        st.write(f"Steel cost: **RM {steel_total:.2f}**")
        st.write(f"Aluminium cost: **RM {alu_total:.2f}**")

        st.bar_chart(pd.DataFrame({"Cost (RM)": {"Steel": steel_total, "Aluminium": alu_total}}))

        if steel_total < alu_total:
            st.success("✅ Recommendation: **STEEL** (cheaper).")
        else:
            st.success("✅ Recommendation: **ALUMINIUM** (cheaper).")

# ---------------------------------------------------------
# Application 4: Corrosion (simple)
# ---------------------------------------------------------
def application_4_corrosion():
    st.subheader("Application 4: Corrosion Resistance Selection")
    env = st.selectbox("Select environment:", ["Indoor (dry)", "Outdoor (normal)", "Coastal / corrosive"])

    if st.button("Run Corrosion Check ✅"):
        st.bar_chart(pd.DataFrame({"Corrosion Rating": {"Steel": steel["corrosion_rating"], "Aluminium": aluminum["corrosion_rating"]}}))

        if env == "Coastal / corrosive":
            st.success("✅ Recommendation: **ALUMINIUM** (better corrosion resistance).")
        else:
            st.success("✅ Recommendation: **STEEL** (cost-effective; can be protected using coating).")

# ---------------------------------------------------------
# Application 5: Element recommendation
# ---------------------------------------------------------
def application_5_element():
    st.subheader("Application 5: Structural Element Recommendation")
    element = st.selectbox("Select structural element:", ["Beam", "Column", "Slab", "Truss", "Frame"])

    if st.button("Run Recommendation ✅"):
        if element == "Beam":
            st.success("✅ Beam → **STEEL** (stiffness + deflection control).")
        elif element == "Column":
            st.success("✅ Column → **STEEL** (compression strength).")
        elif element == "Slab":
            st.success("✅ Slab → **STEEL** (cost-effective + durable).")
        elif element == "Truss":
            st.success("✅ Truss → **ALUMINIUM** (lightweight).")
        else:
            st.success("✅ Frame → **STEEL** for strength, **ALUMINIUM** if corrosion priority.")

# ---------------------------------------------------------
# Main menu (App 1–5)
# ---------------------------------------------------------
module = st.selectbox(
    "Select an Application Module:",
    [
        "Application 1: Beam Design (UDL + Graphs)",
        "Application 2: Weight-Based Selection",
        "Application 3: Cost-Based Selection",
        "Application 4: Corrosion Resistance Selection",
        "Application 5: Structural Element Recommendation"
    ]
)

st.markdown("---")

if module == "Application 1: Beam Design (UDL + Graphs)":
    application_1_beam()
elif module == "Application 2: Weight-Based Selection":
    application_2_weight()
elif module == "Application 3: Cost-Based Selection":
    application_3_cost()
elif module == "Application 4: Corrosion Resistance Selection":
    application_4_corrosion()
else:
    application_5_element()

st.markdown("---")
st.caption("KKCE1112 | Simple Interactive Tool + Bar/Line Graphs")
