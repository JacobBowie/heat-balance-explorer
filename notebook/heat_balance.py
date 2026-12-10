# /// script
# requires-python = ">=3.11"
# dependencies = ["marimo==0.26.1", "altair>=5"]
# ///
"""Teaching notebook: the body's heat balance, live.

Self-contained (standard library + altair only) so it exports to a browser
(WASM) bundle with no local package. The model is a Gagge two-node model; see
README.md for its form, sources and limits.

Run:  uv run marimo run notebook/heat_balance.py
"""

import marimo

__generated_with = "0.26.1"
app = marimo.App(width="medium", app_title="Heat Balance Explorer",
                 css_file="heat_balance.css")


@app.cell
def _():
    import marimo as mo
    import altair as alt
    import math

    # Chart theme matched to jacobbowie.com (Inter, site ink, light grid).
    # Cross-version registration: Pyodide ships Altair 5.4 (alt.themes only);
    # host Altair >= 5.5 uses alt.theme. Using the 5.5-only API would blank WASM.
    _SITE = {"config": {
        "font": "Inter", "background": "white", "view": {"stroke": "transparent"},
        "axis": {"labelColor": "#4b5563", "titleColor": "#1f2937", "labelFontSize": 12,
                 "titleFontSize": 13, "titleFontWeight": 600, "gridColor": "#e5e7eb",
                 "domainColor": "#9ca3af", "tickColor": "#9ca3af"},
        "title": {"font": "Inter", "fontSize": 14, "fontWeight": 600, "color": "#1f2937",
                  "anchor": "start"},
        "legend": {"labelColor": "#1f2937", "labelFontSize": 12},
        "text": {"font": "Inter"},
    }}
    if hasattr(getattr(alt, "theme", None), "register"):
        alt.theme.register("site", enable=True)(lambda _c=_SITE: _c)
    else:
        alt.themes.register("site", lambda _c=_SITE: _c)
        alt.themes.enable("site")

    return alt, math, mo


@app.cell
def _(mo):
    mo.md(r"""
    # Where does the heat go?

    Your muscles turn most of the energy they use into heat. To keep core temperature steady,
    the body has to get rid of that heat as fast as it makes it:

    $$S \;=\; (M - W)\;-\;(R + C)\;-\;E_{\text{resp}}\;-\;E_{\text{sweat}}$$

    | Term | Meaning |
    |:---|:---|
    | $M - W$ | heat produced by metabolism (minus the work done on the outside world) |
    | $R + C$ | dry exchange with the surroundings: radiation and convection. Negative when the surroundings are hotter than the skin |
    | $E_{\text{resp}}$ | heat lost by breathing (warming and humidifying the air breathed in) |
    | $E_{\text{sweat}}$ | heat carried away when sweat evaporates from the skin |
    | $S$ | heat **stored**. If $S > 0$, body temperature rises |

    Move the sliders and watch a simulated person respond over time. The model is the
    **Gagge two-node model**: the body as a core and a skin layer, with skin blood flow and
    sweating switched on as the core and skin warm up.
    """)
    return


@app.cell
def _(mo):
    t_a = mo.ui.slider(start=15, stop=50, step=1, value=40, label="Air temperature (°C)",
                       show_value=True)
    rh = mo.ui.slider(start=10, stop=95, step=5, value=40, label="Relative humidity (%)",
                      show_value=True)
    M = mo.ui.slider(start=58, stop=400, step=2, value=180,
                     label="Metabolic rate (W/m²)", show_value=True)
    minutes = mo.ui.slider(start=10, stop=120, step=5, value=90, label="Duration (min)",
                           show_value=True)
    mo.vstack([
        mo.md("### The conditions"),
        mo.hstack([t_a, rh], justify="start", gap=2, wrap=True),
        mo.hstack([M, minutes], justify="start", gap=2, wrap=True),
        mo.md(
            "<small>Metabolic rate guide: 58 = seated rest, about 115 = walking, "
            "about 180 = brisk walking or easy cycling, about 290 = hard cycling or fast uphill walking, 400 = slow jogging. "
            "Fixed: light running kit (shorts and singlet, about 0.15 clo), radiant "
            "temperature equal to air temperature, air speed 1 m/s, a 70 kg, 1.75 m person.</small>"
        ),
    ])
    return M, minutes, rh, t_a


