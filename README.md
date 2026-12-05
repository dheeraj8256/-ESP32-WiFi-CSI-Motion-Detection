# ESP32 Wi-Fi CSI Human Motion Detection

An experimental Wi-Fi Channel State Information (CSI) based human motion detection system using an ESP32-WROOM-32, a 2.4 GHz Wi-Fi router and Python.

The project captures CSI measurements from Wi-Fi packets, extracts signal features and analyzes changes in the wireless channel to identify possible human movement.

## Project Overview

Traditional motion detection systems often rely on cameras, PIR sensors or dedicated radar hardware. This project explores Wi-Fi Channel State Information (CSI) as an alternative source of environmental sensing.

The ESP32 receives CSI information from router communication. Python processes the incoming data, calculates signal features and displays a live motion score.

**Current status:** Working experimental prototype. Detection accuracy requires further calibration and testing.

## Features

- Wi-Fi CSI collection using ESP32
- Real-time CSI visualization
- Serial data acquisition using Python
- CSV-based data recording
- Empty-room baseline analysis
- CSI amplitude extraction
- Statistical feature calculation
- Rolling-window motion detection
- Live dashboard with motion status
- Background serial reader and reconnection attempts

## System Architecture

```mermaid
flowchart TD
    A["2.4 GHz Wi-Fi Router"] -->|"Wi-Fi packets / replies"| B["ESP32-WROOM-32"]
    B -->|"CSI measurements"| C["USB Serial Connection"]
    C --> D["Python CSI Reader"]
    D --> E["CSI Data Parsing"]
    E --> F["Amplitude Extraction"]
    F --> G["Rolling Window Analysis"]
    G --> H["Threshold Comparison"]
    H --> I["Live Motion Dashboard"]
    E --> J["CSV Data Recording"]
    J --> K["Offline Analysis"]
    K --> L["Version 1 and Version 2"]
```

## Hardware Requirements

| Component | Purpose |
|---|---|
| ESP32-WROOM-32 | CSI receiver |
| 2.4 GHz Wi-Fi router | Wireless packet source |
| USB data cable | Power, programming and serial communication |
| Windows laptop/PC | Firmware development and Python processing |

### Hardware Setup

1. Connect the ESP32-WROOM-32 to the computer using a USB data cable.
2. Keep the Wi-Fi router and ESP32 stationary during each experiment.
3. Connect the ESP32 to the router's 2.4 GHz Wi-Fi network.
4. Keep the test area clear for the empty-room baseline.
5. Introduce human movement for the movement experiment.

**Connection note:** The current prototype uses USB serial communication. No external sensor wiring is required for this setup.

## Software Requirements

- Windows 11
- ESP-IDF v5.5.6 (tested setup)
- Python 3.11
- Visual Studio Code
- Git

### Python Dependencies

Install the required packages:

```bash
pip install -r requirements.txt
```

The project uses:

- NumPy
- Pandas
- PySerial
- PyQt5
- PyQtGraph

## ESP-IDF Firmware Setup

The firmware is based on Espressif's official ESP-CSI project.

**Official source:** https://github.com/espressif/esp-csi

**Router receiver example:** https://github.com/espressif/esp-csi/tree/master/examples/get-started/csi_recv_router

### 1. Clone the Espressif repository

```bash
git clone https://github.com/espressif/esp-csi.git
```

### 2. Open the router receiver example

```bash
cd esp-csi/examples/get-started/csi_recv_router
```

### 3. Select the ESP32 target

```bash
idf.py set-target esp32
```

### 4. Configure Wi-Fi

```bash
idf.py menuconfig
```

Open the Example Connection Configuration section and enter your own Wi-Fi SSID and password locally.

Do not commit your Wi-Fi credentials or private configuration files.

### 5. Build the firmware

```bash
idf.py build
```

### 6. Flash the ESP32

Replace `COM7` with your actual ESP32 serial port if it differs.

```bash
idf.py -p COM7 flash
```

### 7. Monitor CSI output

```bash
idf.py -p COM7 monitor
```

You should see serial output containing `CSI_DATA` records.

Press `Ctrl + ]` to exit the serial monitor before opening another Python application that uses the same serial port.

## Python Implementation

The Python implementation contains three stages of analysis.

### Version 1 — Basic Statistical Motion Detection

File: `tools/csi_analysis.py`

This version:

1. Loads the empty-room and human-movement CSV datasets.
2. Extracts CSI amplitude values.
3. Calculates statistical features.
4. Establishes a threshold using empty-room measurements.
5. Classifies samples above the threshold as possible movement.

