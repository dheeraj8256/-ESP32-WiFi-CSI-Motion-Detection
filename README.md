
# ESP32 Wi-Fi CSI Human Motion Detection

A Wi-Fi Channel State Information (CSI) based human motion detection project using ESP32 and Python.

## Project Overview

This project uses Wi-Fi CSI signals captured by an ESP32 to analyze changes in wireless signal patterns and identify possible human movement.

The collected CSI data is processed using Python, NumPy and statistical techniques.

## Features

- Wi-Fi CSI data collection using ESP32
- Real-time CSI data visualization
- CSV-based data recording
- Empty-room and human-movement analysis
- Statistical feature extraction
- Rolling-window motion detection
- Live motion detection dashboard
- Serial communication using PySerial

## Hardware Requirements

- ESP32-WROOM-32
- Wi-Fi router supporting 2.4 GHz
- USB cable
- Windows PC or laptop

## Software Requirements

- Python 3
- ESP-IDF
- Visual Studio Code
- NumPy
- Pandas
- PySerial
- PyQt5
- PyQtGraph

## Project Structure

```text
ESP32-WiFi-CSI-Motion-Detection/
│
├── README.md
├── requirements.txt
├── .gitignore
│
└── tools/
    ├── csi_data_read_parse.py
    ├── csi_analysis.py
    ├── csi_analysis_v2.py
    ├── csi_live_detector.py
    └── csi_viewer.html
```

## Installation

Clone the repository:

```bash
git clone https://github.com/dheeraj8256/-ESP32-WiFi-CSI-Motion-Detection.git
```

Install Python dependencies:

```bash
pip install -r requirements.txt
```

## Running the Project

Connect your ESP32 to the computer.

Configure and flash the ESP32 CSI receiver firmware using ESP-IDF.

Run the live motion detection dashboard:

```bash
cd tools
python csi_live_detector.py
```

Make sure the COM port in the Python script matches your ESP32 port.

## Motion Detection Approach

The project uses CSI amplitude measurements to calculate temporal standard deviation across consecutive packets.

A baseline is calculated from empty-room CSI recordings.

The motion threshold is:

```text
Threshold = Baseline Mean + 2 × Baseline Standard Deviation
```

The live detector compares the rolling CSI score against this threshold.

## Current Status

- CSI data collection: Working
- CSV recording: Working
- Statistical analysis: Implemented
- Rolling-window detection: Implemented
- Live dashboard: Working
- Detection accuracy: Experimental; further calibration required

## Future Improvements

- Improve motion detection accuracy
- Reduce false detections
- Add motion event history
- Enable wireless data streaming
- Explore multi-person detection

## Disclaimer

This is an experimental academic project. Motion detection results are preliminary and are not intended for security-critical applications.