@app.cell
def _(last, mo):
    # One-line result right under the controls; the full table sits below the charts.
    _ceiling = 0.85 * last["Emax"]
    _ratio = last["Ereq"] / _ceiling if _ceiling > 1e-6 else float("inf")
    rise_per_h = last["S"] / (70.0 * 0.97)  # °C per hour, whole body
    # "At the limit" also covers a small residual store (< 0.25 °C/h): core has
    # effectively levelled off, but evaporation is maxed out.
    if _ratio < 0.95:
        verdict = "Compensable"
    elif _ratio <= 1.0 or rise_per_h < 0.25:
        verdict = "At the limit"
    else:
        verdict = "Uncompensable"
    mo.callout(mo.md(
        f"**{verdict}.** At {last['time_min']:.0f} min: core {last['t_core']:.2f} °C, "
        f"skin {last['t_skin']:.2f} °C, sweat {last['m_sweat']:.0f} g/h per m²."),
        kind="neutral")
    return rise_per_h, verdict


@app.cell
def _(math):
    # ---- Gagge two-node model (port of thermal_models.gagge; keep in sync) ----
    T_CORE_SET, T_SK_SET = 36.8, 33.7          # set points, °C
    M_BL_NEUTRAL, C_DIL, C_STR = 6.3, 200.0, 0.5  # skin blood flow controller
    C_SW = 170.0                                  # sweating gain, g/h/m² per K
    C_BODY, LR, HFG = 0.97, 16.5, 0.68            # Wh/(kg K); K/kPa; W h/g
    W_CAP, W_DIFF, TAU_H = 0.85, 0.06, 0.1        # wettedness cap; diffusion; h

    def p_sat(t):
        """Saturation vapour pressure, kPa."""
        return math.exp(18.956 - 4030.18 / (t + 235.0)) / 10.0

    def rates(y, env):
        t_c, t_s, m_bl, m_sw = y
        sc = max(0.0, t_c - T_CORE_SET); scc = max(0.0, T_CORE_SET - t_c)
        ss = max(0.0, t_s - T_SK_SET); ssc = max(0.0, T_SK_SET - t_s)
        sb = max(0.0, (sc + ss) / 2.0)
        bl_t = (M_BL_NEUTRAL + C_DIL * sc) / (1.0 + C_STR * ssc)
        bl_t = min(max(bl_t, 0.5 * M_BL_NEUTRAL), 14.0 * M_BL_NEUTRAL)
        sw_t = 0.0 if sb <= 0 else min(C_SW * sb * math.exp(ss / 10.7), 500.0)
        shiv = 19.4 * ssc * scc
        M_ = env["M"] + shiv
        H = M_
        clo_ = env["clo"]; fcl = 1.0 + 0.31 * clo_
        v = env["v"]; hc = 3.61 if v < 0.2 else 8.3 * max(v, 1e-9) ** 0.6
        t_a_, t_r = env["t_a"], env["t_r"]
        hr = 4.0 * 0.95 * 5.67e-8 * 0.73 * (273.2 + (t_s + t_r) / 2.0) ** 3
        h = hr + hc
        to = (hr * t_r + hc * t_a_) / h
        cr = (t_s - to) / (0.155 * clo_ + 1.0 / (fcl * h))
        p_a = p_sat(t_a_) * env["rh"] / 100.0
        resp = 0.0014 * M_ * (34.0 - t_a_) + 0.0173 * M_ * (5.86618428 - p_a)
        e_max = max(0.0, (p_sat(t_s) - p_a) / (0.005 + 1.0 / (fcl * LR * hc)))
        e_diff = W_DIFF * e_max
        e_reg = min(m_sw * HFG, max(0.0, e_max - e_diff))
        w = min(W_CAP, (e_diff + e_reg) / e_max) if e_max > 1e-9 else W_DIFF
        e_sk = w * e_max
        alpha = 0.0418 + 0.745 / (m_bl + 0.585)
        q = m_bl * 1.163 * (t_c - t_s)
        s_core, s_skin = H - resp - q, q - cr - e_sk
        ad, mass = env["ad"], env["mass"]
        d = [s_core * ad / ((1 - alpha) * mass * C_BODY),
             s_skin * ad / (alpha * mass * C_BODY),
             (bl_t - m_bl) / TAU_H, (sw_t - m_sw) / TAU_H]
        return d, dict(H=H, CR=cr, resp=resp, E=e_sk, Emax=e_max, w=w,
                       Ereq=H - cr - resp, S=s_core + s_skin)

    def simulate(t_a, rh, M, clo, minutes=90, t_r=None, v=1.0, mass=70.0, height=1.75,
                 dt_min=0.1):
        """RK4 at dt_min; one output row per minute. Fluxes in W (whole body)."""
        ad = 0.202 * mass ** 0.425 * height ** 0.725   # Du Bois surface area, m²
        env = dict(t_a=t_a, t_r=t_a if t_r is None else t_r, rh=rh, M=M, clo=clo,
                   v=v, mass=mass, ad=ad)
        y = [T_CORE_SET, T_SK_SET, M_BL_NEUTRAL, 0.0]
        h = dt_min / 60.0
        n = int(round(minutes / dt_min)); k_out = int(round(1.0 / dt_min))
        rows = []
        for i in range(n + 1):
            if i % k_out == 0:
                _, f = rates(y, env)
                rows.append(dict(time_min=round(i * dt_min, 6), t_core=y[0], t_skin=y[1],
                                 m_bl=y[2], m_sweat=y[3],
                                 **{k: (val if k == "w" else val * ad)
                                    for k, val in f.items()}))
            if i == n:
                break
            k1, _ = rates(y, env)
            k2, _ = rates([a + h / 2 * b for a, b in zip(y, k1)], env)
            k3, _ = rates([a + h / 2 * b for a, b in zip(y, k2)], env)
            k4, _ = rates([a + h * b for a, b in zip(y, k3)], env)
            y = [a + h / 6 * (b1 + 2 * b2 + 2 * b3 + b4)
                 for a, b1, b2, b3, b4 in zip(y, k1, k2, k3, k4)]
        return rows

    return (simulate,)


