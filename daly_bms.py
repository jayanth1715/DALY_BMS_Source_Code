import serial
import time
import csv
import os
from datetime import datetime

class DalyBMS:
    def __init__(self, port, baudrate=9600, timeout=1, log_file='SSCT_BMS_log.csv'):
        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout
        self.ser = None
        self.log_file = log_file
        self.csv_writer = None
        self.csv_file = None
        self.logging_enabled = False

    def connect(self):
        try:
            self.ser = serial.Serial(self.port, self.baudrate, timeout=self.timeout)
            print(f"Connected to {self.port} at {self.baudrate} baud")
            return True
        except serial.SerialException as e:
            print(f"Failed to connect: {e}")
            return False

    def disconnect(self):
        if self.ser:
            self.ser.close()
            print("Disconnected")
        self.stop_logging()

    def start_logging(self):
        """Start logging BMS data to CSV file"""
        try:
            file_exists = os.path.exists(self.log_file)
            self.csv_file = open(self.log_file, 'a', newline='')
            self.csv_writer = csv.writer(self.csv_file)

            if not file_exists:
                # Write header
                header = ['timestamp', 'total_voltage', 'current', 'soc', 'max_voltage', 'max_cell',
                         'min_voltage', 'min_cell', 'max_temp', 'max_temp_cell', 'min_temp', 'min_temp_cell',
                         'state', 'charge_mos', 'discharge_mos', 'bms_life', 'remain_capacity',
                         'battery_strings', 'temp_sensors', 'charger_status', 'load_status',
                         'battery_active', 'charger_connected', 'load_connected']
                self.csv_writer.writerow(header)

            self.logging_enabled = True
            print(f"Logging started to {self.log_file}")
            return True
        except Exception as e:
            print(f"Failed to start logging: {e}")
            return False

    def stop_logging(self):
        """Stop logging and close CSV file"""
        if self.csv_file:
            self.csv_file.close()
            self.csv_file = None
            self.csv_writer = None
        self.logging_enabled = False
        print("Logging stopped")

    def log_data(self, data_dict):
        """Log a data dictionary to CSV"""
        if not self.logging_enabled or not self.csv_writer:
            return

        try:
            timestamp = datetime.now().isoformat()
            row = [timestamp]

            # Extract values in header order
            soc_data = data_dict.get('soc_data', {})
            # volt_data = data_dict.get('volt_data', {})
            # temp_data = data_dict.get('temp_data', {})
            mos_data = data_dict.get('mos_data', {})
            # status_data = data_dict.get('status_data', {})
            battery_data = data_dict.get('battery_data', {})

            row.extend([
                soc_data.get('total_voltage', ''),
                soc_data.get('current', ''),
                soc_data.get('soc', ''),
                # volt_data.get('max_voltage', ''),
                # volt_data.get('max_cell', ''),
                # volt_data.get('min_voltage', ''),
                # volt_data.get('min_cell', ''),
                # temp_data.get('max_temp', ''),
                # temp_data.get('max_temp_cell', ''),
                # temp_data.get('min_temp', ''),
                # temp_data.get('min_temp_cell', ''),
                mos_data.get('state', ''),
                mos_data.get('charge_mos', ''),
                mos_data.get('discharge_mos', ''),
                mos_data.get('bms_life', ''),
                mos_data.get('remain_capacity', ''),
                # status_data.get('battery_strings', ''),
                # status_data.get('temp_sensors', ''),
                # status_data.get('charger_status', ''),
                # status_data.get('load_status', ''),
                battery_data.get('battery_active', ''),
                battery_data.get('charger_connected', ''),
                battery_data.get('load_connected', '')
            ])

            self.csv_writer.writerow(row)
            self.csv_file.flush()  # Ensure data is written immediately
        except Exception as e:
            print(f"Logging error: {e}")

    def _calculate_checksum(self, data):
        return sum(data) & 0xFF

    def _send_message(self, data_id, data):
        start_flag = 0xA5
        address = 0x40  # Upper computer
        data_length = 8
        message = [start_flag, address, data_id, data_length] + data
        checksum = self._calculate_checksum(message)
        message.append(checksum)
        if self.ser:
            self.ser.write(bytes(message))
            # Removed debug print

    def get_command_hex(self, data_id, frame=0):
        """Return the hex command string for a given data_id and frame"""
        data = [frame] + [0] * 7
        start_flag = 0xA5
        address = 0x40
        data_length = 8
        message = [start_flag, address, data_id, data_length] + data
        checksum = self._calculate_checksum(message)
        message.append(checksum)
        return ' '.join(f'{b:02X}' for b in message)

    def _receive_message(self):
        if not self.ser:
            return None
        # Read until start flag 0xA5
        while True:
            byte = self.ser.read(1)
            if not byte:
                return None
            if byte[0] == 0xA5:
                break
        # Read the rest: address, data_id, length, data(8), checksum
        response = [0xA5] + list(self.ser.read(11))  # 1 addr +1 id +1 len +8 data +1 chk
        if len(response) != 12:
            return None
        # Verify checksum
        checksum = self._calculate_checksum(response[:-1])
        if checksum != response[-1]:
            print("Checksum error")
            return None
        return response

    def _request_data(self, data_id, frame=0):
        data = [frame] + [0] * 7  # Frame number in first byte, rest 0
        self._send_message(data_id, data)
        time.sleep(0.1)  # Small delay
        return self._receive_message()

    def get_soc_voltage_current(self):
        response = self._request_data(0x90)
        if not response or response[2] != 0x90:
            return None
        data = response[4:12]
        total_voltage = (data[1] << 8) | data[0]  # 0.1V
        current = ((data[5] << 8) | data[4]) - 30000  # 0.1A, offset 30000
        soc = (data[7] << 8) | data[6]  # 0.1%
        return {
            'total_voltage': total_voltage / 10,
            'current': current / 10,
            'soc': soc / 10
        }

    def get_max_min_voltage(self):
        response = self._request_data(0x91)
        if not response or response[2] != 0x91:
            return None
        data = response[4:12]
        max_voltage = (data[1] << 8) | data[0]  # mV
        max_cell = data[2]
        min_voltage = (data[4] << 8) | data[3]  # mV
        min_cell = data[5]
        return {
            'max_voltage': max_voltage,
            'max_cell': max_cell,
            'min_voltage': min_voltage,
            'min_cell': min_cell
        }

    def get_max_min_temperature(self):
        response = self._request_data(0x92)
        if not response or response[2] != 0x92:
            return None
        data = response[4:12]
        max_temp = data[0] - 40  # °C
        max_temp_cell = data[1]
        min_temp = data[2] - 40  # °C
        min_temp_cell = data[3]
        return {
            'max_temp': max_temp,
            'max_temp_cell': max_temp_cell,
            'min_temp': min_temp,
            'min_temp_cell': min_temp_cell
        }

    def get_mos_status(self):
        response = self._request_data(0x93)
        if not response or response[2] != 0x93:
            return None
        data = response[4:12]
        state = data[0]  # 0 stationary, 1 charge, 2 discharge
        charge_mos = data[1]
        discharge_mos = data[2]
        bms_life = data[3]
        remain_capacity = (data[7] << 24) | (data[6] << 16) | (data[5] << 8) | data[4]  # mAh
        return {
            'state': state,
            'charge_mos': charge_mos,
            'discharge_mos': discharge_mos,
            'bms_life': bms_life,
            'remain_capacity': remain_capacity
        }

    def get_battery_on_off_status(self):
        """Infer battery ON/OFF status from MOS state and charger/load status"""
        mos = self.get_mos_status()
        status = self.get_status_info()
        if not mos or not status:
            return None

        # State: 0 = stationary (likely OFF), 1/2 = charge/discharge (ON)
        is_on = mos['state'] != 0
        charger_connected = status['charger_status'] == 1
        load_connected = status['load_status'] == 1

        return {
            'battery_active': is_on,  # True if charging or discharging
            'charger_connected': charger_connected,
            'load_connected': load_connected,
            'mos_state': mos['state'],  # 0=stationary, 1=charge, 2=discharge
            'charge_mos_on': mos['charge_mos'] == 1,
            'discharge_mos_on': mos['discharge_mos'] == 1
        }

    def get_status_info(self):
        response = self._request_data(0x94)
        if not response or response[2] != 0x94:
            return None
        data = response[4:12]
        battery_strings = data[0]
        temp_sensors = data[1]
        charger_status = data[2]
        load_status = data[3]
        di_states = data[4]  # bits 0-3 DI1-4, 4-7 DO1-4
        return {
            'battery_strings': battery_strings,
            'temp_sensors': temp_sensors,
            'charger_status': charger_status,
            'load_status': load_status,
            'di_states': di_states
        }

    def get_cell_voltages(self):
        voltages = []
        for frame in range(16):  # Max 16 frames for 48 cells
            response = self._request_data(0x95, frame)
            if not response or response[2] != 0x95:
                break
            data = response[4:12]
            if data[0] == 0xFF:  # Invalid frame
                break
            # Each frame has 3 cells: bytes 1-2, 3-4, 5-6
            for i in range(3):
                if len(voltages) >= 48:
                    break
                v = (data[2*i + 2] << 8) | data[2*i + 1]  # mV
                voltages.append(v)
        return voltages

    def get_cell_temperatures(self):
        temps = []
        for frame in range(3):  # Max 3 frames for 16 temps
            response = self._request_data(0x96, frame)
            if not response or response[2] != 0x96:
                break
            data = response[4:12]
            if data[0] == 0xFF:
                break
            # Bytes 1-7: temperatures
            for i in range(1, 8):
                if len(temps) >= 16:
                    break
                t = data[i] - 40  # °C
                temps.append(t)
        return temps

    def get_balance_states(self):
        response = self._request_data(0x97)
        if not response or response[2] != 0x97:
            return None
        data = response[4:12]
        # 48 bits, 6 bytes
        states = []
        for byte_idx in range(6):
            byte_val = data[byte_idx]
            for bit in range(8):
                if len(states) >= 48:
                    break
                states.append((byte_val >> bit) & 1)
        return states

    def get_failure_status(self):
        response = self._request_data(0x98)
        if not response or response[2] != 0x98:
            return None
        data = response[4:12]
        # Parse the bits as per document
        errors = {}
        # Byte 0
        errors['cell_volt_high_1'] = (data[0] >> 0) & 1
        errors['cell_volt_high_2'] = (data[0] >> 1) & 1
        errors['cell_volt_low_1'] = (data[0] >> 2) & 1
        errors['cell_volt_low_2'] = (data[0] >> 3) & 1
        errors['sum_volt_high_1'] = (data[0] >> 4) & 1
        errors['sum_volt_high_2'] = (data[0] >> 5) & 1
        errors['sum_volt_low_1'] = (data[0] >> 6) & 1
        errors['sum_volt_low_2'] = (data[0] >> 7) & 1
        # Byte 1
        errors['chg_temp_high_1'] = (data[1] >> 0) & 1
        errors['chg_temp_high_2'] = (data[1] >> 1) & 1
        errors['chg_temp_low_1'] = (data[1] >> 2) & 1
        errors['chg_temp_low_2'] = (data[1] >> 3) & 1
        errors['dischg_temp_high_1'] = (data[1] >> 4) & 1
        errors['dischg_temp_high_2'] = (data[1] >> 5) & 1
        errors['dischg_temp_low_1'] = (data[1] >> 6) & 1
        errors['dischg_temp_low_2'] = (data[1] >> 7) & 1
        # Byte 2
        errors['chg_overcurrent_1'] = (data[2] >> 0) & 1
        errors['chg_overcurrent_2'] = (data[2] >> 1) & 1
        errors['dischg_overcurrent_1'] = (data[2] >> 2) & 1
        errors['dischg_overcurrent_2'] = (data[2] >> 3) & 1
        errors['soc_high_1'] = (data[2] >> 4) & 1
        errors['soc_high_2'] = (data[2] >> 5) & 1
        errors['soc_low_1'] = (data[2] >> 6) & 1
        errors['soc_low_2'] = (data[2] >> 7) & 1
        # Byte 3
        errors['diff_volt_1'] = (data[3] >> 0) & 1
        errors['diff_volt_2'] = (data[3] >> 1) & 1
        errors['diff_temp_1'] = (data[3] >> 2) & 1
        errors['diff_temp_2'] = (data[3] >> 3) & 1
        # Byte 4
        errors['chg_mos_temp_high_alarm'] = (data[4] >> 0) & 1
        errors['dischg_mos_temp_high_alarm'] = (data[4] >> 1) & 1
        errors['chg_mos_temp_sensor_err'] = (data[4] >> 2) & 1
        errors['dischg_mos_temp_sensor_err'] = (data[4] >> 3) & 1
        errors['chg_mos_adhesion_err'] = (data[4] >> 4) & 1
        errors['dischg_mos_adhesion_err'] = (data[4] >> 5) & 1
        errors['chg_mos_open_circuit_err'] = (data[4] >> 6) & 1
        errors['dischg_mos_open_circuit_err'] = (data[4] >> 7) & 1
        # Byte 5
        errors['afe_collect_chip_err'] = (data[5] >> 0) & 1
        errors['voltage_collect_dropped'] = (data[5] >> 1) & 1
        errors['cell_temp_sensor_err'] = (data[5] >> 2) & 1
        errors['eeprom_err'] = (data[5] >> 3) & 1
        errors['rtc_err'] = (data[5] >> 4) & 1
        errors['precharge_failure'] = (data[5] >> 5) & 1
        errors['communication_failure'] = (data[5] >> 6) & 1
        errors['internal_communication_failure'] = (data[5] >> 7) & 1
        # Byte 6
        errors['current_module_fault'] = (data[6] >> 0) & 1
        errors['sum_voltage_detect_fault'] = (data[6] >> 1) & 1
        errors['short_circuit_protect_fault'] = (data[6] >> 2) & 1
        errors['low_volt_forbidden_chg_fault'] = (data[6] >> 3) & 1
        # Byte 7: Fault code, perhaps additional
        errors['fault_code'] = data[7]
        return errors

    def switch_on(self):
        """Send switch ON command"""
        data = [0x01] + [0x00] * 7  # First byte 0x01 for ON
        self._send_message(0xD9, data)
        time.sleep(0.1)
        response = self._receive_message()
        return response and response[2] == 0xD9

    def switch_off(self):
        """Send switch OFF command"""
        data = [0x00] + [0x00] * 7  # First byte 0x00 for OFF
        self._send_message(0xD9, data)
        time.sleep(0.1)
        response = self._receive_message()
        return response and response[2] == 0xD9

