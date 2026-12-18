"""Groupe L7 · Pilotage au clavier et acquisition série des deux montages."""
import argparse
import csv
import math
import time
from pathlib import Path

import serial
from pynput import keyboard

CSV_FILE = Path(__file__).with_name("mesures.csv")
SCAN_START_TIMEOUT = 3
SCAN_TIMEOUT = 420  # Inclut le retour initial à zéro et les deux allers-retours.

# Liste 3 x N : data[0] = distances, data[1] = theta, data[2] = phi
data = [[], [], []]


def read_measure(line):
    """Décoder distance_cm,theta,phi et ignorer les messages d’état."""
    try:
        distance, theta, phi = line.split(",")
        values = (float(distance), int(theta), int(phi))
    except ValueError:
        return                      # ligne incomplète, ignorée
    d, t, p = values
    if not math.isfinite(d) or d <= 0 or not (0 <= t <= 360 and 0 <= p <= 180):
        return
    for row, value in zip(data, values):
        row.append(value)
    print(f"d = {values[0]} cm, theta = {values[1]}, phi = {values[2]}")


def choose_mode(prompt):
    while True:
        mode = input(prompt).strip()
        if mode in {"1", "2"}:
            return mode
        print("Saisir 1 ou 2.")


def run_auto_scan(arduino, listener):
    # Attendre la confirmation pour écarter les lectures antérieures au balayage.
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
                print("Balayage terminé.")
                return
            elif started and line:
                read_measure(line)

        if not listener.running:
            print("Balayage interrompu.")
        elif started:
            print("Durée du balayage dépassée.")
        else:
            print("Pas de confirmation. Vérifiez le programme à un servomoteur.")
    except KeyboardInterrupt:
        print("Balayage interrompu.")
    finally:
        # En cas d’annulation ou de délai dépassé, arrêter le mouvement automatique.
        if not completed:
            arduino.write(b"x")
            arduino.flush()


def main():
    parser = argparse.ArgumentParser(description="Commander un ou deux servomoteurs avec Arduino.")
    parser.add_argument("--port", default="COM3", help="Port série de la carte (COM3 par défaut)")
    args = parser.parse_args()

    two_motors = choose_mode("Nombre de servomoteurs (1 ou 2) ? ") == "2"
    auto_scan = not two_motors and choose_mode("Mode manuel (1) ou automatique (2) ? ") == "2"
    control_keys = {"q", "d", "z", "s"} if two_motors else {"q", "d"}
    # Une touche maintenue répète la commande jusqu’à son relâchement.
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
        time.sleep(2)  # La carte peut redémarrer à l’ouverture du port.
        arduino.reset_input_buffer()
        if auto_scan:
            print("Deux allers-retours automatiques. Échap interrompt et enregistre les mesures.")
            with keyboard.Listener(on_release=on_release) as listener:
                run_auto_scan(arduino, listener)
        else:
            print("Q diminue theta, D augmente theta.")
            if two_motors:
                print("S diminue phi, Z augmente phi.")
            print("Échap enregistre les mesures et quitte.")
            with keyboard.Listener(on_press=on_press, on_release=on_release) as listener:
                while listener.running:
                    for char in list(held):
                        arduino.write(char.encode())
                    while arduino.in_waiting:
                        read_measure(arduino.readline().decode(errors="ignore").strip())
                    time.sleep(0.02)

    # Garder le fichier précédent si la nouvelle acquisition est vide.
    if data[0]:
        print(f"N = {len(data[0])} mesures")
        with CSV_FILE.open("w", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(["distance_cm", "theta", "phi"])
            writer.writerows(zip(*data))
    else:
        print("Aucune mesure reçue.")


if __name__ == "__main__":
    main()
