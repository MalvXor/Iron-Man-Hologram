/**
 * Iron Man Hologram Interface - Main JavaScript
 * Three.js 3D Scene with WebSocket Hand Tracking Integration
 */

// ============================================
// CONFIGURATION
// ============================================
const CONFIG = {
    WEBSOCKET_URL: 'ws://localhost:8765',
    RECONNECT_INTERVAL: 3000,
    LERP_FACTOR: 0.1,  // Smoothing for animations
    DEBUG_MODE: false
};

// ============================================
// GLOBAL STATE
// ============================================
let scene, camera, renderer;
let hologramObject, hologramGroup;
let particles = [];
let wsConnection = null;
let isConnected = false;
let nightMode = false;
let animationFrameId = null;
let clock = new THREE.Clock();

// Target values for smooth interpolation
let targetState = {
    rotateX: 0,
    rotateY: 0,
    scale: 1,
    posX: 0,
    posY: 0
};

// Current animated values
let currentState = {
    rotateX: 0,
    rotateY: 0,
    scale: 1,
    posX: 0,
    posY: 0
};

// ============================================
// THREE.JS SCENE SETUP
// ============================================
function initScene() {
    // Create scene
    scene = new THREE.Scene();
    scene.background = new THREE.Color(0x0a0a1a);
    scene.fog = new THREE.Fog(0x0a0a1a, 5, 20);

    // Camera setup
    camera = new THREE.PerspectiveCamera(
        75,
        window.innerWidth / window.innerHeight,
        0.1,
        1000
    );
    camera.position.set(0, 0, 5);
    camera.lookAt(0, 0, 0);

    // Renderer setup
    const container = document.getElementById('scene-container');
    renderer = new THREE.WebGLRenderer({
        antialias: true,
        alpha: true
    });
    renderer.setSize(window.innerWidth, window.innerHeight);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    container.appendChild(renderer.domElement);

    // Lighting
    setupLighting();

    // Create hologram object
    createHologramObject();

    // Create particle system
    createParticles();

    // Create grid floor
    createGrid();

    // Handle window resize
    window.addEventListener('resize', onWindowResize);

    console.log('✓ Three.js scene initialized');
}

function setupLighting() {
    // Ambient light
    const ambientLight = new THREE.AmbientLight(0x404040, 0.5);
    scene.add(ambientLight);

    // Main directional light (blue tint for Iron Man feel)
    const mainLight = new THREE.DirectionalLight(0x00d4ff, 1);
    mainLight.position.set(5, 5, 5);
    mainLight.castShadow = true;
    mainLight.shadow.mapSize.width = 1024;
    mainLight.shadow.mapSize.height = 1024;
    scene.add(mainLight);

    // Secondary light (orange/gold accent)
    const accentLight = new THREE.DirectionalLight(0xff6600, 0.5);
    accentLight.position.set(-5, 3, -5);
    scene.add(accentLight);

    // Point light at center (for glow effect)
    const centerGlow = new THREE.PointLight(0x00d4ff, 1, 10);
    centerGlow.position.set(0, 0, 0);
    scene.add(centerGlow);
}

function createHologramObject() {
    // Create a group to hold the hologram
    hologramGroup = new THREE.Group();
    scene.add(hologramGroup);

    // Main geometry - Iron Man style geometric shape
    // Using an icosahedron as the base (feels more futuristic)
    const geometry = new THREE.IcosahedronGeometry(1, 1);

    // Holographic material with glow effect
    const material = new THREE.MeshPhongMaterial({
        color: 0x00d4ff,
        emissive: 0x003344,
        specular: 0xffffff,
        shininess: 100,
        transparent: true,
        opacity: 0.85,
        side: THREE.DoubleSide,
        wireframe: false
    });

    hologramObject = new THREE.Mesh(geometry, material);
    hologramObject.castShadow = true;
    hologramObject.receiveShadow = true;
    hologramGroup.add(hologramObject);

    // Wireframe overlay (gives holographic feel)
    const wireframeMaterial = new THREE.MeshBasicMaterial({
        color: 0x00ffff,
        wireframe: true,
        transparent: true,
        opacity: 0.3
    });
    const wireframe = new THREE.Mesh(geometry.clone(), wireframeMaterial);
    wireframe.scale.set(1.02, 1.02, 1.02);
    hologramGroup.add(wireframe);

    // Outer glow ring
    const ringGeometry = new THREE.TorusGeometry(1.5, 0.02, 16, 100);
    const ringMaterial = new THREE.MeshBasicMaterial({
        color: 0x00d4ff,
        transparent: true,
        opacity: 0.5
    });
    const ring1 = new THREE.Mesh(ringGeometry, ringMaterial);
    ring1.rotation.x = Math.PI / 2;
    hologramGroup.add(ring1);

    const ring2 = new THREE.Mesh(ringGeometry.clone(), ringMaterial.clone());
    ring2.rotation.y = Math.PI / 2;
    hologramGroup.add(ring2);

    console.log('✓ Hologram object created');
}