Experimental result from the initial recordings:

| Metric | Result |
|---|---:|
| Empty-room packets | 67 |
| Movement packets | 22 |
| Empty-room false detections | 1.49% |
| Movement packets detected | 9.09% |

### Version 2 — Rolling-Window Motion Detection

File: `tools/csi_analysis_v2.py`

Version 2 analyzes temporal fluctuations across five consecutive CSI packets.

The processing steps are:

1. Extract CSI amplitudes from incoming records.
2. Group consecutive packets into five-packet windows.
3. Calculate temporal standard deviation for each subcarrier.
4. Calculate the median temporal standard deviation as the window score.
5. Compare the score with the empty-room threshold.

Threshold calculation:

```text
Threshold = Baseline Mean + 2 × Baseline Standard Deviation
```

Initial experimental result:

| Metric | Result |
|---|---:|
| Window size | 5 packets |
| Empty-room windows | 63 |
| Movement windows | 18 |
| Empty-room false detections | 3.17% |
| Movement windows detected | 55.56% |

These results suggest that temporal analysis improved detection compared with Version 1. However, the dataset is small and the overlapping windows are not independent test samples.

### Version 3 — Live Motion Detection Dashboard

File: `tools/csi_live_detector.py`

The live detector combines serial data collection, rolling-window analysis and a graphical interface.

Main functionality:

- Background serial-reading thread
- CSI packet parsing
- Five-packet rolling window
- Empty-room baseline threshold
- Live motion score graph
- `NO MOTION` and `MOTION DETECTED` status
- Packet counter
- Serial reconnection attempts
- Bounded packet queue to reduce memory growth

The current dashboard uses the experimental empty-room baseline. Its threshold and classification behaviour require further calibration.

## Running the Python Application

### 1. Connect the ESP32

Ensure the ESP32 firmware is flashed and producing CSI data.

### 2. Close other serial applications

Close ESP-IDF Monitor or any other program using the ESP32 COM port.

### 3. Open the tools directory

```bash
cd tools
```

### 4. Start the live dashboard

```bash
python csi_live_detector.py
```

Make sure the COM port configured in the Python script matches your device.

### Baseline Requirement

The live detector currently reads `empty_room.csv` to calculate its baseline threshold.

The original experimental datasets are not included in this public repository. Collect a new empty-room recording locally using the CSI recording tool, or provide a sanitized compatible baseline CSV.

Do not upload raw recordings containing identifiable network information.

## Experiments

### Experiment A — Empty Room

**Objective:** Observe CSI fluctuations when there is no intentional human movement.

Procedure:

1. Keep the router and ESP32 stationary.
2. Keep the test area empty.
3. Record CSI packets for a fixed duration.
4. Save the measurements for baseline analysis.

### Experiment B — Human Movement

**Objective:** Observe changes in CSI measurements during human movement.

Procedure:

1. Keep the router and ESP32 in the same positions as Experiment A.
2. Introduce human movement in the signal environment.
3. Record CSI packets.
4. Analyze the measurements using the Python scripts.
5. Compare the movement results with the empty-room baseline.

### Experimental Limitations

- Initial recordings contain relatively few packets.
- Router placement and surrounding interference can affect CSI measurements.
- Detection thresholds may need recalibration for different environments.
- More repeated experiments are required.
- The current system has not been validated for multiple-person detection or security applications.

## Project Screenshots

Add your own screenshots to the `screenshots/` directory using these filenames:

### Live Motion Detection Dashboard

![Live dashboard](screenshots/live-dashboard.png)

### CSI Signal Visualization

![CSI visualization](screenshots/csi-visualization.png)

### Python Analysis Results

![Analysis results](screenshots/analysis-results.png)

## Future Improvements

- Improve detection accuracy
- Reduce false positives and false negatives
- Collect larger and more balanced datasets
- Add motion-event history and timestamps
- Support wireless data streaming without USB
- Test different router and ESP32 placements
- Investigate machine-learning-based classification
- Explore human presence and multiple-person detection

## Disclaimer

This is an experimental academic project intended for learning and research. Its current motion-detection performance is preliminary and is not suitable for safety-critical or security-critical applications.

## Acknowledgements

- [Espressif Systems — ESP-CSI](https://github.com/espressif/esp-csi)
- [ESP-IDF Documentation](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/)

## License

The Python project documentation and original scripts can be licensed separately from the Espressif firmware. Review the Espressif ESP-CSI repository's license before redistributing its firmware or source code.
