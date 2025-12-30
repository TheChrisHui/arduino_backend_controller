# Arduino Controller

Remote control your Arduino Uno from your phone via Tailscale.

## Project Structure

```
arduino-controller/
├── arduino/          # Arduino code (copy of your Blink project)
├── backend/          # Python Flask backend server
├── README.md         # This file
```

## Setup

### 1. Arduino Setup
- Upload the modified `arduino/Blink/Blink.ino` to your Arduino Uno using the Arduino IDE
- The code now accepts serial commands while maintaining joystick functionality
- Keep the Arduino connected via USB to your laptop

### 2. Backend Setup

**Install dependencies:**
```bash
cd ~/Code/arduino-controller/backend
pip install -r requirements.txt
```

**Run the server:**
```bash
python3 arduino_server.py
```

The server will automatically find your Arduino and start listening on `0.0.0.0:5000`

## API Endpoints

### Health Check
```
GET /api/health
```
Returns whether the backend is running and connected to Arduino.

### List Available Pins
```
GET /api/pins
```
Returns supported pins and their descriptions.

### Get Pin Status
```
GET /api/status
```
Returns the current state of all pins.

### Control Pins

Turn PIN 13 ON:
```
POST /api/pin/13/on
```

Turn PIN 13 OFF:
```
POST /api/pin/13/off
```

Turn PIN 8 ON:
```
POST /api/pin/8/on
```

Turn PIN 8 OFF:
```
POST /api/pin/8/off
```

## Using with Your Phone via Tailscale

1. **Find your laptop's Tailscale IP:**
   - On your laptop, run: `tailscale ip -4`
   - Note the IP address (e.g., `100.x.x.x`)

2. **From your phone (on Tailscale):**
   - Open a browser and navigate to: `http://100.x.x.x:5000/api/health`
   - You should get a JSON response confirming the connection

3. **Control the Arduino:**
   - `http://100.x.x.x:5000/api/pin/13/on` - Turn LED on
   - `http://100.x.x.x:5000/api/pin/13/off` - Turn LED off
   - `http://100.x.x.x:5000/api/status` - Check pin status

## How It Works

1. **Arduino** listens for serial commands and responds with status
2. **Python Backend** communicates with Arduino via USB serial and exposes HTTP API
3. **Your Phone** (via Tailscale) makes HTTP requests to the backend to control the Arduino

The joystick control still works locally on the Arduino, and remote commands override it temporarily.

## Troubleshooting

- **Arduino not found:** Check USB connection and ensure Arduino IDE drivers are installed
- **Connection refused:** Make sure the backend is running and listening on port 5000
- **No Tailscale access:** Verify both devices are on the same Tailscale network
