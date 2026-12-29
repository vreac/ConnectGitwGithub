import bpy
import sys
import time

# --- 1. PYSERIAL SAUBER LADEN ---
LIBS_PATH = r"C:\Users\anwender\Documents\03_Learning\Arduino\blender_libs"
if LIBS_PATH not in sys.path:
    sys.path.insert(0, LIBS_PATH)

sys.modules.pop("serial", None)
import serial

PORT = 'COM4'
BAUD = 9600


# ==============================================================================
# >>> START: EXTERNAL SENSOR FILE 1 (e.g., "sensor_ultrasonic.py") <<<
# Later, you will cut this function out and save it in its own .py file.
# ==============================================================================

def process_sensor_1(raw_value):
    """
    PARAMETER (Input Variable):
        'raw_value' is a LOCAL variable. It only exists inside this function.
        The main script passes the raw text (e.g., "15.4") into this variable.
    """
    # 1. Convert text to number & apply sensor-specific math (e.g., cm to meters)
    distance_cm = float(raw_value)
    processed_value = distance_cm / 100.0  # Example scaling (or keep as distance_cm)

    # 2. Apply to the 3D object
    if cube := bpy.data.objects.get("Cube"):
        cube.location.z = processed_value

    # 3. RETURN (Output Variable):
    # Sends the final calculated number back to the main script for logging/debugging.
    return processed_value

# ==============================================================================
# >>> END: EXTERNAL SENSOR FILE 1 <<<
# ==============================================================================


# ==============================================================================
# >>> START: EXTERNAL SENSOR FILE 2 (e.g., "sensor_potentiometer.py") <<<
# Later, you will cut this function out and save it in a second .py file.
# ==============================================================================

def process_sensor_2(raw_value):
    """
    Notice that this function ALSO uses a parameter named 'raw_value' and a
    local variable named 'processed_value'. Because variables inside a function
    are LOCAL (isolated), they do NOT collide with Sensor 1's variables!
    """
    # 1. Sensor-specific math (e.g., mapping 0–1023 analog value to rotation or X-pos)
    analog_in = float(raw_value)
    processed_value = (analog_in / 1023.0) * 5.0

    # 2. Apply to a second 3D object (or another axis)
    if sphere := bpy.data.objects.get("Sphere"):
        sphere.location.x = processed_value

    # 3. Return the result back to the main script
    return processed_value

# ==============================================================================
# >>> END: EXTERNAL SENSOR FILE 2 <<<
# ==============================================================================


# ==============================================================================
# >>> START: MAIN BLENDER SCRIPT (Stays unchanged when you swap sensors!) <<<
# ==============================================================================

def is_connected():
    return hasattr(bpy, "my_serial") and bpy.my_serial.is_open


# --- 2. TIMER FUNKTION (DATEN LESEN & AN EXTERNE FUNKTIONEN WEITERGEBEN) ---
def read_arduino():
    if not is_connected():
        return None

    try:
        while bpy.my_serial.in_waiting > 0:
            # 'line' is a local variable holding the raw incoming string, e.g. "15.4,512"
            line = bpy.my_serial.readline().decode('utf-8', errors='ignore').strip()
            
            if line:
                try:
                    # Split incoming comma-separated data into a list of strings: ["15.4", "512"]
                    parts = line.split(',')

                    # --- FUNCTION CALL 1 (Passes parts[0] into Sensor 1's 'raw_value') ---
                    if len(parts) >= 1:
                        val_1 = process_sensor_1(parts[0])
                        print(f"Sensor 1: {val_1}")

                    # --- FUNCTION CALL 2 (Passes parts[1] into Sensor 2's 'raw_value') ---
                    if len(parts) >= 2:
                        val_2 = process_sensor_2(parts[1])
                        print(f"Sensor 2: {val_2}")

                except ValueError:
                    pass
    except serial.SerialException:
        if is_connected():
            bpy.my_serial.close()
        return None

    return 0.016


# --- 3. GEMEINSAME START / STOP FUNKTION ---
def toggle_connection():
    if is_connected():
        bpy.my_serial.close()
        time.sleep(0.1)
        print(">>> Arduino GESTOPPT & COM-Port frei.")
        return True, "Arduino gestoppt & COM-Port frei"
    else:
        try:
            bpy.my_serial = serial.Serial(PORT, BAUD, timeout=0.1, dsrdtr=False)
            bpy.app.timers.register(read_arduino)
            print(f">>> Verbunden mit {PORT}")
            return True, f"Verbunden mit {PORT}"
        except Exception as e:
            print(f">>> Fehler bei {PORT}: {e}")
            return False, f"Fehler bei {PORT}: {e}"


# --- 4. OPERATOR (N-PANEL BUTTON) ---
class ARDUINO_OT_toggle(bpy.types.Operator):
    bl_idname = "arduino.toggle_serial"
    bl_label = "Arduino Start / Stop"

    def execute(self, context):
        success, msg = toggle_connection()
        self.report({'INFO'} if success else {'ERROR'}, msg)
        return {'FINISHED'} if success else {'CANCELLED'}


# --- 5. UI PANEL (N-PANEL IM 3D-VIEWPORT) ---
class ARDUINO_PT_panel(bpy.types.Panel):
    bl_label = "Arduino Steuerung"
    bl_idname = "ARDUINO_PT_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'Arduino'

    def draw(self, context):
        layout = self.layout
        running = is_connected()

        layout.label(
            text=f"Status: Verbunden ({PORT})" if running else "Status: Getrennt",
            icon='CHECKMARK' if running else 'X'
        )
        row = layout.row()
        row.scale_y = 1.5
        row.operator(
            "arduino.toggle_serial",
            text="Stop Arduino" if running else "Start Arduino",
            icon='PAUSE' if running else 'PLAY'
        )


# --- 6. REGISTRIERUNG & PLAY-BUTTON TOGGLE ---
classes = (ARDUINO_OT_toggle, ARDUINO_PT_panel)
register, unregister = bpy.utils.register_classes_factory(classes)

if __name__ == "__main__":
    try:
        unregister()
    except Exception:
        pass
    register()
    toggle_connection()