@app.cell
def _(M, minutes, rh, simulate, t_a):
    CLO = 0.15  # light exercise clothing, fixed (see "What this model leaves out")
    rows = simulate(t_a.value, rh.value, M.value, CLO, minutes=minutes.value)
    last = rows[-1]
    return last, rows


@app.cell
def _(alt, rows):
    # Core and skin temperature. Site palette (NPG red / navy). Series are named at
    # the line ends in ink beside a colour dot (text never wears the series colour);
    # hovering anywhere shows a crosshair and both values at that minute.
    _long = [dict(time_min=r["time_min"], series=s, temp=r[k])
             for r in rows for s, k in (("Core", "t_core"), ("Skin", "t_skin"))]
    _wide = [dict(time_min=r["time_min"], core=r["t_core"], skin=r["t_skin"]) for r in rows]
    _end = [d for d in _long if d["time_min"] == rows[-1]["time_min"]]
    _color = alt.Color("series:N", legend=None,
                       scale=alt.Scale(domain=["Core", "Skin"], range=["#E64B35", "#3C5BA0"]))
    _x = alt.X("time_min:Q", title="Time (min)")
    _y = alt.Y("temp:Q", title="Temperature (°C)", scale=alt.Scale(zero=False))
    _hover = alt.selection_point(fields=["time_min"], nearest=True, on="mouseover",
                                 clear="mouseout", empty=False)
    _lines = alt.Chart(alt.Data(values=_long)).mark_line(strokeWidth=2).encode(
        x=_x, y=_y, color=_color)
    _sel = alt.Chart(alt.Data(values=_wide)).mark_point(size=400).encode(
        x=_x, opacity=alt.value(0),
        tooltip=[alt.Tooltip("time_min:Q", title="Minute"),
                 alt.Tooltip("core:Q", format=".2f", title="Core °C"),
                 alt.Tooltip("skin:Q", format=".2f", title="Skin °C")]).add_params(_hover)
    _rule = alt.Chart(alt.Data(values=_wide)).mark_rule(color="#9ca3af", strokeWidth=1).encode(
        x=_x).transform_filter(_hover)
    _pts = alt.Chart(alt.Data(values=_long)).mark_point(
        filled=True, size=64, stroke="white", strokeWidth=2, opacity=1).encode(
        x=_x, y=_y, color=_color).transform_filter(_hover)
    _dots = alt.Chart(alt.Data(values=_end)).mark_point(
        filled=True, size=64, opacity=1).encode(x=_x, y=_y, color=_color)
    _labels = alt.Chart(alt.Data(values=_end)).mark_text(
        align="left", dx=8, fontSize=12, color="#1f2937").encode(x=_x, y="temp:Q", text="series:N")
    (_lines + _rule + _pts + _dots + _labels + _sel).properties(
        width="container", height=240, title="Core and skin temperature")
    return


