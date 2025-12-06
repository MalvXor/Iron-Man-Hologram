"""
WebSocket Server
Iron Man Hologram Interface - Communication Layer

This module provides the WebSocket server that streams hand tracking
and gesture data to the Three.js frontend in real-time.
"""

import asyncio
import json
import signal
import sys
from typing import Set
import cv2

try:
    import websockets
    from websockets.server import WebSocketServerProtocol
except ImportError:
    print("websockets not installed. Run: pip install websockets")
    sys.exit(1)

from hand_tracking import HandTracker
from gestures import GestureProcessor


class HologramServer:
    """
    WebSocket server that streams gesture data to connected clients.
    """
    
    def __init__(self, host: str = "localhost", port: int = 8765):
        """
        Initialize the server.
        
        Args:
            host: Server hostname
            port: Server port
        """
        self.host = host
        self.port = port
        self.clients: Set[WebSocketServerProtocol] = set()
        self.running = False
        
        # Initialize tracking components
        self.tracker = HandTracker(use_mediapipe=True, smoothing_factor=0.35)
        self.gesture_processor = GestureProcessor()
        
        # Display settings
        self.show_preview = True
        
    async def register(self, websocket: WebSocketServerProtocol):
        """Register a new client connection."""
        self.clients.add(websocket)
        print(f"✓ Client connected. Total clients: {len(self.clients)}")
        
    async def unregister(self, websocket: WebSocketServerProtocol):
        """Unregister a client connection."""
        self.clients.discard(websocket)
        print(f"✗ Client disconnected. Total clients: {len(self.clients)}")
        
    async def broadcast(self, message: str):
        """Broadcast a message to all connected clients."""
        if self.clients:
            await asyncio.gather(
                *[client.send(message) for client in self.clients],
                return_exceptions=True
            )
            
    async def handle_client(self, websocket):
        """Handle individual client connections."""
        await self.register(websocket)
        try:
            # Send initial connection confirmation
            await websocket.send(json.dumps({
                'type': 'connected',
                'message': 'Iron Man Hologram Interface Connected'
            }))
            
            # Keep connection alive and handle incoming messages
            async for message in websocket:
                try:
                    data = json.loads(message)
                    if data.get('type') == 'reset':
                        self.gesture_processor.reset()
                        await websocket.send(json.dumps({
                            'type': 'reset_confirmed'
                        }))
                except json.JSONDecodeError:
                    pass
                    
        except websockets.exceptions.ConnectionClosed:
            pass
        finally:
            await self.unregister(websocket)
            
    async def tracking_loop(self):
        """Main loop that processes frames and broadcasts data."""
        target_fps = 30
        frame_time = 1.0 / target_fps
        
        while self.running:
            start_time = asyncio.get_event_loop().time()
            
            # Process frame
            tracking_data = self.tracker.process_frame()
            
            if tracking_data:
                # Generate gesture commands
                gesture_data = self.gesture_processor.process(tracking_data)
                
                # Add FPS info
                gesture_data['fps'] = tracking_data.get('fps', 0)
                gesture_data['type'] = 'gesture'
                
                # Add hand presence info
                gesture_data['leftHandDetected'] = tracking_data['left_hand'] is not None
                gesture_data['rightHandDetected'] = tracking_data['right_hand'] is not None
                
                # Broadcast to all clients
                await self.broadcast(json.dumps(gesture_data))
                
                # Show preview window
                if self.show_preview:
                    frame = self.tracker.draw_debug_info(
                        tracking_data['frame'], tracking_data
                    )
                    
                    # Add gesture info to frame
                    cv2.putText(frame, f"Grab: {gesture_data['grabMode']}", 
                               (10, 120), cv2.FONT_HERSHEY_SIMPLEX, 
                               0.6, (255, 255, 0), 2)
                    cv2.putText(frame, f"Scale: {gesture_data['scale']:.2f}", 
                               (10, 145), cv2.FONT_HERSHEY_SIMPLEX, 
                               0.6, (255, 255, 0), 2)
                    cv2.putText(frame, f"Rot: ({gesture_data['rotateX']:.1f}, {gesture_data['rotateY']:.1f})", 
                               (10, 170), cv2.FONT_HERSHEY_SIMPLEX, 
                               0.6, (255, 255, 0), 2)
                               
                    cv2.imshow('Iron Man - Hand Tracking', frame)
                    
                    key = cv2.waitKey(1) & 0xFF
                    if key == ord('q'):
                        self.running = False
                    elif key == ord('r'):
                        self.gesture_processor.reset()
                        print("Gesture state reset")
                    elif key == ord('h'):
                        self.show_preview = not self.show_preview
                        if not self.show_preview:
                            cv2.destroyAllWindows()
                            
            # Maintain target FPS
            elapsed = asyncio.get_event_loop().time() - start_time
            sleep_time = max(0, frame_time - elapsed)
            await asyncio.sleep(sleep_time)
            
    async def start(self):
        """Start the WebSocket server and tracking loop."""
        print("\n" + "=" * 60)
        print("  IRON MAN HOLOGRAM INTERFACE")
        print("  WebSocket Server")
        print("=" * 60)
        
        # Start camera
        if not self.tracker.start_camera(0):
            print("✗ Failed to start camera!")
            return
            
        self.running = True
        
        print(f"\n✓ Starting WebSocket server on ws://{self.host}:{self.port}")
        print("\nControls (in preview window):")
        print("  Q - Quit")
        print("  R - Reset gestures")
        print("  H - Hide/show preview")
        print("\nWaiting for browser connection...")
        print("-" * 60 + "\n")
        
        # Start WebSocket server
        async with websockets.serve(
            self.handle_client, 
            self.host, 
            self.port,
            ping_interval=20,
            ping_timeout=20
        ):
            # Run tracking loop
            await self.tracking_loop()
            
        # Cleanup
        self.tracker.stop_camera()
        cv2.destroyAllWindows()
        print("\n✓ Server stopped cleanly")


def main():
    """Entry point for the server."""
    server = HologramServer(host="localhost", port=8765)
    
    # Handle Ctrl+C gracefully
    def signal_handler(sig, frame):
        print("\n\nShutting down...")
        server.running = False
        
    signal.signal(signal.SIGINT, signal_handler)
    
    try:
        asyncio.run(server.start())
    except KeyboardInterrupt:
        pass
    except Exception as e:
        print(f"\n✗ Server error: {e}")
        raise


if __name__ == "__main__":
    main()
