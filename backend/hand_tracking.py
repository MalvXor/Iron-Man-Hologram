"""
Hand Tracking Module using YOLO/MediaPipe
Iron Man Hologram Interface - Hand Detection System

This module handles webcam capture, hand detection, and position extraction.
Uses MediaPipe Hands as primary detector (more reliable than YOLO for hands)
with optional YOLO support.
"""

import cv2
import numpy as np
from typing import Optional, Tuple, Dict, List
import time

try:
    import mediapipe as mp
    MEDIAPIPE_AVAILABLE = True
except ImportError:
    MEDIAPIPE_AVAILABLE = False
    print("MediaPipe not installed. Run: pip install mediapipe")

try:
    from ultralytics import YOLO
    YOLO_AVAILABLE = True
except ImportError:
    YOLO_AVAILABLE = False
    print("Ultralytics YOLO not installed. Run: pip install ultralytics")


class HandTracker:
    """
    Hand tracking class using MediaPipe or YOLO for detection.
    Provides smooth tracking with EMA filtering.
    """
    
    def __init__(self, use_mediapipe: bool = True, smoothing_factor: float = 0.3):
        """
        Initialize the hand tracker.
        
        Args:
            use_mediapipe: If True, use MediaPipe. If False, attempt YOLO.
            smoothing_factor: EMA smoothing factor (0-1). Lower = smoother.
        """
        self.use_mediapipe = use_mediapipe and MEDIAPIPE_AVAILABLE
        self.smoothing_factor = smoothing_factor
        
        # Previous positions for smoothing
        self.prev_left_pos: Optional[Tuple[float, float]] = None
        self.prev_right_pos: Optional[Tuple[float, float]] = None
        
        # Hand states
        self.left_hand_open: bool = True
        self.right_hand_open: bool = True
        
        # Initialize detector
        if self.use_mediapipe:
            self._init_mediapipe()
        elif YOLO_AVAILABLE:
            self._init_yolo()
        else:
            raise RuntimeError("No hand detection backend available!")
        
        # Webcam
        self.cap: Optional[cv2.VideoCapture] = None
        self.frame_count = 0
        self.fps = 0
        self.last_fps_time = time.time()
        
    def _init_mediapipe(self):
        """Initialize MediaPipe Hands detector."""
        self.mp_hands = mp.solutions.hands
        self.mp_drawing = mp.solutions.drawing_utils
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=2,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.5
        )
        print("✓ MediaPipe Hands initialized")
        
    def _init_yolo(self):
        """Initialize YOLO hand detector."""
        try:
            # Try to load a hand detection model
            # Users should download a hand detection model
            self.yolo_model = YOLO('yolov8n.pt')  # Fallback to general model
            print("✓ YOLO initialized (using general model)")
            print("  For better results, use a hand-specific YOLO model")
        except Exception as e:
            print(f"YOLO init failed: {e}")
            raise
            
    def start_camera(self, camera_index: int = 0) -> bool:
        """
        Start the webcam capture.
        
        Args:
            camera_index: Camera device index (0 for default webcam)
            
        Returns:
            True if camera started successfully
        """
        self.cap = cv2.VideoCapture(camera_index)
        if not self.cap.isOpened():
            print(f"✗ Failed to open camera {camera_index}")
            return False
            
        # Set camera properties for better performance
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        self.cap.set(cv2.CAP_PROP_FPS, 30)
        
        print(f"✓ Camera {camera_index} started")
        return True
        
    def stop_camera(self):
        """Release the webcam."""
        if self.cap:
            self.cap.release()
            self.cap = None
            print("✓ Camera stopped")
            
    def _smooth_position(self, current: Tuple[float, float], 
                         previous: Optional[Tuple[float, float]]) -> Tuple[float, float]:
        """
        Apply EMA smoothing to position.
        
        Args:
            current: Current position (x, y)
            previous: Previous smoothed position
            
        Returns:
            Smoothed position
        """
        if previous is None:
            return current
            
        alpha = self.smoothing_factor
        smoothed_x = alpha * current[0] + (1 - alpha) * previous[0]
        smoothed_y = alpha * current[1] + (1 - alpha) * previous[1]
        
        return (smoothed_x, smoothed_y)
        
    def _calculate_hand_openness(self, landmarks, handedness: str) -> bool:
        """
        Determine if hand is open or closed based on finger positions.
        
        Uses the distance between fingertips and palm center.
        Open hand = fingers extended, Closed = fingers curled (fist)
        
        Args:
            landmarks: MediaPipe hand landmarks
            handedness: 'Left' or 'Right'
            
        Returns:
            True if hand is open, False if closed (fist)
        """
        if not landmarks:
            return True
            
        # Key landmark indices
        WRIST = 0
        THUMB_TIP = 4
        INDEX_TIP = 8
        MIDDLE_TIP = 12
        RING_TIP = 16
        PINKY_TIP = 20
        
        INDEX_MCP = 5
        MIDDLE_MCP = 9
        RING_MCP = 13
        PINKY_MCP = 17
        
        # Calculate average fingertip distance from MCP joints
        tips = [INDEX_TIP, MIDDLE_TIP, RING_TIP, PINKY_TIP]
        mcps = [INDEX_MCP, MIDDLE_MCP, RING_MCP, PINKY_MCP]
        
        total_extension = 0
        for tip_idx, mcp_idx in zip(tips, mcps):
            tip = landmarks.landmark[tip_idx]
            mcp = landmarks.landmark[mcp_idx]
            wrist = landmarks.landmark[WRIST]
            
            # Distance from fingertip to MCP
            tip_to_mcp = np.sqrt((tip.x - mcp.x)**2 + (tip.y - mcp.y)**2)
            # Distance from MCP to wrist (for normalization)
            mcp_to_wrist = np.sqrt((mcp.x - wrist.x)**2 + (mcp.y - wrist.y)**2)
            
            if mcp_to_wrist > 0:
                total_extension += tip_to_mcp / mcp_to_wrist
                
        avg_extension = total_extension / 4
        
        # Threshold: if fingers are extended beyond 0.7 ratio, hand is open
        return avg_extension > 0.7
        
    def detect_hands_mediapipe(self, frame: np.ndarray) -> Dict:
        """
        Detect hands using MediaPipe.
        
        Args:
            frame: BGR image from webcam
            
        Returns:
            Dictionary with hand positions and states
        """
        # Convert BGR to RGB
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.hands.process(rgb_frame)
        
        left_hand = None
        right_hand = None
        left_open = True
        right_open = True
        
        if results.multi_hand_landmarks and results.multi_handedness:
            for hand_landmarks, handedness in zip(
                results.multi_hand_landmarks, 
                results.multi_handedness
            ):
                # Get hand label (MediaPipe mirrors, so we flip)
                label = handedness.classification[0].label
                
                # Calculate hand center (average of all landmarks)
                x_coords = [lm.x for lm in hand_landmarks.landmark]
                y_coords = [lm.y for lm in hand_landmarks.landmark]
                center_x = sum(x_coords) / len(x_coords)
                center_y = sum(y_coords) / len(y_coords)
                
                # Normalize to -1 to 1 range (center of frame = 0)
                norm_x = (center_x - 0.5) * 2
                norm_y = -(center_y - 0.5) * 2  # Flip Y so up is positive
                
                # Determine if hand is open
                is_open = self._calculate_hand_openness(hand_landmarks, label)
                
                # Note: MediaPipe labels are mirrored
                if label == 'Right':  # Actually left hand in mirror view
                    left_hand = (norm_x, norm_y)
                    left_open = is_open
                else:  # Actually right hand
                    right_hand = (norm_x, norm_y)
                    right_open = is_open
                    
                # Draw landmarks on frame
                self.mp_drawing.draw_landmarks(
                    frame, hand_landmarks, self.mp_hands.HAND_CONNECTIONS
                )
                
        # Apply smoothing
        if left_hand:
            left_hand = self._smooth_position(left_hand, self.prev_left_pos)
            self.prev_left_pos = left_hand
        if right_hand:
            right_hand = self._smooth_position(right_hand, self.prev_right_pos)
            self.prev_right_pos = right_hand
            
        self.left_hand_open = left_open
        self.right_hand_open = right_open
        
        return {
            'left_hand': left_hand,
            'right_hand': right_hand,
            'left_open': left_open,
            'right_open': right_open,
            'frame': frame
        }
        
    def detect_hands_yolo(self, frame: np.ndarray) -> Dict:
        """
        Detect hands using YOLO (fallback method).
        
        Note: Standard YOLO models detect 'person' not hands specifically.
        For hand detection, use a custom trained hand model.
        """
        results = self.yolo_model(frame, verbose=False)
        
        # This is a placeholder - real implementation needs hand-specific model
        return {
            'left_hand': None,
            'right_hand': None,
            'left_open': True,
            'right_open': True,
            'frame': frame
        }
        
    def get_frame(self) -> Optional[np.ndarray]:
        """
        Capture a frame from the webcam.
        
        Returns:
            BGR image or None if capture failed
        """
        if not self.cap:
            return None
            
        ret, frame = self.cap.read()
        if not ret:
            return None
            
        # Flip horizontally for mirror effect
        frame = cv2.flip(frame, 1)
        
        # Update FPS counter
        self.frame_count += 1
        current_time = time.time()
        if current_time - self.last_fps_time >= 1.0:
            self.fps = self.frame_count
            self.frame_count = 0
            self.last_fps_time = current_time
            
        return frame
        
    def process_frame(self) -> Optional[Dict]:
        """
        Capture and process a single frame.
        
        Returns:
            Dictionary with detection results or None
        """
        frame = self.get_frame()
        if frame is None:
            return None
            
        if self.use_mediapipe:
            result = self.detect_hands_mediapipe(frame)
        else:
            result = self.detect_hands_yolo(frame)
            
        result['fps'] = self.fps
        return result
        
    def draw_debug_info(self, frame: np.ndarray, data: Dict) -> np.ndarray:
        """
        Draw debug information on the frame.
        
        Args:
            frame: Image to draw on
            data: Detection data
            
        Returns:
            Annotated frame
        """
        h, w = frame.shape[:2]
        
        # Draw FPS
        cv2.putText(frame, f"FPS: {data.get('fps', 0)}", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        
        # Draw hand positions
        if data['left_hand']:
            lx, ly = data['left_hand']
            px = int((lx / 2 + 0.5) * w)
            py = int((-ly / 2 + 0.5) * h)
            color = (0, 255, 0) if data['left_open'] else (0, 0, 255)
            cv2.circle(frame, (px, py), 15, color, -1)
            status = "OPEN" if data['left_open'] else "CLOSED"
            cv2.putText(frame, f"L: {status}", (10, 60),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
            
        if data['right_hand']:
            rx, ry = data['right_hand']
            px = int((rx / 2 + 0.5) * w)
            py = int((-ry / 2 + 0.5) * h)
            color = (0, 255, 0) if data['right_open'] else (0, 0, 255)
            cv2.circle(frame, (px, py), 15, color, -1)
            status = "OPEN" if data['right_open'] else "CLOSED"
            cv2.putText(frame, f"R: {status}", (10, 90),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
            
        return frame


def main():
    """Test the hand tracker independently."""
    print("=" * 50)
    print("Iron Man Hand Tracker - Test Mode")
    print("=" * 50)
    
    tracker = HandTracker(use_mediapipe=True, smoothing_factor=0.4)
    
    if not tracker.start_camera(0):
        print("Failed to start camera!")
        return
        
    print("\nControls:")
    print("  Q - Quit")
    print("  S - Toggle smoothing")
    print("\nStarting detection loop...\n")
    
    try:
        while True:
            data = tracker.process_frame()
            if data is None:
                continue
                
            frame = tracker.draw_debug_info(data['frame'], data)
            
            # Show frame
            cv2.imshow('Hand Tracker - Iron Man Interface', frame)
            
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('s'):
                # Toggle smoothing
                if tracker.smoothing_factor > 0.1:
                    tracker.smoothing_factor = 0.1
                    print("Smoothing: HIGH")
                else:
                    tracker.smoothing_factor = 0.5
                    print("Smoothing: LOW")
                    
    finally:
        tracker.stop_camera()
        cv2.destroyAllWindows()
        print("\nHand tracker stopped.")


if __name__ == "__main__":
    main()
