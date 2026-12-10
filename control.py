import csv
import time
import serial
from pynput import keyboard

PORT = "COM3"   # garde ton port
CONTROL_KEYS = {"d", "q", "z", "s"}
held = set()

# Liste 3 x N : data[0] = distances, data[1] = theta, data[2] = phi
data = [[], [], []]

def on_press(key):
    char = getattr(key, "char", None)
    if char and char.lower() in CONTROL_KEYS:
        held.add(char.lower())

def on_release(key):
    if key == keyboard.Key.esc:
        return False
    char = getattr(key, "char", None)
    if char:
        held.discard(char.lower())

def read_measure(line):
    try:
        distance, theta, phi = line.split(",")
        values = (float(distance), int(theta), int(phi))
    except ValueError:
        return                      # ligne incomplète, ignorée
    for row, value in zip(data, values):
        row.append(value)
    print(f"d = {values[0]} cm, theta = {values[1]}, phi = {values[2]}")

with serial.Serial(PORT, 115200, timeout=0.1) as arduino:
    time.sleep(2)
    arduino.reset_input_buffer()
    print("Ready. Hold D/Q or Z/S. Esc to quit.")
    with keyboard.Listener(on_press=on_press, on_release=on_release) as listener:
        while listener.running:
            for char in list(held):
                arduino.write(char.encode())
            while arduino.in_waiting:
                read_measure(arduino.readline().decode(errors="ignore").strip())
            time.sleep(0.02)

print(f"N = {len(data[0])} mesures")

with open("mesures.csv", "w", newline="") as file:
    writer = csv.writer(file)
    writer.writerow(["distance_cm", "theta", "phi"])
    writer.writerows(zip(*data))