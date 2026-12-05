
import pandas as pd
import numpy as np
import json

WINDOW_SIZE = 5

# Load datasets
empty = pd.read_csv("empty_room.csv")
movement = pd.read_csv("human_movement.csv")


def extract_amplitudes(df):
    packets = []

    for value in df["data"].dropna():
        try:
            raw = np.array(json.loads(value), dtype=float)

            if len(raw) < 2 or len(raw) % 2 != 0:
                continue

            # Interleaved I/Q values
            i_values = raw[0::2]
            q_values = raw[1::2]

            amplitude = np.sqrt(i_values**2 + q_values**2)
            packets.append(amplitude)

        except (ValueError, TypeError, json.JSONDecodeError):
            continue

    # Keep only packets with the same number of subcarriers
    if not packets:
        return np.empty((0, 0))

    common_length = min(len(packet) for packet in packets)

    return np.array([packet[:common_length] for packet in packets])


def rolling_features(amplitudes):
    scores = []

    if len(amplitudes) < WINDOW_SIZE:
        return np.array(scores)

    for start in range(len(amplitudes) - WINDOW_SIZE + 1):
        window = amplitudes[start:start + WINDOW_SIZE]

        # Temporal standard deviation for each subcarrier
        temporal_std = np.std(window, axis=0)

        # One score for this time window
        scores.append(np.median(temporal_std))

    return np.array(scores)


empty_amplitudes = extract_amplitudes(empty)
movement_amplitudes = extract_amplitudes(movement)

empty_scores = rolling_features(empty_amplitudes)
movement_scores = rolling_features(movement_amplitudes)

if len(empty_scores) < 2 or len(movement_scores) == 0:
    raise ValueError("Not enough valid CSI packets for rolling analysis.")

# Learn threshold from empty-room windows
baseline_mean = np.mean(empty_scores)
baseline_std = np.std(empty_scores)

threshold = baseline_mean + 2 * baseline_std

# Classify each window
empty_detections = empty_scores > threshold
movement_detections = movement_scores > threshold

print("\n--- MOTION DETECTION V2 ---")
print("Window size:", WINDOW_SIZE, "packets")

print("\nEmpty-room windows:", len(empty_scores))
print("Movement windows:", len(movement_scores))

print("\nBaseline mean:", baseline_mean)
print("Baseline standard deviation:", baseline_std)
print("Motion threshold:", threshold)

print("\n--- RESULTS ---")
print(
    "Empty-room false detection:",
    round(np.mean(empty_detections) * 100, 2), "%"
)

print(
    "Movement windows detected:",
    round(np.mean(movement_detections) * 100, 2), "%"
)