@app.cell
def _(alt, rows):
    # Evaporation: needed vs the most this air allows vs what actually happens.
    # Legend, not end labels: the three lines converge when sweat is maxed out.
    # The ceiling is also dashed, so identity never rests on colour alone.
    _series = (("Evaporation needed", "Ereq"), ("Most evaporation possible", "ceiling"),
               ("Actual evaporation", "E"))
    _wide = [dict(time_min=r["time_min"], Ereq=r["Ereq"], ceiling=0.85 * r["Emax"], E=r["E"])
             for r in rows]
    _long = [dict(time_min=w["time_min"], series=name, W=w[k])
             for w in _wide for name, k in _series]
    _dom = [s for s, _ in _series]
    _color = alt.Color("series:N", title=None,
                       legend=alt.Legend(orient="bottom", symbolType="stroke", symbolStrokeWidth=3, columns=1),
                       scale=alt.Scale(domain=_dom, range=["#E64B35", "#00A087", "#3C5BA0"]))
    _dash = alt.StrokeDash("series:N", title=None,
                           legend=alt.Legend(orient="bottom", symbolType="stroke", columns=1),
                           scale=alt.Scale(domain=_dom, range=[[1, 0], [6, 4], [1, 0]]))
    _x = alt.X("time_min:Q", title="Time (min)")
    _y = alt.Y("W:Q", title="Heat (W)")
    _hover = alt.selection_point(fields=["time_min"], nearest=True, on="mouseover",
                                 clear="mouseout", empty=False)
    _lines = alt.Chart(alt.Data(values=_long)).mark_line(strokeWidth=2).encode(
        x=_x, y=_y, color=_color, strokeDash=_dash)
    _sel = alt.Chart(alt.Data(values=_wide)).mark_point(size=400).encode(
        x=_x, opacity=alt.value(0),
        tooltip=[alt.Tooltip("time_min:Q", title="Minute"),
                 alt.Tooltip("Ereq:Q", format=".0f", title="Needed (W)"),
                 alt.Tooltip("ceiling:Q", format=".0f", title="Most possible (W)"),
                 alt.Tooltip("E:Q", format=".0f", title="Actual (W)")]).add_params(_hover)
    _rule = alt.Chart(alt.Data(values=_wide)).mark_rule(color="#9ca3af", strokeWidth=1).encode(
        x=_x).transform_filter(_hover)
    _pts = alt.Chart(alt.Data(values=_long)).mark_point(
        filled=True, size=64, stroke="white", strokeWidth=2, opacity=1).encode(
        x=_x, y=_y, color=_color).transform_filter(_hover)
    (_lines + _rule + _pts + _sel).properties(
        width="container", height=240,
        title=alt.TitleParams("Can sweat keep up?",
                              subtitle="If needed tops most possible, heat is stored",
                              subtitleColor="#4b5563"))
    return