# Removed argparse for simpler interface

def print_data(title, data):
    print(f"\n{title}:")
    if isinstance(data, dict):
        for key, value in data.items():
            print(f"  {key}: {value}")
    elif isinstance(data, list):
        for i, item in enumerate(data):
            print(f"  Cell {i+1}: {item}")
    else:
        print(f"  {data}")

def read_all_data(bms):
    # Collect all data
    data_dict = {}

    soc = bms.get_soc_voltage_current()
    data_dict['soc_data'] = soc or {}

    volt = bms.get_max_min_voltage()
    data_dict['volt_data'] = volt or {}

    temp = bms.get_max_min_temperature()
    data_dict['temp_data'] = temp or {}

    mos = bms.get_mos_status()
    data_dict['mos_data'] = mos or {}

    status = bms.get_status_info()
    data_dict['status_data'] = status or {}

    voltages = bms.get_cell_voltages()

    temps = bms.get_cell_temperatures()

    balance = bms.get_balance_states()

    failures = bms.get_failure_status()

    battery_status = bms.get_battery_on_off_status()
    data_dict['battery_data'] = battery_status or {}

    # Display key data only
    print(f"SOC: {soc.get('soc', 'N/A') if soc else 'N/A'}% | Voltage: {soc.get('total_voltage', 'N/A') if soc else 'N/A'}V | Current: {soc.get('current', 'N/A') if soc else 'N/A'}A")
    print(f"Temp: {temp.get('max_temp', 'N/A') if temp else 'N/A'}°C | Status: {'ON' if battery_status and battery_status.get('battery_active') else 'OFF' if battery_status else 'N/A'}")

    # Log the data if logging is enabled
    if bms.logging_enabled:
        bms.log_data(data_dict)

