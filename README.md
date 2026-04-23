# Subsurface Intelligence Platform

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-App-green?logo=streamlit&logoColor=white)](https://share.streamlit.io/your-username/your-repo/main/app.py)

[![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://jack-subsurface-intelligence-platform.streamlit.app/)

**Subsurface Intelligence Platform** is an interactive dashboard for integrated subsurface analysis. It combines petrophysical, geomechanical, seismic, and crossplot analytics in a single environment. Developed by **Jakasura Leandro Tarigan**, the platform accelerates interpretation workflows and enhances decision-making for geoscientists and engineers.

---

![Front Page](assets/front_page.png)

---


## Features

- Well Log & Petrophysics
  - Multi-track interactive well log visualization
  - Shale volume (Vshale) calculations: Linear, Larionov, Clavier, Steiber
  - Porosity calculations: Density, Sonic (Wyllie), Neutron-Density, Effective
  - Water saturation methods: Archie, Simandoux, Dual Water, Waxman-Smits
  - Permeability methods: Timur, Coates, Coates-Dumanoir, Wyllie-Rose, SDR (NMR), Lucia
- Geomechanics
  - Dynamic and static elastic property analysis
  - UCS and rock strength estimation
  - Pore pressure prediction
  - Fracture gradient and stress profile visualization
- Crossplots & Advanced Analytics
  - Regression and trendline visualization (Linear, Polynomial)
  - ND & Pickett Plot template overlay for interpretation
  - Continuous & categorical coloring of crossplots
- Seismic & Well Context
  - Seismic inline, crossline, and time slice visualization
  - Well–seismic tie and attribute analysis
  - Well trajectory display and multi-zone comparison
- Export & Reporting
  - Export raw and calculated data to CSV or Excel
  - Interactive tables with filtering and column selection
- User Benefits
  - Integrates well, seismic, and geomechanics data in one platform
  - Accelerates interpretation workflows
  - Improves interpretation accuracy through interactive analysis
  - Reduces dependency on multiple standalone software tools

---

## Installation

1. Clone the repository:

```bash
git clone https://github.com/Jakasura/Subsurface-Intelligence-Platform.git
cd Subsurface-Intelligence-Platform
```

2. Create a virtual environment:

```bash
python -m venv venv
# Activate it:
# Linux/macOS
source venv/bin/activate
# Windows
venv\Scripts\activate
```

3. Install required Python packages:

```bash
pip install -r requirements.txt
```

## Usage

ℹ️ WELL INFO
  - Upload LAS files (version 2.0 or 3.0).
  - View metadata: Well Name, Company, Field, Location, Date.
  - List available curves in a table viewer.

📈 LOG DISPLAY
  - Configure multi-track display with selected curves.
  - Supports GR, NPHI, RHOB, DT, RT, PERM, etc.

🧪 PETROPHYSICS
  - Compute shale volume (Vshale) using multiple methods.
  - Compute porosity (density, sonic, neutron-density, effective).
  - Compute water saturation (Sw) using Archie, Simandoux, Indonesian, Dual Water, Waxman–Smits methods.
  - Compute permeability using Timur, Coates, Coates-Dumanoir, Wyllie-Rose, SDR (NMR), Morris-Biggs, Carman-Kozeny, Lucia methods.

📉 CROSSPLOT
  - Analyze relationships between curves (e.g., Porosity vs Permeability).
  - Enable regression/trendlines: Linear, Log-Log, Log-Linear, Power Law, Polynomial.
  - Support ND template overlays and trendline visualization.

📋 DATA TABLE
  - Interactive table viewer of LAS curves and calculated parameters.
  - Filter, sort, and select columns for display.

💾 EXPORT
  - Export processed data, calculations, and curves to CSV or Excel.

📡 TRAJECTORY
  - Visualize well trajectory in 3D.
  - Analyze depth-based filtering and multi-zone comparison.

🌊 SEISMIC
  - View inline, crossline, and time slices.
  - Well-seismic tie and attribute visualization.
  - Wavelet extraction and synthetic generation.
  - Geobody Extraction.
  - Spectral Decomposition.

🪨 GEOMECHANICS
  - Evaluate rock strength, stress profile, and pore pressure.
  - Mud window analysis and wellbore stability.

## Input Requirements

1. LAS well log files (versions 2.0 or 3.0).
2. Seismic cube volumes for seismic tab.
3. Well trajectory data for trajectory tab.
4. Derived subsurface properties as input where applicable.
5. Curve names should follow standard mnemonics for automatic calculations.

## Intended Users

1. Geophysicists
2. Petrophysicists
3. Geologists
4. Reservoir Engineers
5. Drilling & Geomechanics Engineers
6. Subsurface Data Scientists

## Deployment

The app can be deployed on Streamlit Cloud directly from the repository.
Repository can remain private while allowing public access to the Streamlit app using a deploy token.
Updates pushed to the main branch automatically redeploy the app.

## Disclaimer

This platform is intended for interpretation and analysis support. Final technical decisions remain the responsibility of qualified professionals.

## Feedback & Feature Requests

We value your feedback to improve the Petrophysics Dashboard. Please submit any bugs, feature requests, or general comments using this form:  

[Submit Feedback](https://docs.google.com/forms/d/e/1FAIpQLScftEfsplSFcVSAKZlW1-r34aHNuYhEujj-3Oqdtyt1IgOsYg/viewform?usp=dialog)


## Dashboard Version

v5.0.0 – Initial release with petrophysics, geomechanics, crossplots, and seismic analysis workflow.

## License & Usage

This platform is **for internal, non-commercial use only**.  
- Redistribution, resale, or commercial use is **not allowed** without prior written permission.  
- Modification of the source code for external use is **prohibited**.  
- The platform is provided **"as is"**; the developer is not responsible for any errors or decisions made based on the software.  

For licensing inquiries or commercial use permissions, contact: **Jakasura Leandro Tarigan – jakasura.tarigan@gmail.com**