@app.cell
def _(alt, last):
    # Heat budget at the end of the bout: into the body (+) and out of it (-).
    _items = [
        ("Metabolism", last["H"]),
        ("Radiation + convection", -last["CR"]),
        ("Breathing", -last["resp"]),
        ("Sweat evaporation", -last["E"]),
        ("Stored (net)", last["S"]),
    ]
    _data = [dict(term=t, W=v,
                  kind="Stored" if t.startswith("Stored") else ("Into body" if v >= 0 else "Out of body"))
             for t, v in _items]
    _y = alt.Y("term:N", sort=[t for t, _ in _items], title=None)
    _bars = alt.Chart(alt.Data(values=_data)).mark_bar(cornerRadiusEnd=4, height=18).encode(
        x=alt.X("W:Q", title="Heat flow (W): + in, − out",
                axis=alt.Axis(tickCount=8),
                scale=alt.Scale(domain=[min(0, min(v for _, v in _items)) * 1.4 - 40,
                                        max(0, max(v for _, v in _items)) * 1.4 + 40],
                                nice=False)),
        y=_y,
        color=alt.Color("kind:N", title=None, legend=None,
                        scale=alt.Scale(domain=["Into body", "Out of body", "Stored"],
                                        range=["#E64B35", "#3C5BA0", "#00A087"])),
        tooltip=["term:N", alt.Tooltip("W:Q", format=".0f")])
    _zero = alt.Chart(alt.Data(values=[{"x": 0}])).mark_rule(color="#333").encode(x="x:Q")
    _base = alt.Chart(alt.Data(values=_data)).encode(
        x="W:Q", y=_y, text=alt.Text("W:Q", format="+.0f"))
    _text_pos = _base.transform_filter("datum.W >= 0").mark_text(
        align="left", dx=4, fontSize=11, color="#333")
    _text_neg = _base.transform_filter("datum.W < 0").mark_text(
        align="right", dx=-4, fontSize=11, color="#333")
    (_bars + _zero + _text_pos + _text_neg).properties(width="container", height=170,
                               title=f"Heat budget at {last['time_min']:.0f} min")
    return


@app.cell
def _(last, mo, rise_per_h, verdict):
    _ceiling = 0.85 * last["Emax"]
    _rise = rise_per_h
    if verdict == "Compensable":
        _verdict = ("**Compensable.** The body can get rid of all its heat (what it makes, plus any "
                    "gained from hot surroundings) by dry heat loss and sweat evaporation. Core temperature may still be rising in the first "
                    "half hour, but it levels off with time.")
    elif verdict == "At the limit":
        _verdict = ("**At the limit.** Evaporation is nearly maxed out. A little more heat, "
                    "humidity or work and body temperature will keep climbing.")
    else:
        _verdict = (f"**Uncompensable.** The air cannot take up enough sweat. Heat is being "
                    f"stored, so mean body temperature keeps rising, about {_rise:.1f} °C per hour "
                    f"at this point.")
    _warn = ""
    if last["t_core"] > 40.0:
        _warn = ("\n\n> The simulated core temperature is above 40 °C. Many people would slow "
                 "down or stop before this, although some athletes reach 40 °C or more without "
                 "harm, and the model's controllers are not validated here. Treat the curve as \"this cannot be sustained\", not a "
                 "prediction.")
    mo.md(f"""
    ### At {last['time_min']:.0f} minutes

    | | |
    |:---|---:|
    | Core temperature | {last['t_core']:.2f} °C |
    | Mean skin temperature | {last['t_skin']:.2f} °C |
    | Sweat rate | {last['m_sweat']:.0f} g/h per m² |
    | Evaporation needed | {last['Ereq']:.0f} W |
    | Most evaporation possible | {_ceiling:.0f} W |
    | Skin wettedness | {last['w']:.2f} (model ceiling 0.85) |
    | Heat stored | {last['S']:.0f} W |

    {_verdict}{_warn}
    """)
    return