function createParticles() {
    const particleCount = 500;
    const geometry = new THREE.BufferGeometry();
    const positions = new Float32Array(particleCount * 3);

    for (let i = 0; i < particleCount * 3; i += 3) {
        positions[i] = (Math.random() - 0.5) * 15;
        positions[i + 1] = (Math.random() - 0.5) * 15;
        positions[i + 2] = (Math.random() - 0.5) * 15;
    }

    geometry.setAttribute('position', new THREE.BufferAttribute(positions, 3));

    const material = new THREE.PointsMaterial({
        color: 0x00d4ff,
        size: 0.05,
        transparent: true,
        opacity: 0.6,
        blending: THREE.AdditiveBlending
    });

    const particleSystem = new THREE.Points(geometry, material);
    scene.add(particleSystem);
    particles.push(particleSystem);
}

function createGrid() {
    // Create a futuristic grid floor
    const gridHelper = new THREE.GridHelper(20, 40, 0x00d4ff, 0x003366);
    gridHelper.position.y = -3;
    gridHelper.material.opacity = 0.3;
    gridHelper.material.transparent = true;
    scene.add(gridHelper);
}

// ============================================
// WEBSOCKET CONNECTION
// ============================================
function connectWebSocket() {
    console.log('Attempting WebSocket connection...');

    try {
        wsConnection = new WebSocket(CONFIG.WEBSOCKET_URL);

        wsConnection.onopen = () => {
            console.log('✓ WebSocket connected');
            isConnected = true;
            updateConnectionStatus(true);
            hideLoadingOverlay();
        };

        wsConnection.onclose = () => {
            console.log('✗ WebSocket disconnected');
            isConnected = false;
            updateConnectionStatus(false);

            // Attempt reconnection
            setTimeout(connectWebSocket, CONFIG.RECONNECT_INTERVAL);
        };

        wsConnection.onerror = (error) => {
            console.error('WebSocket error:', error);
        };

        wsConnection.onmessage = (event) => {
            handleWebSocketMessage(event.data);
        };

    } catch (error) {
        console.error('Failed to create WebSocket:', error);
        setTimeout(connectWebSocket, CONFIG.RECONNECT_INTERVAL);
    }
}

function handleWebSocketMessage(data) {
    try {
        const message = JSON.parse(data);

        if (message.type === 'connected') {
            console.log('Server greeting:', message.message);
            return;
        }

        if (message.type === 'gesture') {
            // Update target state for interpolation
            targetState.rotateX = message.rotateX;
            targetState.rotateY = message.rotateY;
            targetState.scale = message.scale;
            targetState.posX = message.posX;
            targetState.posY = message.posY;

            // Update HUD
            updateHUD(message);
        }

    } catch (error) {
        console.error('Failed to parse message:', error);
    }
}

function sendMessage(data) {
    if (wsConnection && wsConnection.readyState === WebSocket.OPEN) {
        wsConnection.send(JSON.stringify(data));
    }
}

// ============================================
// UI UPDATES
// ============================================
function updateConnectionStatus(connected) {
    const statusEl = document.getElementById('connection-status');
    if (connected) {
        statusEl.textContent = 'ONLINE';
        statusEl.className = 'value connected';
    } else {
        statusEl.textContent = 'OFFLINE';
        statusEl.className = 'value disconnected';
    }
}

function updateHUD(data) {
    // Update FPS
    document.getElementById('fps-display').textContent = data.fps || 0;

    // Update gesture values
    document.getElementById('rotate-x').textContent = data.rotateX.toFixed(2);
    document.getElementById('rotate-y').textContent = data.rotateY.toFixed(2);
    document.getElementById('scale-value').textContent = data.scale.toFixed(2);
    document.getElementById('position-value').textContent =
        `(${data.posX.toFixed(2)}, ${data.posY.toFixed(2)})`;
    document.getElementById('grab-mode').textContent = data.grabMode.toUpperCase();

    // Update hand indicators
    updateHandIndicator('left', data.leftHandDetected, data.grabMode);
    updateHandIndicator('right', data.rightHandDetected, data.grabMode);

    // Pulse effect when grabbing
    if (data.isGrabbing) {
        hologramObject.material.emissive.setHex(0x005566);
    } else {
        hologramObject.material.emissive.setHex(0x003344);
    }
}

