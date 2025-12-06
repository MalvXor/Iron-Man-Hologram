# 🦾 Iron Man Hologram Interface

A real-time 3D hand-tracking system that lets you manipulate 3D objects using your webcam and hand gestures, inspired by Iron Man's JARVIS hologram interface.

![Iron Man Hologram Interface](https://img.shields.io/badge/Status-Ready-green) ![Python](https://img.shields.io/badge/Python-3.8+-blue) ![Three.js](https://img.shields.io/badge/Three.js-r128-orange)

## 📸 Demo

<div align="center">
  <img src="images/interface_demo.png" alt="Iron Man Hologram Interface" width="700"/>
  <p><em>JARVIS-style hologram interface with real-time 3D object manipulation</em></p>
</div>

### 🎮 Gesture Control

<div align="center">
  <img src="images/gesture_control.png" alt="Gesture Control Demo" width="600"/>
  <p><em>Real-time hand tracking with MediaPipe detecting finger landmarks</em></p>
</div>

### 🏗️ System Architecture

<div align="center">
  <img src="images/architecture.png" alt="System Architecture" width="600"/>
  <p><em>Data flow from webcam through Python backend to Three.js frontend</em></p>
</div>

---

## 🎯 Features

- **Real-time Hand Tracking** - Uses MediaPipe for accurate hand detection
- **Gesture Recognition** - Open/closed hand, rotation, scaling, and position control
- **3D Hologram Visualization** - Three.js powered futuristic interface
- **WebSocket Communication** - Low-latency data streaming
- **Iron Man UI Theme** - Dark JARVIS-inspired design with glowing effects
- **Smooth Animations** - EMA filtering and lerp interpolation

## 📁 Project Structure

```
iron-man-hologram/
├── backend/
│   ├── hand_tracking.py    # Hand detection with MediaPipe/YOLO
│   ├── gestures.py         # Gesture recognition logic
│   └── server.py           # WebSocket server
├── frontend/
│   ├── index.html          # Main HTML with HUD layout
│   ├── main.js             # Three.js scene & WebSocket client
│   └── style.css           # JARVIS-themed styling
├── requirements.txt        # Python dependencies
└── README.md               # This file
```

## 🚀 Quick Start

### Prerequisites

- Python 3.8 or higher
- Webcam
- Modern web browser (Chrome, Firefox, Edge)

### Installation

1. **Clone/Navigate to the project folder:**
   ```bash
   cd iron-man-hologram
   ```

2. **Create a virtual environment (recommended):**
   ```bash
   python -m venv venv
   
   # Windows
   venv\Scripts\activate
   
   # macOS/Linux
   source venv/bin/activate
   ```

3. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

### Running the Application

**Step 1: Start the Python backend**
```bash
cd backend
python server.py
```

You should see:
```
============================================================
  IRON MAN HOLOGRAM INTERFACE
  WebSocket Server
============================================================

✓ MediaPipe Hands initialized
✓ Camera 0 started
✓ Starting WebSocket server on ws://localhost:8765

Waiting for browser connection...
```

**Step 2: Open the frontend**
- Open `frontend/index.html` in your web browser
- Or use a local server:
  ```bash
  cd frontend
  python -m http.server 8000
  # Then open http://localhost:8000
  ```

**Step 3: Start controlling!**
- Position your hands in front of the webcam
- Close your fist to start manipulating the object
- See the controls section below

## 🎮 Gesture Controls

| Gesture | Action |
|---------|--------|
| **✊ Close Fist** | Activate manipulation mode (grabbing) |
| **🖐️ Open Hand** | Release / stop manipulating |
| **↔️ One Hand Left/Right** | Rotate object on Y-axis |
| **↕️ One Hand Up/Down** | Rotate object on X-axis |
| **🤲 Two Hands Apart** | Scale up |
| **🤲 Two Hands Together** | Scale down |
| **➡️ Both Hands Same Direction** | Move object in that direction |

### Keyboard Shortcuts

| Key | Action |
|-----|--------|
| `R` | Reset object position/rotation/scale |
| `N` | Toggle night mode |

## 🔧 Configuration

### Backend Settings (`server.py`)

```python
# Server configuration
host = "localhost"  # Change for network access
port = 8765         # WebSocket port

# Tracking settings (hand_tracking.py)
smoothing_factor = 0.35  # 0-1, lower = smoother
```

### Frontend Settings (`main.js`)

```javascript
const CONFIG = {
    WEBSOCKET_URL: 'ws://localhost:8765',
    RECONNECT_INTERVAL: 3000,
    LERP_FACTOR: 0.1,  // Smoothness (0-1)
};
```

## 🔍 Troubleshooting

### Camera not detected
- Check if another application is using the camera
- Try a different camera index: `tracker.start_camera(1)`

### WebSocket connection fails
- Ensure the Python server is running first
- Check if port 8765 is available
- Verify firewall settings

### Hand detection is jittery
- Improve lighting conditions
- Adjust `smoothing_factor` in `hand_tracking.py`
- Sit at proper distance from camera (30-80cm)

### Low FPS
- Close other applications using the camera
- Reduce camera resolution in `hand_tracking.py`
- Check CPU usage

## 📊 Performance Tips

1. **Good Lighting** - Ensure even lighting on your hands
2. **Plain Background** - Solid backgrounds improve detection
3. **Camera Distance** - Keep hands 30-80cm from camera
4. **Hand Visibility** - Keep hands fully visible in frame
5. **Smooth Movements** - Slow, deliberate movements work best

## 🛠️ Dependencies

```
opencv-python>=4.5.0
mediapipe>=0.10.0
websockets>=11.0
numpy>=1.20.0
ultralytics>=8.0.0  # Optional, for YOLO support
```

## 📝 How It Works

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   Webcam    │────▶│   Python    │────▶│  Three.js   │
│   Camera    │     │  Backend    │     │  Frontend   │
└─────────────┘     └─────────────┘     └─────────────┘
                           │
                    ┌──────┴──────┐
                    │             │
              ┌─────▼─────┐ ┌─────▼─────┐
              │  MediaPipe │ │  Gesture  │
              │   Hands    │ │ Processor │
              └───────────┘ └───────────┘
```

1. **Webcam** captures video frames
2. **MediaPipe** detects hand positions and landmarks
3. **Gesture Processor** interprets movements
4. **WebSocket** sends JSON data to browser
5. **Three.js** renders and animates the 3D object

## 🎨 Customization

### Change the 3D Object

In `main.js`, modify `createHologramObject()`:

```javascript
// Use a different geometry
const geometry = new THREE.BoxGeometry(1, 1, 1);  // Cube
// or
const geometry = new THREE.SphereGeometry(1, 32, 32);  // Sphere
// or
const geometry = new THREE.TorusKnotGeometry(0.8, 0.3, 100, 16);  // Torus Knot
```

### Load a GLB Model

Add to `main.js`:
```javascript
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const loader = new GLTFLoader();
loader.load('model.glb', (gltf) => {
    hologramGroup.add(gltf.scene);
});
```

### Change Colors

In `style.css`, modify the CSS variables:
```css
:root {
    --primary-blue: #ff0000;  /* Change to red */
    --accent-orange: #00ff00; /* Change to green */
}
```

## 📄 License

MIT License - Feel free to use and modify!

## 🙏 Acknowledgments

- [MediaPipe](https://mediapipe.dev/) - Hand tracking
- [Three.js](https://threejs.org/) - 3D rendering
- [OpenCV](https://opencv.org/) - Computer vision
- Iron Man / Marvel - UI inspiration

---

**Made with 🦾 for aspiring Tony Starks**
