
import sys
import csv
import json
import time
import threading
from collections import deque
from queue import Queue, Empty, Full

import numpy as np
import serial
import pyqtgraph as pg

from PyQt5.QtWidgets import (
    QApplication,
    QWidget,
    QVBoxLayout,
    QLabel
)
from PyQt5.QtCore import QTimer, Qt


# =====================================
# CONFIGURATION
# =====================================

PORT = "COM7"
BAUDRATE = 921600

WINDOW_SIZE = 5
HISTORY_SIZE = 150

BASELINE_FILE = "empty_room.csv"

SERIAL_TIMEOUT = 0.2
MAX_QUEUE_SIZE = 1000

RECONNECT_DELAY = 3


# =====================================
# CSI AMPLITUDE EXTRACTION
# =====================================

def get_amplitude(raw):

    values = np.asarray(raw, dtype=float)

    if len(values) < 2 or len(values) % 2 != 0:
        return None

    i_values = values[0::2]
    q_values = values[1::2]

    return np.sqrt(i_values ** 2 + q_values ** 2)


# =====================================
# LOAD EMPTY ROOM BASELINE
# =====================================

def load_baseline():

    packets = []

    with open(
        BASELINE_FILE,
        "r",
        newline="",
        encoding="utf-8"
    ) as file:

        reader = csv.DictReader(file)

        for row in reader:

            try:

                raw = json.loads(row["data"])
                amplitude = get_amplitude(raw)

                if amplitude is not None:
                    packets.append(amplitude)

            except (ValueError, TypeError, KeyError):
                continue

    if len(packets) < WINDOW_SIZE:
        raise ValueError(
            "Not enough valid empty-room CSI packets."
        )

    common_length = min(
        len(packet) for packet in packets
    )

    packets = np.array([
        packet[:common_length]
        for packet in packets
    ])

    scores = []

    for start in range(
        len(packets) - WINDOW_SIZE + 1
    ):

        window = packets[
            start:start + WINDOW_SIZE
        ]

        temporal_std = np.std(
            window,
            axis=0
        )

        scores.append(
            np.median(temporal_std)
        )

    scores = np.asarray(scores)

    baseline_mean = np.mean(scores)
    baseline_std = np.std(scores)

    threshold = baseline_mean + 2 * baseline_std

    print("\nBASELINE LOADED")
    print("Packets:", len(packets))
    print("Mean:", baseline_mean)
    print("Standard deviation:", baseline_std)
    print("Motion threshold:", threshold)

    return threshold


# =====================================
# PARSE SERIAL CSI LINE
# =====================================

def parse_csi_line(line):

    if not line.startswith("CSI_DATA"):
        return None

    try:

        # The CSI data JSON is the final CSV column.
        # Split only the first 24 commas so commas
        # inside the JSON array are preserved.

        parts = line.split(",", 24)

        if len(parts) != 25:
            return None

        expected_length = int(parts[22])

        data_text = parts[24].strip()

        # Remove CSV quotation marks around JSON.
        if (
            len(data_text) >= 2
            and data_text[0] == '"'
            and data_text[-1] == '"'
        ):
            data_text = data_text[1:-1]
            data_text = data_text.replace('""', '"')

        raw_csi = json.loads(data_text)

        if not isinstance(raw_csi, list):
            return None

        if len(raw_csi) != expected_length:
            return None

        amplitude = get_amplitude(raw_csi)

        return amplitude

    except (
        ValueError,
        TypeError,
        IndexError,
        json.JSONDecodeError
    ):
        return None


# =====================================
# BACKGROUND SERIAL READER
# =====================================

class SerialReader(threading.Thread):

    def __init__(self, port, baudrate, output_queue):

        super().__init__(daemon=True)

        self.port = port
        self.baudrate = baudrate
        self.output_queue = output_queue

        self.running = True
        self.packet_count = 0
        self.error_message = "Waiting for ESP32..."

    def run(self):

        while self.running:

            connection = None

            try:

                self.error_message = "Connecting to ESP32..."

                connection = serial.Serial(
                    port=self.port,
                    baudrate=self.baudrate,
                    timeout=SERIAL_TIMEOUT
                )

                print("ESP32 CONNECTED:", self.port)

                self.error_message = "Connected"

                while self.running:

                    raw_line = connection.readline()

                    if not raw_line:
                        continue

                    line = raw_line.decode(
                        "utf-8",
                        errors="replace"
                    ).strip()

                    amplitude = parse_csi_line(line)

                    if amplitude is None:
                        continue

                    self.packet_count += 1

                    # Avoid unlimited queue growth.
                    if self.output_queue.full():

                        try:
                            self.output_queue.get_nowait()

                        except Empty:
                            pass

                    try:

                        self.output_queue.put_nowait(
                            amplitude
                        )

                    except Full:
                        pass

            except serial.SerialException as error:

                self.error_message = (
                    f"Serial error: {error}"
                )

                print(self.error_message)

            except Exception as error:

                self.error_message = (
                    f"Reader error: {error}"
                )

                print(self.error_message)

            finally:

                if connection is not None:

                    try:
                        if connection.is_open:
                            connection.close()

                    except serial.SerialException:
                        pass

            if self.running:

                self.error_message = (
                    "Disconnected - reconnecting..."
                )

                print("Reconnecting in", RECONNECT_DELAY, "seconds")

                time.sleep(RECONNECT_DELAY)

        self.error_message = "Stopped"

    def stop(self):

        self.running = False


# =====================================
# LIVE MOTION DETECTOR
# =====================================

