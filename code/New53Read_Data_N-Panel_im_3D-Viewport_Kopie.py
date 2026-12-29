# I use this file to play around with changes 
# and to see differences between Github and my local Git

# These lines were added after the changes above
# I can write as much code here as I like
# no matter how bogus this seems

# Some more changes
# have fun!
#

import bpy
import importlib.util
import sys

# --- 1. PYSERIAL LADEN ---
serial_init = r"C:\Program Files\Blender Foundation\Blender 5.2\5.2\python\lib\site-packages\serial\__init__.py"
spec = importlib.util.spec_from_file_location("pyserial_direct", serial_init)
serial = importlib.util.module_from_spec(spec)
sys.modules["pyserial_direct"] = serial
spec.loader.exec_module(serial)

PORT = 'COM4'
BAUD = 9600

# --- 2. TIMER FUNKTION (DATEN LESEN) ---
def read_arduino():
    if not hasattr(bpy, "my_serial") or not bpy.my_serial.is_open:
        return None  # Timer beenden

    while bpy.my_serial.in_waiting > 0:
        try:
            line = bpy.my_serial.readline().decode('utf-8').strip()
            if line:
                # HIER STEHEN DEINE SENSORDATEN DRIN:
                sensor_wert = float(line)
                print(f"Sensor: {sensor_wert}")
                
                cube = bpy.data.objects.get("Cube")
                if cube:
                    cube.location.z = sensor_wert
        except ValueError:
            pass

    return 0.016

import bpy
import sys

# Clear any broken 'serial' module cached in Blender's memory
if "serial" in sys.modules:
    del sys.modules["serial"]

# Put our clean folder at the VERY FRONT (index 0) so Blender checks it FIRST
libs_path = r"C:\Users\anwender\Documents\03_Learning\Arduino\blender_libs"
if libs_path in sys.path:
    sys.path.remove(libs_path)
sys.path.insert(0, libs_path)

import serial
print("Loaded serial from:", serial.__file__)

# --- PRÜFEN OB SCHON LÄUFT (TOGGLE-LOGIK) ---
if hasattr(bpy, "my_serial") and bpy.my_serial.is_open:
    bpy.my_serial.close()
    print(">>> Arduino-Verbindung GESTOPPT & COM-Port freigegeben.")
else:
    PORT = 'COM4'
    BAUD = 9600
    bpy.my_serial = serial.Serial(PORT, BAUD, timeout=0.1)
    print(">>> Arduino-Verbindung GESTARTET.")

    def read_arduino():
        if not hasattr(bpy, "my_serial") or not bpy.my_serial.is_open:
            return None

        while bpy.my_serial.in_waiting > 0:
            try:
                line = bpy.my_serial.readline().decode('utf-8').strip()
                if line:
                    sensor_wert = float(line)
                    print(f"Sensor: {sensor_wert}")
                    
                    cube = bpy.data.objects.get("Cube")
                    if cube:
                        cube.location.z = sensor_wert
            except ValueError:
                pass

        return 0.016

    bpy.app.timers.register(read_arduino)
    
# --- 3. OPERATOR (DER BUTTON-KLICK) ---
class ARDUINO_OT_toggle(bpy.types.Operator):
    bl_idname = "arduino.toggle_serial"
    bl_label = "Arduino Start / Stop"
    bl_description = "Startet oder stoppt die Serial-Verbindung zum Arduino"

    def execute(self, context):
        is_running = hasattr(bpy, "my_serial") and bpy.my_serial.is_open

        if is_running:
            # Verbindung trennen
            bpy.my_serial.close()
            self.report({'INFO'}, "Arduino gestoppt & COM-Port frei")
        else:
            # Verbindung aufbauen
            try:
                bpy.my_serial = serial.Serial(PORT, BAUD, timeout=0.1)
                bpy.app.timers.register(read_arduino)
                self.report({'INFO'}, f"Verbunden mit {PORT}")
            except Exception as e:
                self.report({'ERROR'}, f"Fehler bei {PORT}: {e}")
                return {'CANCELLED'}

        return {'FINISHED'}

# --- 4. UI PANEL (SEITENLEISTE IM 3D-VIEWPORT) ---
class ARDUINO_PT_panel(bpy.types.Panel):
    bl_label = "Arduino Steuerung"
    bl_idname = "ARDUINO_PT_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'Arduino'  # Name des Tabs rechts im N-Panel

    def draw(self, context):
        layout = self.layout
        is_running = hasattr(bpy, "my_serial") and bpy.my_serial.is_open

        # Status-Anzeige
        row = layout.row()
        if is_running:
            row.label(text=f"Status: Verbunden ({PORT})", icon='CHECKMARK')
        else:
            row.label(text="Status: Getrennt", icon='X')

        # Dynamischer Start / Stop Button
        row = layout.row()
        row.scale_y = 1.5  # Macht den Button etwas größer
        if is_running:
            row.operator("arduino.toggle_serial", text="Stop Arduino", icon='PAUSE')
        else:
            row.operator("arduino.toggle_serial", text="Start Arduino", icon='PLAY')

# --- 5. REGISTRIERUNG IN BLENDER ---
classes = (ARDUINO_OT_toggle, ARDUINO_PT_panel)

def register():
    for cls in classes:
        bpy.utils.register_class(cls)

def unregister():
    if hasattr(bpy, "my_serial") and bpy.my_serial.is_open:
        bpy.my_serial.close()
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)

if __name__ == "__main__":
    # Falls das Skript neu gestartet wird, alte UI sauber entfernen
    try:
        unregister()
    except Exception:
        pass
    register()
