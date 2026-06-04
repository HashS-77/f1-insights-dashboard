# 🏎️ F1 Cyber-Paddock: Telemetry Insights Engine

An interactive, premium Formula 1 analytics dashboard built using **Python**, **Streamlit**, and **FastF1**. This application acts as a clone of popular telemetry analysis tools like *TracingInsights*, allowing users to deep-dive into official FIA timing data from 2018 through the current season.

## 🚀 Features

* **Session Results & Classification:** Instantly retrieve official finishing orders, starting grids, and driver statuses directly from the FIA timing sheets.
* **Race Pace Distribution:** Visual box plots displaying lap-time consistency and tire degradation trends.
* **Head-to-Head Telemetry:** Synchronized, distance-aligned sub-second traces tracking Speed, Throttle, Brake application, and Gear selection. Includes a mathematical Time Delta line.
* **Track Dominance Map:** A 2D spatial rendering dividing the circuit into 25 micro-sectors to pinpoint exactly where a driver holds an advantage over their rival.
* **🧠 Beginner Mode Toggle:** Plain-English explanations dynamically overlaid onto advanced data streams to make telemetry accessible to newcomers.

## 📦 Installation & Setup

1. **Clone the Repository:**
```bash
   git clone [https://github.com/YOUR_USERNAME/f1-insights-dashboard.git](https://github.com/YOUR_USERNAME/f1-insights-dashboard.git)
   cd f1-insights-dashboard


2. **Install Dependencies**
```bash
    pip install -r requirements.txt

3. **Launch The Dashboard**
```bash
    python -m streamlit run app.py
                OR
    py -m streamlit run app.py