def battery_on(bms):
    print("Battery ON command sent")
    success = bms.switch_on()
    print("ON command acknowledged" if success else "ON command failed")
    return success

def battery_off(bms):
    print("Battery OFF command sent")
    success = bms.switch_off()
    print("OFF command acknowledged" if success else "OFF command failed")
    return success

def monitor_continuous(bms):
    """Monitor continuously with logging"""
    bms.start_logging()
    print("Starting continuous monitoring... (press Ctrl+C to stop)")
    try:
        while True:
            read_all_data(bms)
            time.sleep(2)  # Update every 2 seconds
    except KeyboardInterrupt:
        bms.stop_logging()
        print("\nStopped monitoring.")

def main():
    import sys

    # Check if any arguments provided
    if len(sys.argv) > 1:
        # Command line mode
        args = sys.argv[1:]
        port = 'COM3'
        baud = 9600
        command = None

        # Parse simple arguments
        i = 0
        while i < len(args):
            if args[i] in ['-p', '--port'] and i + 1 < len(args):
                port = args[i + 1]
                i += 2
            elif args[i] in ['-b', '--baud'] and i + 1 < len(args):
                try:
                    baud = int(args[i + 1])
                except ValueError:
                    print("Error: Baud rate must be a number")
                    return
                i += 2
            elif not args[i].startswith('-'):
                command = args[i]
                i += 1
            else:
                i += 1

        bms = DalyBMS(port, baud)

        # Handle hex command (doesn't need connection)
        if command == 'hex':
            print("Hex commands for reference:")
            commands = {
                'SOC/Voltage/Current': bms.get_command_hex(0x90),
                'Max/Min Voltage': bms.get_command_hex(0x91),
                'Max/Min Temperature': bms.get_command_hex(0x92),
                'MOS Status': bms.get_command_hex(0x93),
                'Status Info': bms.get_command_hex(0x94),
                'Cell Voltages Frame 0': bms.get_command_hex(0x95, 0),
                'Cell Temperatures Frame 0': bms.get_command_hex(0x96, 0),
                'Balance States': bms.get_command_hex(0x97),
                'Failure Status': bms.get_command_hex(0x98),
                'Switch ON': 'A5 40 D9 08 01 00 00 00 00 00 00 00 XX',
                'Switch OFF': 'A5 40 D9 08 00 00 00 00 00 00 00 00 XX'
            }
            for name, hex_cmd in commands.items():
                print(f"{name}: {hex_cmd}")
            return

        # Connect for other commands
        if not bms.connect():
            print("Failed to connect to BMS")
            return

        try:
            if command == 'tell':
                monitor_continuous(bms)
            elif command == 'on':
                battery_on(bms)
            elif command == 'off':
                battery_off(bms)
            else:
                print("Simple Daly BMS Controller")
                print("Usage: python daly_bms.py [command] [options]")
                print("")
                print("Commands:")
                print("  tell             Start continuous monitoring with logging")
                print("  on               Turn battery ON")
                print("  off              Turn battery OFF")
                print("")
                print("Options:")
                print("  -p, --port PORT  Serial port (default: COM3)")
                print("  -b, --baud BAUD  Baud rate (default: 9600)")

        finally:
            bms.disconnect()
    else:
        # Interactive mode - just run it directly
        bms = DalyBMS('COM5', 9600)
        if not bms.connect():
            print("Failed to connect to BMS")
            return

        print("Daly BMS Controller - Type 'tell', 'on', 'off', or 'quit'")
        try:
            while True:
                cmd = input("Command: ").strip().lower()
                if cmd == 'tell':
                    monitor_continuous(bms)
                elif cmd == 'on':
                    battery_on(bms)
                elif cmd == 'off':
                    battery_off(bms)
                elif cmd == 'quit':
                    break
                else:
                    print("Commands: tell, on, off, quit")
        finally:
            bms.disconnect()

if __name__ == "__main__":
    main()