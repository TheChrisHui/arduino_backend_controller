#!/usr/bin/env python3
"""
Arduino Controller Backend
Provides a REST API to control Arduino pins via HTTP
"""

import serial
import serial.tools.list_ports
import time
import json
from flask import Flask, jsonify, request, render_template_string
from threading import Lock

app = Flask(__name__)

# Serial connection to Arduino
arduino = None
arduino_lock = Lock()

# Configuration
ARDUINO_BAUDRATE = 9600
ARDUINO_TIMEOUT = 1

def find_arduino_port():
    """Find the Arduino's USB port"""
    ports = serial.tools.list_ports.comports()
    for port in ports:
        if 'Arduino' in port.description or 'CH340' in port.description or 'USB' in port.description:
            return port.device
    return None

def connect_arduino():
    """Connect to Arduino via serial"""
    global arduino
    try:
        port = find_arduino_port()
        if not port:
            print("Arduino not found. Available ports:")
            ports = serial.tools.list_ports.comports()
            for port_info in ports:
                print(f"  {port_info.device}: {port_info.description}")
            return False

        arduino = serial.Serial(port, ARDUINO_BAUDRATE, timeout=ARDUINO_TIMEOUT)
        time.sleep(2)  # Wait for Arduino to reset
        print(f"Connected to Arduino on {port}")
        return True
    except Exception as e:
        print(f"Error connecting to Arduino: {e}")
        return False

def send_command(command):
    """Send a command to Arduino and get response"""
    if not arduino or not arduino.is_open:
        return {"success": False, "error": "Not connected to Arduino"}

    try:
        with arduino_lock:
            # Clear any pending data
            arduino.reset_input_buffer()

            # Send command
            print(f"[SEND] {command}")
            arduino.write((command + "\n").encode())

            # Wait for response
            time.sleep(0.2)
            response = arduino.readline().decode().strip()
            print(f"[RECV] {response}")

            return {"success": True, "response": response}
    except Exception as e:
        print(f"[ERROR] {str(e)}")
        return {"success": False, "error": str(e)}

@app.route('/api/health', methods=['GET'])
def health():
    """Health check endpoint"""
    connected = arduino is not None and arduino.is_open
    return jsonify({
        "status": "ok" if connected else "disconnected",
        "arduino_connected": connected
    })

@app.route('/api/pin/<int:pin>/on', methods=['POST', 'GET'])
def pin_on(pin):
    """Turn a pin ON"""
    if pin == 13:
        result = send_command("PIN13_ON")
    elif pin == 8:
        result = send_command("PIN8_ON")
    else:
        return jsonify({"success": False, "error": f"Pin {pin} not supported"}), 400

    return jsonify(result)

@app.route('/api/pin/<int:pin>/off', methods=['POST', 'GET'])
def pin_off(pin):
    """Turn a pin OFF"""
    if pin == 13:
        result = send_command("PIN13_OFF")
    elif pin == 8:
        result = send_command("PIN8_OFF")
    else:
        return jsonify({"success": False, "error": f"Pin {pin} not supported"}), 400

    return jsonify(result)

@app.route('/api/status', methods=['GET'])
def status():
    """Get the status of all pins"""
    result = send_command("STATUS")
    return jsonify(result)

@app.route('/api/pins', methods=['GET'])
def list_pins():
    """List available pins"""
    return jsonify({
        "pins": [13, 8],
        "descriptions": {
            "13": "Built-in LED",
            "8": "External output"
        }
    })

@app.route('/api/lcd/<int:line>', methods=['POST', 'GET'])
def set_lcd(line):
    """Set LCD display text for a specific line (0 or 1)"""
    # Get text from query parameter
    text = request.args.get('text')

    if not text:
        return jsonify({"success": False, "error": "No text provided"}), 400

    if line not in [0, 1]:
        return jsonify({"success": False, "error": "Line must be 0 or 1"}), 400

    # Limit text to 16 characters
    text = str(text)[:16]

    command = f"LCD:{line}|{text}"
    result = send_command(command)
    return jsonify(result)

HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Arduino Controller</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            display: flex;
            justify-content: center;
            align-items: center;
            padding: 20px;
        }

        .container {
            background: white;
            border-radius: 20px;
            box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
            padding: 40px;
            max-width: 500px;
            width: 100%;
        }

        h1 {
            text-align: center;
            color: #333;
            margin-bottom: 10px;
            font-size: 28px;
        }

        .status-bar {
            text-align: center;
            margin-bottom: 30px;
            padding: 15px;
            background: #f5f5f5;
            border-radius: 10px;
        }

        .status-indicator {
            display: inline-block;
            width: 12px;
            height: 12px;
            border-radius: 50%;
            margin-right: 8px;
            animation: pulse 2s infinite;
        }

        .status-indicator.connected {
            background: #4caf50;
        }

        .status-indicator.disconnected {
            background: #f44336;
            animation: none;
        }

        @keyframes pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.5; }
        }

        .status-text {
            color: #666;
            font-size: 14px;
        }

        .pins-grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 20px;
            margin-bottom: 30px;
        }

        .pin-control {
            background: #f9f9f9;
            padding: 20px;
            border-radius: 15px;
            border: 2px solid #eee;
            text-align: center;
        }

        .pin-name {
            font-weight: 600;
            color: #333;
            margin-bottom: 10px;
            font-size: 18px;
        }

        .pin-status {
            font-size: 12px;
            color: #999;
            margin-bottom: 15px;
            min-height: 18px;
        }

        .button-group {
            display: flex;
            gap: 10px;
        }

        button {
            flex: 1;
            padding: 12px;
            border: none;
            border-radius: 8px;
            font-weight: 600;
            font-size: 14px;
            cursor: pointer;
            transition: all 0.3s ease;
        }

        .btn-on {
            background: #4caf50;
            color: white;
        }

        .btn-on:hover {
            background: #45a049;
            transform: translateY(-2px);
            box-shadow: 0 5px 15px rgba(76, 175, 80, 0.3);
        }

        .btn-off {
            background: #f44336;
            color: white;
        }

        .btn-off:hover {
            background: #da190b;
            transform: translateY(-2px);
            box-shadow: 0 5px 15px rgba(244, 67, 54, 0.3);
        }

        button:active {
            transform: translateY(0);
        }

        .refresh-btn {
            width: 100%;
            padding: 12px;
            background: #667eea;
            color: white;
            border: none;
            border-radius: 8px;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.3s ease;
        }

        .refresh-btn:hover {
            background: #5568d3;
            transform: translateY(-2px);
        }

        .message {
            margin-top: 20px;
            padding: 15px;
            border-radius: 8px;
            text-align: center;
            font-size: 14px;
            display: none;
        }

        .message.success {
            background: #d4edda;
            color: #155724;
            border: 1px solid #c3e6cb;
            display: block;
        }

        .message.error {
            background: #f8d7da;
            color: #721c24;
            border: 1px solid #f5c6cb;
            display: block;
        }

        .lcd-section {
            background: #f0f0f0;
            padding: 20px;
            border-radius: 15px;
            margin-top: 30px;
        }

        .lcd-title {
            font-weight: 600;
            color: #333;
            margin-bottom: 15px;
            font-size: 16px;
        }

        .lcd-display {
            background: #1a1a1a;
            color: #00ff41;
            padding: 15px;
            border-radius: 8px;
            font-family: 'Courier New', monospace;
            font-size: 14px;
            line-height: 1.8;
            margin-bottom: 15px;
            min-height: 50px;
            text-align: center;
            border: 2px solid #00ff41;
        }

        .lcd-display .line {
            word-wrap: break-word;
            word-break: break-all;
        }

        .lcd-line {
            margin-bottom: 12px;
        }

        .lcd-line label {
            display: block;
            font-size: 12px;
            font-weight: 600;
            color: #555;
            margin-bottom: 5px;
        }

        .lcd-input-group {
            display: flex;
            gap: 8px;
        }

        .lcd-input-group input {
            flex: 1;
            padding: 10px;
            border: 1px solid #ddd;
            border-radius: 6px;
            font-family: 'Courier New', monospace;
            font-size: 14px;
        }

        .lcd-input-group button {
            padding: 10px 16px;
            background: #667eea;
            color: white;
            border: none;
            border-radius: 6px;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.3s ease;
        }

        .lcd-input-group button:hover {
            background: #5568d3;
            transform: translateY(-2px);
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>Arduino Controller</h1>

        <div class="status-bar">
            <span class="status-indicator connected" id="statusIndicator"></span>
            <span class="status-text" id="statusText">Connected</span>
        </div>

        <div class="pins-grid">
            <div class="pin-control">
                <div class="pin-name">Pin 13</div>
                <div class="pin-status" id="pin13-status">Loading...</div>
                <div class="button-group">
                    <button class="btn-on" onclick="controlPin(13, 'on')">ON</button>
                    <button class="btn-off" onclick="controlPin(13, 'off')">OFF</button>
                </div>
            </div>

            <div class="pin-control">
                <div class="pin-name">Pin 8</div>
                <div class="pin-status" id="pin8-status">Loading...</div>
                <div class="button-group">
                    <button class="btn-on" onclick="controlPin(8, 'on')">ON</button>
                    <button class="btn-off" onclick="controlPin(8, 'off')">OFF</button>
                </div>
            </div>
        </div>

        <div class="lcd-section">
            <div class="lcd-title">LCD Display Control</div>

            <div class="lcd-display">
                <div class="line" id="lcd-line0">Input Text:</div>
                <div class="line" id="lcd-line1">                </div>
            </div>

            <div class="lcd-line">
                <label>Line 1 (top)</label>
                <div class="lcd-input-group">
                    <input type="text" id="lcd0-input" maxlength="16" placeholder="Enter text (max 16 chars)">
                    <button onclick="sendLcdText(0)">Send</button>
                </div>
            </div>

            <div class="lcd-line">
                <label>Line 2 (bottom)</label>
                <div class="lcd-input-group">
                    <input type="text" id="lcd1-input" maxlength="16" placeholder="Enter text (max 16 chars)">
                    <button onclick="sendLcdText(1)">Send</button>
                </div>
            </div>
        </div>

        <div class="message" id="message"></div>
    </div>

    <script>
        function showMessage(text, type) {
            const msgEl = document.getElementById('message');
            msgEl.textContent = text;
            msgEl.className = 'message ' + type;
            setTimeout(() => {
                msgEl.className = 'message';
            }, 3000);
        }

        function updateStatus() {
            fetch('/api/status')
                .then(r => r.json())
                .then(data => {
                    if (data.success) {
                        const status = data.response;
                        const parts = status.split(',');
                        const pin13 = parts[0].split(':')[1];
                        const pin8 = parts[1].split(':')[1];

                        document.getElementById('pin13-status').textContent = 'Status: ' + pin13;
                        document.getElementById('pin8-status').textContent = 'Status: ' + pin8;
                    }

                    // Update connection status
                    fetch('/api/health')
                        .then(r => r.json())
                        .then(health => {
                            const indicator = document.getElementById('statusIndicator');
                            const text = document.getElementById('statusText');
                            if (health.arduino_connected) {
                                indicator.className = 'status-indicator connected';
                                text.textContent = 'Connected';
                            } else {
                                indicator.className = 'status-indicator disconnected';
                                text.textContent = 'Disconnected';
                            }
                        });
                })
                .catch(() => {
                    document.getElementById('pin13-status').textContent = 'Error';
                    document.getElementById('pin8-status').textContent = 'Error';
                });
        }

        function controlPin(pin, state) {
            const url = `/api/pin/${pin}/${state}`;
            fetch(url)
                .then(r => r.json())
                .then(data => {
                    if (data.success) {
                        showMessage(`Pin ${pin} turned ${state.toUpperCase()}`, 'success');
                        setTimeout(updateStatus, 100);
                    } else {
                        showMessage('Error: ' + data.error, 'error');
                    }
                })
                .catch(e => {
                    showMessage('Connection error', 'error');
                });
        }

        function sendLcdText(line) {
            const inputId = `lcd${line}-input`;
            const input = document.getElementById(inputId);
            const text = input.value.trim();

            if (!text) {
                showMessage('Please enter text', 'error');
                return;
            }

            const url = `/api/lcd/${line}?text=${encodeURIComponent(text)}`;
            fetch(url)
                .then(r => r.json())
                .then(data => {
                    if (data.success) {
                        showMessage(`LCD line ${line + 1} updated`, 'success');
                        document.getElementById(`lcd-line${line}`).textContent = text;
                        input.value = '';
                    } else {
                        showMessage('Error: ' + data.error, 'error');
                    }
                })
                .catch(e => {
                    showMessage('Connection error', 'error');
                });
        }

        // Initial load and periodic updates
        updateStatus();
        setInterval(updateStatus, 3000);
    </script>
</body>
</html>
"""

@app.route('/')
def index():
    """Serve the web interface"""
    return render_template_string(HTML_TEMPLATE)

if __name__ == '__main__':
    print("Arduino Controller Backend")
    print("==========================")

    if connect_arduino():
        print("Starting Flask server on 0.0.0.0:5000")
        app.run(host='0.0.0.0', port=5000, debug=False)
    else:
        print("Failed to connect to Arduino. Please check the connection.")
        exit(1)
