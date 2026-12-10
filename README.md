# Projet Arduino

Python environment with **Open3D** (3D visualization) and Arduino libraries:

| Package      | Purpose                                                        |
|--------------|----------------------------------------------------------------|
| `open3d`     | 3D point clouds, meshes, visualization                         |
| `pyserial`   | Serial communication with an Arduino running your own sketch   |
| `pyfirmata2` | Control Arduino pins directly from Python (Firmata protocol)   |

Requires **Python 3.12** (Open3D does not support every Python version).

## 1. Create the virtual environment

```powershell
py -3.12 -m venv .venv
```

## 2. Activate it

PowerShell:
```powershell
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks scripts, run once:
```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

Git Bash:
```bash
source .venv/Scripts/activate
```

Deactivate with:
```powershell
deactivate
```

## 3. Install the dependencies

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 4. Check the installation

```powershell
python -c "import open3d, serial, pyfirmata2; print('open3d', open3d.__version__)"
```

## 5. Run the project

```powershell
python main.py
```

## Arduino

### Find the Arduino's COM port

```powershell
python -m serial.tools.list_ports -v
```

### Option A: pyserial (your own sketch)

Upload a sketch that uses `Serial.begin(9600)` / `Serial.println(...)`, then:

```python
import serial
ser = serial.Serial("COM3", 9600, timeout=1)
print(ser.readline().decode().strip())
```

### Option B: pyfirmata2 (control pins from Python)

In the Arduino IDE, upload **File > Examples > Firmata > StandardFirmata**, then:

```python
from pyfirmata2 import Arduino
board = Arduino(Arduino.AUTODETECT)  # or Arduino("COM3")
board.digital[13].write(1)           # LED on pin 13
```

> Close the Arduino IDE Serial Monitor before running Python: only one program can use the COM port at a time.

## Open3D quick test

```powershell
python -c "import open3d as o3d; o3d.visualization.draw_geometries([o3d.geometry.TriangleMesh.create_coordinate_frame()])"
```

## Update the requirements

```powershell
pip freeze > requirements.txt
```
