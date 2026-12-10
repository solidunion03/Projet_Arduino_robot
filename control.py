import argparse
import csv
import time
from pathlib import Path

import serial
from pynput import keyboard

CSV_FILE = Path(__file__).with_name("mesures.csv")
SCAN_START_TIMEOUT = 3
SCAN_TIMEOUT = 420

# Liste 3 x N : data[0] = distances, data[1] = theta, data[2] = phi
data = [[], [], []]

def read_measure(line):
    try:
        distance, theta, phi = line.split(",")
        values = (float(distance), int(theta), int(phi))
    except ValueError:
        return                      # ligne incomplète, ignorée
    for row, value in zip(data, values):
        row.append(value)
    print(f"d = {values[0]} cm, theta = {values[1]}, phi = {values[2]}")


def choose_mode(prompt):
    while True:
        mode = input(prompt).strip()
        if mode in {"1", "2"}:
            return mode
        print("Enter 1 or 2.")


def run_auto_scan(arduino, listener):
    started = False
    completed = False
    arduino.write(b"a")
    deadline = time.monotonic() + SCAN_START_TIMEOUT
    try:
        while listener.running and time.monotonic() < deadline:
            line = arduino.readline().decode(errors="ignore").strip()
            if line == "SCAN_STARTED" and not started:
                started = True
                deadline = time.monotonic() + SCAN_TIMEOUT
            elif started and line == "SCAN_DONE":
                completed = True
                print("Auto scan complete.")
                return
            elif started and line:
                read_measure(line)

        if not listener.running:
            print("Auto scan cancelled.")
        elif started:
            print("Auto scan timed out.")
        else:
            print("Auto scan failed to start. Check that the updated one-motor sketch is uploaded.")
    except KeyboardInterrupt:
        print("Auto scan cancelled.")
    finally:
        if not completed:
            arduino.write(b"x")
            arduino.flush()


def main():
    parser = argparse.ArgumentParser(description="Control one or two Arduino servos.")
    parser.add_argument("--port", default="COM3", help="Arduino serial port (default: COM3)")
    args = parser.parse_args()

    two_motors = choose_mode("Select motor mode (1 for one motor, 2 for two motors): ") == "2"
    auto_scan = not two_motors and choose_mode("One motor (1 for manual, 2 for auto scan): ") == "2"
    control_keys = {"q", "d", "z", "s"} if two_motors else {"q", "d"}
    held = set()

    def on_press(key):
        char = getattr(key, "char", None)
        if char and char.lower() in control_keys:
            held.add(char.lower())

    def on_release(key):
        if key == keyboard.Key.esc:
            return False
        char = getattr(key, "char", None)
        if char:
            held.discard(char.lower())

    with serial.Serial(args.port, 115200, timeout=0.1) as arduino:
        time.sleep(2)
        arduino.reset_input_buffer()
        if auto_scan:
            print("Starting two slow 0–360° sweeps and back. Esc cancels and saves readings.")
            with keyboard.Listener(on_release=on_release) as listener:
                run_auto_scan(arduino, listener)
        else:
            print("Hold Q to decrease theta or D to increase it.")
            if two_motors:
                print("Hold S to decrease phi or Z to increase it.")
            print("Esc saves and quits.")
            with keyboard.Listener(on_press=on_press, on_release=on_release) as listener:
                while listener.running:
                    for char in list(held):
                        arduino.write(char.encode())
                    while arduino.in_waiting:
                        read_measure(arduino.readline().decode(errors="ignore").strip())
                    time.sleep(0.02)

    if not auto_scan or data[0]:
        print(f"N = {len(data[0])} mesures")
        with CSV_FILE.open("w", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(["distance_cm", "theta", "phi"])
            writer.writerows(zip(*data))
    else:
        print("No scan readings collected.")


if __name__ == "__main__":
    main()
