
import pandas as pd
import numpy as np
import json

# Load datasets
empty = pd.read_csv("empty_room.csv")
movement = pd.read_csv("human_movement.csv")


def extract_features(df):
    features = []

    for value in df["data"].dropna():
        try:
            raw = np.array(json.loads(value), dtype=float)

            # Convert interleaved I/Q values into amplitudes
            i = raw[0::2]
            q = raw[1::2]
            amplitude = np.sqrt(i**2 + q**2)

            if len(amplitude) > 0:
                features.append(np.std(amplitude))

        except (ValueError, TypeError, json.JSONDecodeError):
            continue

    return np.array(features)


# Extract one feature per CSI packet
empty_features = extract_features(empty)
movement_features = extract_features(movement)

if len(empty_features) == 0 or len(movement_features) == 0:
    raise ValueError("No valid CSI features found.")

# Calculate baseline threshold
baseline_mean = np.mean(empty_features)
baseline_std = np.std(empty_features)

threshold = baseline_mean + 2 * baseline_std

print("Empty-room packets:", len(empty_features))
print("Movement packets:", len(movement_features))
print("Baseline mean:", baseline_mean)
print("Baseline standard deviation:", baseline_std)
print("Motion threshold:", threshold)

# Test existing datasets
empty_detected = np.mean(empty_features > threshold)
movement_detected = np.mean(movement_features > threshold)

print("\n--- MOTION DETECTION RESULTS ---")
print("Empty-room false detections:", round(empty_detected * 100, 2), "%")
print("Movement packets detected:", round(movement_detected * 100, 2), "%")
