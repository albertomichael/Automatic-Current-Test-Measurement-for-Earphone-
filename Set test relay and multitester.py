import tkinter as tk
import serial
import threading
import time
import serial.tools.list_ports
import re

# --- SERIAL CONFIG ---
baud_rate = 115200
tester_ser = None   # multitester serial
relay_ser = None    # relay serial

# --- FUNCTIONS ---

# -------- Tester Section --------
def refresh_ports(menu, var):
    """Refresh COM port list for dropdown"""
    ports = serial.tools.list_ports.comports()
    port_list = [port.device for port in ports]
    menu["menu"].delete(0, "end")
    for p in port_list:
        menu["menu"].add_command(label=p, command=lambda value=p: var.set(value))
    if port_list:
        var.set(port_list[0])
    else:
        var.set("No Ports")

def connect_tester():
    global tester_ser
    port = tester_port_var.get()
    if not port or port == "No Ports":
        label_status_tester.config(text="No tester port selected!")
        return
    try:
        tester_ser = serial.Serial(port, baud_rate, timeout=1)
        label_status_tester.config(text=f"Tester Connected {port}")
    except Exception as e:
        label_status_tester.config(text=f"Error: {e}")

def connect_relay():
    global relay_ser
    port = relay_port_var.get()
    if not port or port == "No Ports":
        label_status_relay.config(text="No relay port selected!")
        return
    try:
        relay_ser = serial.Serial(port, 9600, timeout=1)  # relay default 9600 baud
        label_status_relay.config(text=f"Relay Connected {port}")
    except Exception as e:
        label_status_relay.config(text=f"Error: {e}")

def send_command():
    """Send custom command to tester"""
    if tester_ser and tester_ser.is_open:
        cmd = entry_cmd.get().strip()
        if cmd:
            try:
                tester_ser.write(cmd.encode() + b"\n")
                log_message(f"TX >> {cmd}")
                entry_cmd.delete(0, tk.END)
            except Exception as e:
                log_message(f"Error sending: {e}")
    else:
        log_message("Tester not connected!")

def start_test():
    """Send predefined start command sequence (HEX)"""
    if tester_ser and tester_ser.is_open:
        try:
            # cmd_EnableExec() sequence from manual
            start_cmd = bytes([0xA5,0x5E,0x12,0xFF,0x63,0x6D,0x64,
                               0x5F,0x45,0x6E,0x61,0x62,0x6C,0x65,
                               0x45,0x78,0x65,0x63,0x28,0x29,0x0D,0x0A,0xDB])
            tester_ser.write(start_cmd)
            log_message("TX >> Start Test Command Sent")
        except Exception as e:
            log_message(f"Error sending start: {e}")
    else:
        log_message("Tester not connected!")

def reset_tester():
    global tester_ser
    if tester_ser and tester_ser.is_open:
        tester_ser.close()
        label_status_tester.config(text="Tester Connection Closed")
        log_message("Tester serial connection closed.")
    else:
        label_status_tester.config(text="Tester No Connection")

def read_serial():
    """Background thread to read tester serial"""
    while True:
        if tester_ser and tester_ser.is_open:
            try:
                data = tester_ser.readline().decode(errors="ignore").strip()
                if data:
                    # Extract current value
                    match = re.search(r"(\d+)\s*mA", data)
                    if match:
                        current_value = match.group(1)
                        window.after(0, label_value.config, {"text": f"{current_value} mA"})
                    # Always log raw data
                    window.after(0, log_message, f"RX << {data}")
            except Exception:
                pass
        time.sleep(0.1)

# To turn on the power, it should send command for both relay channel.
def relay_on():
    relay1_on()
    relay2_on()

def relay_off():
    relay1_off()
    relay2_off()

        
        
        
# Send command to the relay       
def relay1_on():
    if relay_ser and relay_ser.is_open:
        cmd_on1 = bytes([0xA0, 0x01, 0x01, 0xA2, 0xFF])  # CH1 ON
        relay_ser.write(cmd_on1)
        log_message("Relay 1 turned ON")
    else:
        log_message("Relay not connected")

def relay1_off():
    if relay_ser and relay_ser.is_open:
        cmd_off1 = bytes([0xA0, 0x01, 0x00, 0xA1, 0xFF])  # CH1 OFF
        relay_ser.write(cmd_off1)
        log_message("Relay 1 turned OFF")
    else:
        log_message("Relay not connected")

