# Heat Balance Explorer

![Core and skin temperature responding to air temperature, humidity and work rate](assets/hero.png)

An interactive teaching notebook for the body's heat balance in the heat. Move the air
temperature, humidity, work rate and duration, and watch a simulated person's core and skin
temperature, sweating and heat budget respond, with a verdict on whether the heat load can be
sustained.

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Built for an undergraduate exercise physiology course. It runs entirely in the browser
(marimo + Pyodide), so students need nothing installed.

## Run it

In a browser: build the bundle (below) and serve `dist/wasm/` with any static server. Locally, with [uv](https://docs.astral.sh/uv/):

```bash
uv run --with marimo --with "altair>=5" marimo run notebook/heat_balance.py
```

## What it shows

- **Core and skin temperature** over the bout.
- **Can sweat keep up?** Evaporation needed, the most evaporation the air allows, and the
  evaporation that actually happens. When "needed" rises above "most possible", heat is stored.
- **Heat budget** at the end of the bout: metabolism in; radiation and convection, breathing
  and sweat evaporation out; the remainder stored.
- **A verdict**: compensable, at the limit, or uncompensable, and a warning above 40 °C core.
- **Predict-then-check prompts** on humidity, rising air temperature, work rate and where core
  temperature settles.

## The model

A Gagge two-node model (Gagge, Stolwijk & Nishi 1971; Gagge, Fobelets & Berglund 1986): the body
is a core and a skin layer; skin blood flow and sweating rise as core and skin warm past their
set points; heat leaves by radiation, convection, breathing and evaporation of sweat. The
notebook carries its own copy of the model (standard library only), integrated with RK4.

Fixed inputs: a 70 kg, 1.75 m person in light running kit (0.15 clo), radiant temperature equal
to air temperature, air speed 1 m/s.

### Limits

- No dehydration, acclimatization, fitness, sex or age effects.
- Clothing is fixed: this version lets clothing slow dry heat exchange but not sweat
  evaporation, so it is not offered as a control.
- Built for warm conditions; cold-side responses are minimal.
- Skin wettedness is capped at 0.85, the ISO 7933 convention for people who are not heat
  acclimatized; measured values range from about 0.72 to 0.95.
- Not a diagnostic tool. Exertional heat stroke is recognised by altered mental status,
  confirmed by rectal temperature, and treated by cold-water immersion.

## Tests

```bash
uv run --with marimo --with "altair>=5" --with pytest pytest -q
```

## Build the browser bundle

```bash
scripts/build_wasm.sh   # -> dist/heat-balance-wasm.tar.gz (index.html + assets/ at the root)
```

## Sources

- Gagge AP, Stolwijk JAJ, Nishi Y (1971). An effective temperature scale based on a simple
  model of human physiological regulatory response. *ASHRAE Transactions* 77(1):247-262. No DOI;
  reprinted in *Mem Fac Eng Hokkaido Univ* 13(Suppl):21-36, 1972.
  [Open reprint](https://hdl.handle.net/2115/37901)
- Gagge AP, Fobelets AP, Berglund LG (1986). A standard predictive index of human response to
  the thermal environment. *ASHRAE Transactions* 92(2B):709-731. No DOI.
  [Open scan (AIVC)](https://www.aivc.org/resource/standard-predictive-index-human-response-thermal-environment)
- Gagge AP, Nishi Y (1977). Heat exchange between human skin surface and thermal environment.
  In: *Handbook of Physiology*, Section 9: Reactions to Environmental Agents. American
  Physiological Society, pp. 69-92. [doi:10.1002/cphy.cp090105](https://doi.org/10.1002/cphy.cp090105)
- Cramer MN, Jay O (2016). Biophysical aspects of human thermoregulation during heat stress.
  *Autonomic Neuroscience* 196:3-13. [doi:10.1016/j.autneu.2016.03.001](https://doi.org/10.1016/j.autneu.2016.03.001)
- Cramer MN, Jay O (2019). Partitional calorimetry. *Journal of Applied Physiology*
  126(2):267-277. [doi:10.1152/japplphysiol.00191.2018](https://doi.org/10.1152/japplphysiol.00191.2018)

## Cite

See [CITATION.cff](CITATION.cff), or use the "Cite this repository" button on GitHub.

## License

MIT. See [LICENSE](LICENSE).
