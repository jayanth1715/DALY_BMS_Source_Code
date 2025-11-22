# Daly BMS RS485 Controller

This Python module implements communication with Dongguan Daly Electronics Co.,Ltd BMS using the UART/485 protocol (V1.2).

## Requirements

- Python 3.x
- pyserial library

Install dependencies:
```
pip install -r requirements.txt
```

## Hardware Setup

- Connect the RS485 interface to your computer (e.g., USB to RS485 adapter).
- Ensure the BMS is connected to the RS485 bus.
- Note the COM port (e.g., COM3 on Windows).

## CSV Data Logging

The controller automatically logs all battery data to a CSV file during monitoring:

- **File**: `SSCT_BMS_log.csv` (created automatically)
- **Trigger**: Starts automatically with `--command monitor`
- **Data**: Timestamp + all battery parameters
- **Format**: ISO timestamp, voltage, current, SOC, temperatures, status, etc.

## Usage

### Interactive Mode (Default)

Just run the script and type commands directly:

```bash
python daly_bms.py
```

Then type:
- `tell` - Start continuous monitoring with automatic CSV logging
- `on` - Turn battery ON
- `off` - Turn battery OFF
- `quit` - Exit

### Command Line Mode

For scripted usage:

```bash
# Continuous monitoring (press Ctrl+C to stop)
python daly_bms.py tell

# Single commands
python daly_bms.py on
python daly_bms.py off

# With custom port/baud
python daly_bms.py tell -p COM3 -b 9600
```

**Note**: `tell` starts automatic CSV logging and displays key battery parameters continuously. Press Ctrl+C to stop.

### Python Library

```python
from daly_bms import DalyBMS

# Initialize with your COM port
bms = DalyBMS('COM3')  # Change to your port

# Connect
if bms.connect():
    # Read SOC, voltage, current
    soc_data = bms.get_soc_voltage_current()
    print(soc_data)  # {'soc': 85.0, 'total_voltage': 48.5, 'current': 2.1}

    # Read cell voltages
    voltages = bms.get_cell_voltages()
    print(voltages)  # [3300, 3295, ...]

    # Read failure status
    errors = bms.get_failure_status()
    print(errors)

    # Disconnect
    bms.disconnect()
```

## Available Methods

- `get_soc_voltage_current()`: Returns SOC (%), total voltage (V), current (A)
- `get_max_min_voltage()`: Max/min cell voltages and cell numbers
- `get_max_min_temperature()`: Max/min temperatures and cell numbers
- `get_mos_status()`: Charging/discharging status, MOS states, BMS life, remaining capacity
- `get_status_info()`: Battery strings, temp sensors, charger/load status, DI/DO states
- `get_cell_voltages()`: List of cell voltages (mV)
- `get_cell_temperatures()`: List of cell temperatures (°C)
- `get_balance_states()`: List of balance states (0/1 for each cell)
- `get_failure_status()`: Dictionary of error flags
- `switch_on()`: Send battery ON command (data ID 0xD9)
- `switch_off()`: Send battery OFF command (data ID 0xD9)

## Protocol Notes

- Baudrate: 9600, 8N1
- Host address: 0x40 (upper computer)
- BMS address: 0x01
- Checksum: Sum of all bytes before checksum, low byte
- For multi-frame data (voltages, temperatures), requests are sent for each frame

## Troubleshooting

- Ensure correct COM port and baudrate.
- Check RS485 wiring and termination.
- Verify BMS is powered and responding.
- Use a serial monitor to debug communication.