def relay2_on():
    if relay_ser and relay_ser.is_open:
        cmd_on2 = bytes([0xA0, 0x02, 0x01, 0xA3, 0xFF])  # CH2 ON
        relay_ser.write(cmd_on2)
        log_message("Relay 2 turned ON")
    else:
        log_message("Relay not connected")

def relay2_off():
    if relay_ser and relay_ser.is_open:
        cmd_off2 = bytes([0xA0, 0x02, 0x00, 0xA2, 0xFF])  # CH2 OFF
        relay_ser.write(cmd_off2)
        log_message("Relay 2 turned OFF")
    else:
        log_message("Relay not connected")


# -------- Shared --------
def log_message(msg):
    text_log.insert(tk.END, msg + "\n")
    text_log.see(tk.END)

# --- GUI SETUP ---
window = tk.Tk()
window.title("Multitester + Relay Control")
window.geometry("1100x700")

# Tester COM port
tester_port_var = tk.StringVar(window)
tester_combo = tk.OptionMenu(window, tester_port_var, [])
tester_combo.grid(row=0, column=0, padx=10, pady=10, sticky="w")
btn_refresh_tester = tk.Button(window, text="Refresh Tester Ports",
                               command=lambda: refresh_ports(tester_combo, tester_port_var))
btn_refresh_tester.grid(row=0, column=1, padx=10, pady=10)
btn_connect_tester = tk.Button(window, text="Connect Tester", command=connect_tester)
btn_connect_tester.grid(row=0, column=2, padx=10, pady=10)
btn_start = tk.Button(window, text="Start Test", command=start_test)
btn_start.grid(row=0, column=3, padx=10, pady=10)
btn_reset_tester = tk.Button(window, text="Reset Tester", command=reset_tester)
btn_reset_tester.grid(row=0, column=4, padx=10, pady=10)

# Relay COM port
relay_port_var = tk.StringVar(window)
relay_combo = tk.OptionMenu(window, relay_port_var, [])
relay_combo.grid(row=1, column=0, padx=10, pady=10, sticky="w")
btn_refresh_relay = tk.Button(window, text="Refresh Relay Ports",
                              command=lambda: refresh_ports(relay_combo, relay_port_var))
btn_refresh_relay.grid(row=1, column=1, padx=10, pady=10)
btn_connect_relay = tk.Button(window, text="Connect Relay", command=connect_relay)
btn_connect_relay.grid(row=1, column=2, padx=10, pady=10)
btn_relay_on = tk.Button(window, text="Relay ON", command=relay_on, bg="lightgreen")
btn_relay_on.grid(row=1, column=3, padx=10, pady=10)
btn_relay_off = tk.Button(window, text="Relay OFF", command=relay_off, bg="tomato")
btn_relay_off.grid(row=1, column=4, padx=10, pady=10)

# Status labels
label_status_tester = tk.Label(window, text="Tester Ready", bg="lightblue", width=40)
label_status_tester.grid(row=2, column=0, columnspan=5, padx=10, pady=10, sticky="w")
label_status_relay = tk.Label(window, text="Relay Ready", bg="lightblue", width=40)
label_status_relay.grid(row=3, column=0, columnspan=5, padx=10, pady=10, sticky="w")

# Current value big display
label_value = tk.Label(window, text="--- mA", bg="yellow", width=20, font=("Arial", 40))
label_value.grid(row=4, column=0, columnspan=5, padx=20, pady=20)

# Command entry for tester
entry_cmd = tk.Entry(window, width=50)
entry_cmd.grid(row=5, column=0, columnspan=3, padx=10, pady=10, sticky="w")
btn_send = tk.Button(window, text="Send Command", command=send_command)
btn_send.grid(row=5, column=3, padx=10, pady=10, sticky="e")

# Log box
text_log = tk.Text(window, height=15, width=120, state="normal")
text_log.grid(row=6, column=0, columnspan=5, padx=20, pady=10)

# Start background reader for tester
threading.Thread(target=read_serial, daemon=True).start()

# Load available COM ports initially
refresh_ports(tester_combo, tester_port_var)
refresh_ports(relay_combo, relay_port_var)

# Run GUI
window.mainloop()
