# ThermoGuard AI
## Smart Industrial Environmental Monitoring & AI-Based Anomaly Detection

[![Python Version](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![Framework](https://img.shields.io/badge/framework-Flask%203.1-black.svg)](https://flask.palletsprojects.com/)
[![Database](https://img.shields.io/badge/database-SQLite3%20WAL-lightgrey.svg)](https://www.sqlite.org/)
[![Machine Learning](https://img.shields.io/badge/AI-Isolation%20Forest-green.svg)](https://scikit-learn.org/)
[![Frontend](https://img.shields.io/badge/UI-Modern%20SCADA%20Dark-cyan.svg)](#)
[![Cloud Ready](https://img.shields.io/badge/Cloud-Docker%20%7C%20Render%20%7C%20Procfile-purple.svg)](#)

---

## 1. Project Overview & Problem Statement

Industrial electrical cabinets house critical switchgear, motor drives, transformers, and electronic control systems. Adverse microclimatic conditions inside these enclosures—such as excessive thermal accumulation, ventilation fan blockage, dust accumulation, or moisture ingress from compromised seals—accelerate component degradation and cause critical hardware downtime.

**ThermoGuard AI** is a complete, real-world Hybrid IoT and unsupervised machine learning platform designed to monitor temperature and relative humidity inside electrical enclosures:
1. **Telemetry Ingestion:** Receives environmental telemetry from physical **ESP32** nodes or an in-process **Simulation Engine**.
2. **AI Anomaly Detection:** Evaluates incoming observations in real time using an unsupervised **Isolation Forest** model with engineered rolling & differential features.
3. **Smart Tiered Alarms:** Dispatches tiered alarms (**WARNING** and **CRITICAL**) based on physical safety bounds and multivariate anomaly scores.
4. **Streamlined Web Dashboard:** Clean, modern, dark navy/black UI with 4 focused views: **Dashboard**, **History**, **Alerts**, and **Settings**.
5. **Hybrid IoT + Cloud Architecture:** Designed to run locally on your LAN during prototyping or deployed to the cloud (Docker / Render / Railway) so your personal computer can stay powered off.

> [!IMPORTANT]
> **Industrial Scope:** ThermoGuard AI monitors and detects *environmental anomalies* (thermal spikes, humidity surges, unusual rate-of-change). It does **not** diagnose internal electrical faults (e.g., arc flash, short circuit) nor replace certified industrial safety disconnect relays.

---

## 2. System Architecture

```text
       +-----------------------+              +---------------------------+
       |   ESP32 Physical Node |              |    Simulation Engine      |
       |  DHT11 Sensor (GPIO 4)|              |    (5 Scenarios Engine)   |
       +-----------+-----------+              +-------------+-------------+
                   |                                        |
       Wi-Fi / HTTP POST                            In-Process / HTTP POST
                   |                                        |
                   +-------------------+--------------------+
                                       |
                                       v
                    +------------------------------------+
                    |       ThermoGuard AI Engine        |
                    |     (backend/app.py - Port 5000)   |
                    +------------------+-----------------+
                                       |
                +----------------------+----------------------+
                |                                             |
                v                                             v
  +---------------------------+                 +---------------------------+
  |    SQLite Relational DB   |                 |     AI / ML Pipeline      |
  |  - readings (WAL mode)    |                 |  - Feature Engineering    |
  |  - alerts (unresolved/ack)|                 |  - Isolation Forest Model |
  |  - system_events          |                 |  - Anomaly Score Meter    |
  +---------------------------+                 +---------------------------+
                ^                                             |
                |                                             |
                +----------------------+----------------------+
                                       |
                                       v
                    +------------------------------------+
                    |     Streamlined SCADA Dashboard    |
                    |     (Chart.js, HTML5, CSS3, JS)    |
                    |   - Dashboard (Status, KPIs, Chart)|
                    |   - History (Logs & CSV Export)    |
                    |   - Alerts (SCADA Alarm Desk)      |
                    |   - Settings (Hardware & Pinout)   |
                    +------------------------------------+
```

---

## 3. Technology Stack

- **Microcontroller Firmware:** ESP32 (C++/Arduino Core), `WiFi.h`, `HTTPClient.h`, `WiFiClientSecure.h`, `DHT.h`.
- **Backend Service:** Python 3, Flask 3.1, Flask-CORS, Gunicorn WSGI.
- **Database Engine:** SQLite3 with Write-Ahead Logging (`WAL`) mode and automatic schema migrations.
- **Machine Learning Engine:** Scikit-Learn (Isolation Forest), Pandas, NumPy, Joblib.
- **Frontend Dashboard:** HTML5, CSS3 (Modern SCADA Dark Navy `#080C14` / `#111A2E`), JavaScript (ES6+), Chart.js 4.4, Lucide Icons.
- **Cloud Packaging:** Docker container (`Dockerfile`), `Procfile`, and `render.yaml` blueprint.

---

## 4. Hardware Wiring & ESP32 Configuration

The physical telemetry node uses an **ESP32 DevKit V1** and a **DHT11** sensor connected to **GPIO 4** (configured in [`esp32/cabinet_sensor.ino`](esp32/cabinet_sensor.ino)).

### 4.1 Physical Hardware Pinout Table

| DHT11 Pin | Description | ESP32 Pin Connection | Voltage |
| :--- | :--- | :--- | :--- |
| **VCC (+)** | Power Supply | **3V3** (3.3V Output) | 3.3V DC |
| **DATA (OUT)**| Single-Bus Serial Data | **GPIO 4** | 3.3V Logic |
| **GND (-)** | Ground Reference | **GND** | 0V |

*Note: If using a bare 4-pin DHT11 without a built-in module PCB, place a 10kΩ pull-up resistor between VCC (3.3V) and DATA (GPIO 4).*

### 4.2 ESP32 Firmware Configuration

1. Open [`esp32/cabinet_sensor.ino`](esp32/cabinet_sensor.ino) in Arduino IDE or VS Code (PlatformIO).
2. Configure your Wi-Fi credentials (`WIFI_SSID` and `WIFI_PASSWORD`).
3. Set your target backend endpoint:
   - **Local LAN Prototyping:**
     ```cpp
     const bool USE_CLOUD_ENDPOINT = false;
     const char* LOCAL_SERVER_IP = "192.168.1.100"; // Your PC's LAN IP
     const int LOCAL_SERVER_PORT = 5000;
     ```
   - **Cloud Deployment (Render / Railway):**
     ```cpp
     const bool USE_CLOUD_ENDPOINT = true;
     const char* CLOUD_SERVER_URL = "https://your-thermoguard-ai.onrender.com/api/readings";
     ```
4. Flash the ESP32. Telemetry will automatically stream every 3 seconds to the dashboard.

---

## 5. Machine Learning Pipeline & Feature Engineering

### 5.1 Why Isolation Forest?
Traditional threshold alarms fire only when an absolute ceiling is breached (e.g. $T > 52^\circ\text{C}$). However, early equipment failure or filter blockage manifests as **unusual dynamic trajectories** (e.g. sharp thermal rise during cold ambient periods or anomalous humidity rates of change).

Isolation Forest isolates unusual multidimensional points using recursive random decision cuts. Outliers require significantly fewer splits to separate from nominal operational clusters.

### 5.2 Feature Space (6 Dimensions)
1. `temperature`: Instantaneous calibrated temperature ($^\circ\text{C}$).
2. `humidity`: Instantaneous calibrated relative humidity ($\%$).
3. `delta_temperature`: Instantaneous 1st-order gradient $\Delta T = T_t - T_{t-1}$.
4. `delta_humidity`: Instantaneous moisture gradient $\Delta H = H_t - H_{t-1}$.
5. `rolling_temp_avg`: 5-point moving thermal baseline average.
6. `rolling_hum_avg`: 5-point moving moisture baseline average.

---

## 6. Dashboard Interface (4 Simple Views)

ThermoGuard AI features a streamlined, dark navy/black UI designed for industrial reliability:

1. **Dashboard:**
   - Real-time System ONLINE/OFFLINE status beacon with live heartbeat.
   - 4 KPI metric cards: System Connectivity, Current Temperature, Current Humidity, AI Anomaly Assessment.
   - Combined historical telemetry chart with industrial threshold guide lines (38°C warning, 52°C critical).
   - Recent Alerts list with 1-click Acknowledge button.
   - Environmental simulation scenario controls.
2. **History:**
   - Full telemetry log with pagination and source filter (Hardware vs Simulation vs Anomalies).
   - 1-click **Export CSV** button calling `/api/export/csv`.
3. **Alerts:**
   - SCADA Alarm Desk with severity filters (All, Unresolved, Critical, Warning).
   - Instant alarm acknowledgment with recorded resolution audits.
4. **Settings:**
   - Physical hardware ESP32 setup and pinout wiring reference.
   - Hybrid Cloud architecture status.
   - Isolation Forest hyper-parameter diagnostics.

---

## 7. Quickstart Installation & Local Execution

### 7.1 Clone and Environment Setup
```bash
# Navigate to project directory
cd ThermoGuard-AI

# Verify Python environment
python tests/test_environment.py
```

### 7.2 Training the AI Model
```bash
# Generate synthetic dataset
python ai/generate_dataset.py

# Train and serialize the Isolation Forest model
python ai/train_model.py

# Run evaluation suite
python ai/evaluate_model.py
```

### 7.3 Starting the Backend & Dashboard
```bash
python backend/app.py
```
Open your browser and navigate to:
**`http://127.0.0.1:5000`**

---

## 8. REST API Reference

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Health check & SQLite database connectivity |
| `GET` | `/api/status` | System state: hardware status, active mode, AI, KPIs |
| `POST`| `/api/readings` | Ingests sensor reading (`{"temperature": X, "humidity": Y, "source": "HARDWARE"}` or `{"encrypted_payload": "enc:v1:..."}`) |
| `GET` | `/api/readings` | Retrieves historical readings (supports `limit`, `offset`, `source`, `anomalies_only`) |
| `GET` | `/api/readings/latest` | Retrieves the most recent single sensor observation |
| `GET` | `/api/alerts` | Lists SCADA alarms (supports `severity` and `status` filters) |
| `POST`| `/api/alerts/<id>/acknowledge` | Acknowledges an active unresolved alert |
| `POST`| `/api/alerts/acknowledge-all` | Bulk acknowledges all active unresolved alerts |
| `GET` | `/api/analytics` | Statistical distributions (min/max/avg, anomaly frequency) |
| `GET` | `/api/ai/status` | ML model architecture, features, and training metadata |
| `POST`| `/api/ai/train` | Triggers on-demand Isolation Forest retraining |
| `GET` | `/api/export/csv` | Streams full telemetry history as downloadable CSV |

---

## 9. Anomaly & Alert Trigger Specification

For the full breakdown of how humidity, temperature, and dynamic rate-of-change trigger early AI warnings and critical safety interlocks, see:
- 📖 **[`docs/ANOMALY_TRIGGERS.md`](docs/ANOMALY_TRIGGERS.md)** — Complete step-by-step matrix, dynamic gradients ($\Delta T, \Delta H$), alert thresholds, and hardware testing instructions.

---

## 10. Data Encryption & Security (AES-256-GCM)

ThermoGuard AI protects sensitive operational data both **at rest** and **in transit** using **AES-256-GCM** (Authenticated Encryption with Associated Data via [`backend/crypto.py`](backend/crypto.py)):

- **What Is Encrypted:**
  - **At Rest (SQLite):** `alerts.message` (diagnostic messages & anomaly explanations) and `system_events.description` (operator & system audit logs) are encrypted before storage and transparently decrypted when queried. Numeric telemetry (`readings.temperature`, `readings.humidity`) remains indexed in SQLite to preserve fast SQL aggregations (`MIN`, `MAX`, `AVG`).
  - **In Transit (`POST /api/readings`):** Accepts optional AES-256-GCM encrypted payloads (`{"encrypted_payload": "enc:v1:..."}`) for secure LAN HTTP ingestion, while remaining backward-compatible with standard JSON payloads.
- **Cryptographic Details:**
  - **Cipher:** `AES-256-GCM` with a 256-bit key derived via `SHA-256` from `THERMOGUARD_ENCRYPTION_KEY` (falling back to `SECRET_KEY` or a local dev default if unset).
  - **Nonce & Integrity:** Random 96-bit (`12`-byte) nonce per encryption + 128-bit GCM authentication tag to detect tampering or wrong-key decryption.
  - **Envelope Format:** `enc:v1:<urlsafe_base64(nonce + ciphertext + tag)>` (legacy unencrypted rows are passed through untouched).
- **Production Configuration:**
  Set a strong passphrase in `.env` or your cloud environment variables:
  ```env
  THERMOGUARD_ENCRYPTION_KEY=your-strong-aes256-passphrase-here
  ```

---

## 11. Automated Test Suite

ThermoGuard AI includes an automated unit and integration test suite:

```bash
python -m unittest discover tests
```

- [`tests/test_environment.py`](tests/test_environment.py): Library imports, Scikit-learn instantiation, SQLite engine.
- [`tests/test_database.py`](tests/test_database.py): Schema initialization, reading insertion, deduplication window, alert lifecycle.
- [`tests/test_api.py`](tests/test_api.py): REST endpoint contracts, payload validation, status codes, CSV export.
- [`tests/test_ai.py`](tests/test_ai.py): Model serialization, feature engineering, normal prediction, anomaly sensitivity.
- [`tests/test_frontend.py`](tests/test_frontend.py): Web server asset delivery, 4 streamlined SPA views, CSS/JS bundling.
- [`tests/test_crypto.py`](tests/test_crypto.py): AES-256-GCM encryption/decryption, tamper detection, SQLite at-rest encryption, and encrypted API ingestion.

## 📜 License
MIT License. Created by [Youssef Majbri](https://github.com/YoussefM-AI).