class LiveDetector(QWidget):

    def __init__(self):

        super().__init__()

        self.setWindowTitle(
            "ESP32 Wi-Fi CSI Motion Detector"
        )

        self.resize(1100, 750)

        self.threshold = load_baseline()

        self.packet_window = deque(
            maxlen=WINDOW_SIZE
        )

        self.score_history = deque(
            maxlen=HISTORY_SIZE
        )

        self.packet_count = 0
        self.current_score = None
        self.last_motion = False

        self.data_queue = Queue(
            maxsize=MAX_QUEUE_SIZE
        )

        # =================================
        # DASHBOARD DESIGN
        # =================================

        layout = QVBoxLayout()

        self.title = QLabel(
            "ESP32 WI-FI CSI MOTION DETECTOR"
        )

        self.title.setAlignment(Qt.AlignCenter)

        self.title.setStyleSheet(
            "font-size: 22px;"
            "font-weight: bold;"
            "padding: 12px;"
        )

        self.status = QLabel(
            "WAITING FOR CSI DATA..."
        )

        self.status.setAlignment(Qt.AlignCenter)

        self.status.setStyleSheet(
            "font-size: 26px;"
            "font-weight: bold;"
            "color: orange;"
            "padding: 15px;"
        )

        self.info = QLabel(
            f"Port: {PORT} | "
            f"Threshold: {self.threshold:.3f}"
        )

        self.connection_label = QLabel(
            "Connection: Starting..."
        )

        self.packet_label = QLabel(
            "CSI packets received: 0"
        )

        self.score_label = QLabel(
            "Motion score: --"
        )

        # =================================
        # GRAPH
        # =================================

        self.graph = pg.PlotWidget()

        self.graph.setBackground("#111827")

        self.graph.setTitle(
            "Live CSI Motion Score"
        )

        self.graph.setLabel(
            "left",
            "Motion score"
        )

        self.graph.setLabel(
            "bottom",
            "Recent packet windows"
        )

        self.graph.showGrid(
            x=True,
            y=True
        )

        self.graph.setClipToView(True)

        self.graph.setDownsampling(
            auto=True,
            mode="peak"
        )

        self.curve = self.graph.plot(
            pen=pg.mkPen(
                "#22C55E",
                width=2
            )
        )

        self.threshold_line = pg.InfiniteLine(
            pos=self.threshold,
            angle=0,
            pen=pg.mkPen(
                "#EF4444",
                width=2,
                style=Qt.DashLine
            )
        )

        self.graph.addItem(
            self.threshold_line
        )

        layout.addWidget(self.title)
        layout.addWidget(self.status)
        layout.addWidget(self.info)
        layout.addWidget(self.connection_label)
        layout.addWidget(self.packet_label)
        layout.addWidget(self.score_label)
        layout.addWidget(self.graph)

        self.setLayout(layout)

        # =================================
        # START SERIAL THREAD
        # =================================

        self.reader = SerialReader(
            PORT,
            BAUDRATE,
            self.data_queue
        )

        self.reader.start()

        # =================================
        # DASHBOARD REFRESH TIMER
        # =================================

        self.timer = QTimer(self)

        self.timer.timeout.connect(
            self.update_dashboard
        )

        self.timer.start(100)

    # =====================================
    # PROCESS ONE CSI PACKET
    # =====================================

    def process_packet(self, amplitude):

        self.packet_count += 1

        self.packet_window.append(
            amplitude
        )

        if len(self.packet_window) < WINDOW_SIZE:
            return

        common_length = min(
            len(packet)
            for packet in self.packet_window
        )

        window = np.array([
            packet[:common_length]
            for packet in self.packet_window
        ])

        temporal_std = np.std(
            window,
            axis=0
        )

        score = float(
            np.median(temporal_std)
        )

        self.current_score = score

        self.last_motion = (
            score > self.threshold
        )

        self.score_history.append(score)

    # =====================================
    # UPDATE DASHBOARD
    # =====================================

    def update_dashboard(self):

        updated = False

        # Process a limited number of packets
        # during each dashboard refresh.

        for _ in range(50):

            try:

                amplitude = self.data_queue.get_nowait()

            except Empty:
                break

            self.process_packet(amplitude)

            if len(self.packet_window) == WINDOW_SIZE:
                updated = True

        # Connection information
        self.connection_label.setText(
            "Connection: " + self.reader.error_message
        )

        if not updated:
            return

        # Update status
        if self.last_motion:

            self.status.setText(
                "MOTION DETECTED"
            )

            self.status.setStyleSheet(
                "font-size: 26px;"
                "font-weight: bold;"
                "color: #EF4444;"
                "padding: 15px;"
            )

        else:

            self.status.setText(
                "NO MOTION"
            )

            self.status.setStyleSheet(
                "font-size: 26px;"
                "font-weight: bold;"
                "color: #22C55E;"
                "padding: 15px;"
            )

        self.packet_label.setText(
            f"CSI packets received: {self.packet_count}"
        )

        self.score_label.setText(
            f"Motion score: {self.current_score:.3f}"
        )

        # Update graph once per refresh
        self.curve.setData(
            list(self.score_history)
        )

    # =====================================
    # CLOSE DASHBOARD
    # =====================================

    def closeEvent(self, event):

        self.timer.stop()

        self.reader.stop()

        if self.reader.is_alive():
            self.reader.join(timeout=1.0)

        event.accept()


# =====================================
# MAIN PROGRAM
# =====================================

if __name__ == "__main__":

    app = QApplication(sys.argv)

    try:

        window = LiveDetector()

        window.show()

        sys.exit(app.exec())

    except Exception as error:

        print("DASHBOARD ERROR:", error)

        sys.exit(1)
