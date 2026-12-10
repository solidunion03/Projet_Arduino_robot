import csv
import math
from pathlib import Path

import serial
import open3d as o3d

PORT = "COM3"
BAUD = 115200
MAX_DISTANCE_MM = 4000

SENSOR_OFFSET = (0.0, 0.0, 0.10)

TEST_MODE = False

CSV_FILE = Path(__file__).with_name("mesures.csv")


def transform(angle_theta, angle_phi, distance):
    pos_x = distance * math.sin(angle_theta) * math.cos(angle_phi)
    pos_y = distance * math.sin(angle_theta) * math.sin(angle_phi)
    pos_z = distance * math.cos(angle_theta)
    return pos_x, pos_y, pos_z


def translation(point, robot_x, robot_y, robot_yaw):
    # Add the sensor position on the robot.
    x = point[0] + SENSOR_OFFSET[0]
    y = point[1] + SENSOR_OFFSET[1]
    z = point[2] + SENSOR_OFFSET[2]

    c, s = math.cos(robot_yaw), math.sin(robot_yaw)
    world_x = robot_x + c * x - s * y
    world_y = robot_y + s * x + c * y
    world_z = z
    return world_x, world_y, world_z

def read_from_arduino():
    """Read lines from the Arduino until DONE.

    Accepted line formats:
      theta,phi,distance                    (robot not moving)
      theta,phi,distance,x,y,yaw            (robot pose included)
    Angles in degrees, distance and x, y in millimeters.

    Returns a list of (theta_rad, phi_rad, distance_m, robot_x_m, robot_y_m, yaw_rad).
    """
    measurements = []
    with serial.Serial(PORT, BAUD, timeout=10) as ser:
        while True:
            line = ser.readline().decode(errors="ignore").strip()
            if not line:
                print("Timeout, no data")
                break
            if line == "DONE":
                break
            if line.startswith("ERROR"):
                print(line)
                break
            try:
                values = [float(v) for v in line.split(",")]
            except ValueError:
                continue                    # skip garbled lines

            if len(values) == 3:
                t, p, d = values
                rx, ry, yaw = 0.0, 0.0, 0.0
            elif len(values) == 6:
                t, p, d, rx, ry, yaw = values
            else:
                continue

            if 0 < d < MAX_DISTANCE_MM:     # drop out-of-range readings
                measurements.append((
                    math.radians(t), math.radians(p), d / 1000,
                    rx / 1000, ry / 1000, math.radians(yaw),
                ))
            print(f"{len(measurements)} points", end="\r")
    print()
    return measurements


def read_from_csv(path=CSV_FILE):
    """Read the CSV file (distance_cm,theta,phi), angles in degrees.

    Returns the same tuples as read_from_arduino():
    (theta_rad, phi_rad, distance_m, robot_x_m, robot_y_m, yaw_rad).
    """
    measurements = []
    with open(path, newline="") as file:
        for row in csv.DictReader(file):
            d = float(row["distance_cm"])
            t = float(row["theta"])
            p = float(row["phi"])
            if 0 < d * 10 < MAX_DISTANCE_MM:    # drop out-of-range readings
                measurements.append((
                    math.radians(t), math.radians(p), d / 100,
                    0.0, 0.0, 0.0,              # robot not moving
                ))
    print(f"{len(measurements)} points read from {path}")
    return measurements


def simulate_cube_scan(poses, half_side=2.0):
    """Fake scans of a cubic room (centered on the world origin) taken from
    several robot poses. If translation() is correct, all scans line up into
    one single cube.

    poses: list of (robot_x, robot_y, robot_yaw) in meters / radians.
    """
    measurements = []
    for rx, ry, yaw in poses:
        c, s = math.cos(yaw), math.sin(yaw)
        # Lidar position in the world.
        ox = rx + c * SENSOR_OFFSET[0] - s * SENSOR_OFFSET[1]
        oy = ry + s * SENSOR_OFFSET[0] + c * SENSOR_OFFSET[1]
        oz = SENSOR_OFFSET[2]

        for i in range(60):
            for j in range(120):
                theta = math.pi * i / 59
                phi = 2 * math.pi * j / 120
                ux, uy, uz = transform(theta, phi, 1.0)     # direction, robot frame
                wx, wy, wz = c * ux - s * uy, s * ux + c * uy, uz  # world frame
                # Distance from the lidar to the first wall hit along that direction.
                d = min(
                    (math.copysign(half_side, u) - o) / u
                    for u, o in ((wx, ox), (wy, oy), (wz, oz))
                    if abs(u) > 1e-9
                )
                measurements.append((theta, phi, d, rx, ry, yaw))
    return measurements


def build_point_cloud(measurements):
    points = [
        translation(transform(t, p, d), rx, ry, yaw)
        for t, p, d, rx, ry, yaw in measurements
    ]
    pcd = o3d.geometry.PointCloud()
    pcd.points = o3d.utility.Vector3dVector(points)
    return pcd


def main():
    if TEST_MODE:
        poses = [
            (0.0, 0.0, 0.0),
            (0.8, -0.5, math.radians(45)),
            (-1.0, 0.7, math.radians(-120)),
        ]
        measurements = simulate_cube_scan(poses)
    else:
        measurements = read_from_csv()

    if not measurements:
        print("No measurements.")
        return

    pcd = build_point_cloud(measurements)
    axes = o3d.geometry.TriangleMesh.create_coordinate_frame(size=0.5 if TEST_MODE else 0.05)
    o3d.visualization.draw_geometries([pcd, axes])


if __name__ == "__main__":
    main()