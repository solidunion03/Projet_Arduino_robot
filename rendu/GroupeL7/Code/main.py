"""Groupe L7 · Visualisation des mesures enregistrées par control.py."""
import csv
import math
from pathlib import Path

CSV_FILE = Path(__file__).with_name("mesures.csv")
MAX_DISTANCE_CM = 400  # Seuil de filtrage à adapter au capteur utilisé.


def transform(theta, phi, distance):
    """Coordonnées en mètres dans le repère du capteur fixe, angles en radians."""
    # Theta est l’azimut autour de Z. Phi est mesuré depuis la verticale +Z.
    # Avec un seul servo, phi vaut 90° et tous les points sont dans le plan XY.
    rayon = distance * math.sin(phi)
    return rayon * math.cos(theta), rayon * math.sin(theta), distance * math.cos(phi)


def read_from_csv(path=CSV_FILE):
    """Lire les triplets dans l’ordre exact envoyé par les deux montages."""
    points = []
    with path.open(newline="", encoding="utf-8-sig") as file:
        for row in csv.DictReader(file):
            try:
                d = float(row["distance_cm"])
                theta = float(row["theta"])
                phi = float(row["phi"])
            except (TypeError, ValueError, KeyError):
                continue  # Une ligne incomplète ne doit pas bloquer l’affichage.
            if 0 < d <= MAX_DISTANCE_CM and 0 <= theta <= 360 and 0 <= phi <= 180:
                # Le CSV utilise des degrés et des centimètres.
                points.append(transform(math.radians(theta), math.radians(phi), d / 100))
    return points


def main():
    if not CSV_FILE.exists():
        print("Lancez d’abord control.py pour créer mesures.csv.")
        return
    points = read_from_csv()
    if not points:
        print("Aucun point exploitable dans mesures.csv.")
        return
    print(f"{len(points)} points à afficher.")
    import open3d as o3d

    # L’origine représente le centre du capteur supposé fixe pendant le relevé.
    cloud = o3d.geometry.PointCloud()
    cloud.points = o3d.utility.Vector3dVector(points)
    cloud.paint_uniform_color([0.03, 0.39, 0.51])
    axes = o3d.geometry.TriangleMesh.create_coordinate_frame(size=0.05)
    o3d.visualization.draw_geometries([cloud, axes], window_name="Groupe L7 · Relevé")


if __name__ == "__main__":
    main()