@app.cell
def _(mo, rows):
    # Table view: every value the charts show, so nothing depends on hover or colour.
    _sel = [r for r in rows if int(r["time_min"]) % 10 == 0 or r is rows[-1]]
    _lines = ["| Minute | Core (°C) | Skin (°C) | Sweat (g/h per m²) | Needed (W) "
              "| Most possible (W) | Actual (W) | Stored (W) |",
              "|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for _r in _sel:
        _lines.append(f"| {_r['time_min']:.0f} | {_r['t_core']:.2f} | {_r['t_skin']:.2f} "
                      f"| {_r['m_sweat']:.0f} | {_r['Ereq']:.0f} | {0.85 * _r['Emax']:.0f} "
                      f"| {_r['E']:.0f} | {_r['S']:.0f} |")
    mo.accordion({"Show the numbers (every 10 minutes)": mo.md("\n".join(_lines))})
    return


@app.cell
def _(mo):
    _q = [
        ("1. Humidity, not heat alone",
         "Start at the default (40 °C, 40% humidity). **Predict:** if you raise humidity to "
         "70% without changing the temperature, what happens to 'most evaporation possible' "
         "and to core temperature?",
         "Humid air already holds a lot of water vapour, so the gradient that drives "
         "evaporation from the skin shrinks. The ceiling drops below what is needed, sweat "
         "drips instead of evaporating, wettedness pins at its ceiling and heat is stored."),
        ("2. As the air warms, evaporation takes over",
         "Set humidity to 30% and metabolic rate to 115. Move air temperature from 20 °C to "
         "45 °C and watch the heat budget. **Predict:** what happens to the 'Radiation + "
         "convection' bar once the air is hotter than the skin?",
         "Below skin temperature, the body loses dry heat to the air. Above it, the bar flips: "
         "the surroundings now add heat, and evaporation has to remove both metabolic heat "
         "and the heat gained from the environment."),
        ("3. The work rate decides",
         "Hold 31 °C and 50% humidity. **Predict:** is 31 °C dangerous? Compare a "
         "metabolic rate of 115 (walking) with 400 (slow jogging).",
         "The same air is easily compensable at walking pace and uncompensable at a slow jog, "
         "where core temperature keeps climbing. Heat production, not air temperature "
         "alone, sets how much evaporation is needed. (Hard cycling at 290 sits in between: "
         "compensable here, but with core near 38 °C.)"),
        ("4. Where does core temperature settle?",
         "At a compensable condition, core temperature rises and then levels off. "
         "**Predict:** does it settle at a higher value when you raise the metabolic rate?",
         "Yes. In this model, sweating and skin blood flow are driven by how far core and skin "
         "are above their set points, so a higher heat load needs a larger signal, and core "
         "temperature settles higher. This matches the classic finding that steady-state core "
         "temperature tracks the work rate over a wide range of environments."),
    ]
    mo.vstack([
        mo.md("## Predict, then move the slider"),
        mo.accordion({title: mo.md(f"{prompt}\n\n<details><summary>What happens and why"
                                   f"</summary>\n\n{answer}\n\n</details>")
                      for title, prompt, answer in _q}),
    ])
    return


@app.cell
def _(mo):
    mo.md(r"""
    ## What this model leaves out

    - **No dehydration, acclimatization, fitness, sex or age effects.** The controllers are the
      same for everyone; only the environment and work rate change.
    - **Clothing is fixed** at light exercise kit. This version of the model lets clothing slow
      dry heat exchange but not sweat evaporation, so adding clothing in the heat would wrongly
      look protective. In reality heavy or impermeable gear (for example football pads) blocks
      evaporation and raises heat strain.
    - **Warm conditions.** Built for heat stress; the cold-side responses are minimal.
    - **Not a diagnostic tool.** Heat stroke is recognised first by altered mental status,
      then confirmed by rectal temperature (above about 40 °C), and treated by cold-water
      immersion. Nothing on this page replaces that.

    ### Sources

    - Gagge AP, Stolwijk JAJ, Nishi Y (1971). An effective temperature scale based on a simple
      model of human physiological regulatory response. *ASHRAE Transactions* 77(1):247-262.
      No DOI; reprinted in *Mem Fac Eng Hokkaido Univ* 13(Suppl):21-36, 1972.
      [Open reprint](https://hdl.handle.net/2115/37901)
    - Gagge AP, Fobelets AP, Berglund LG (1986). A standard predictive index of human
      response to the thermal environment. *ASHRAE Transactions* 92(2B):709-731.
      No DOI. [Open scan (AIVC)](https://www.aivc.org/resource/standard-predictive-index-human-response-thermal-environment)
    - Gagge AP, Nishi Y (1977). Heat exchange between human skin surface and thermal
      environment. In: *Handbook of Physiology*, Section 9: Reactions to Environmental
      Agents. American Physiological Society, pp. 69-92.
      [doi:10.1002/cphy.cp090105](https://doi.org/10.1002/cphy.cp090105)
    - Cramer MN, Jay O (2016). Biophysical aspects of human thermoregulation during heat
      stress. *Autonomic Neuroscience* 196:3-13.
      [doi:10.1016/j.autneu.2016.03.001](https://doi.org/10.1016/j.autneu.2016.03.001)
    - Cramer MN, Jay O (2019). Partitional calorimetry. *Journal of Applied Physiology*
      126(2):267-277. [doi:10.1152/japplphysiol.00191.2018](https://doi.org/10.1152/japplphysiol.00191.2018)
    """)
    return


if __name__ == "__main__":
    app.run()