function updateHandIndicator(hand, detected, grabMode) {
    const indicator = document.getElementById(`${hand}-hand-indicator`);
    const status = document.getElementById(`${hand}-hand-status`);

    if (detected) {
        indicator.classList.add('detected');
        const isGrabbing = grabMode === hand || grabMode === 'both';
        status.textContent = isGrabbing ? 'GRABBING' : 'DETECTED';
        if (isGrabbing) {
            indicator.classList.add('grabbing');
        } else {
            indicator.classList.remove('grabbing');
        }
    } else {
        indicator.classList.remove('detected', 'grabbing');
        status.textContent = 'NOT DETECTED';
    }
}

function hideLoadingOverlay() {
    const overlay = document.getElementById('loading-overlay');
    overlay.style.opacity = '0';
    setTimeout(() => {
        overlay.style.display = 'none';
    }, 500);
}

// ============================================
// ANIMATION & RENDERING
// ============================================
function animate() {
    animationFrameId = requestAnimationFrame(animate);

    const delta = clock.getDelta();
    const time = clock.getElapsedTime();

    // Smooth interpolation (lerp) to target values
    currentState.rotateX += (targetState.rotateX - currentState.rotateX) * CONFIG.LERP_FACTOR;
    currentState.rotateY += (targetState.rotateY - currentState.rotateY) * CONFIG.LERP_FACTOR;
    currentState.scale += (targetState.scale - currentState.scale) * CONFIG.LERP_FACTOR;
    currentState.posX += (targetState.posX - currentState.posX) * CONFIG.LERP_FACTOR;
    currentState.posY += (targetState.posY - currentState.posY) * CONFIG.LERP_FACTOR;

    // Apply transformations to hologram
    // ROTATION: Apply accumulated rotation from hand tracking
    hologramGroup.rotation.x = currentState.rotateX;
    hologramGroup.rotation.y = currentState.rotateY;

    // SCALE: Apply scale from hand distance
    hologramGroup.scale.setScalar(currentState.scale);

    // POSITION: Apply position from both hands movement
    hologramGroup.position.x = currentState.posX;
    hologramGroup.position.y = currentState.posY;

    // Idle animation when not connected
    if (!isConnected) {
        hologramGroup.rotation.y += delta * 0.5;
        hologramGroup.position.y = Math.sin(time * 2) * 0.1;
    }

    // Rotate the rings independently for visual interest
    if (hologramGroup.children.length > 2) {
        hologramGroup.children[2].rotation.z += delta * 0.5;
        hologramGroup.children[3].rotation.x += delta * 0.3;
    }

    // Animate particles
    particles.forEach(ps => {
        ps.rotation.y += delta * 0.05;
    });

    // Render
    renderer.render(scene, camera);
}

// ============================================
// EVENT HANDLERS
// ============================================
function onWindowResize() {
    camera.aspect = window.innerWidth / window.innerHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(window.innerWidth, window.innerHeight);
}

function setupEventListeners() {
    // Night mode toggle
    document.getElementById('night-mode-btn').addEventListener('click', () => {
        nightMode = !nightMode;
        document.body.classList.toggle('night-mode', nightMode);

        if (nightMode) {
            scene.background = new THREE.Color(0x000000);
            scene.fog = new THREE.Fog(0x000000, 5, 20);
        } else {
            scene.background = new THREE.Color(0x0a0a1a);
            scene.fog = new THREE.Fog(0x0a0a1a, 5, 20);
        }
    });

    // Reset button
    document.getElementById('reset-btn').addEventListener('click', () => {
        resetHologram();
        sendMessage({ type: 'reset' });
    });

    // Keyboard controls
    document.addEventListener('keydown', (e) => {
        switch (e.key.toLowerCase()) {
            case 'r':
                resetHologram();
                sendMessage({ type: 'reset' });
                break;
            case 'n':
                document.getElementById('night-mode-btn').click();
                break;
        }
    });
}

function resetHologram() {
    targetState = {
        rotateX: 0,
        rotateY: 0,
        scale: 1,
        posX: 0,
        posY: 0
    };
    console.log('Hologram reset');
}

// ============================================
// INITIALIZATION
// ============================================
function init() {
    console.log('🚀 Initializing Iron Man Hologram Interface...');

    // Initialize Three.js scene
    initScene();

    // Setup UI event listeners
    setupEventListeners();

    // Connect to WebSocket server
    connectWebSocket();

    // Start animation loop
    animate();

    console.log('✓ Initialization complete');
}

// Start when DOM is ready
document.addEventListener('DOMContentLoaded', init);
