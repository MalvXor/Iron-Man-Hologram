"""
Gesture Recognition Module
Iron Man Hologram Interface - Gesture Processing

This module interprets hand positions and states to generate
3D manipulation commands (rotation, scale, position).
"""

import math
from typing import Optional, Tuple, Dict
from dataclasses import dataclass


@dataclass
class GestureState:
    """Stores the current gesture interpretation state."""
    rotate_x: float = 0.0
    rotate_y: float = 0.0
    scale: float = 1.0
    pos_x: float = 0.0
    pos_y: float = 0.0
    is_grabbing: bool = False


class GestureProcessor:
    """
    Processes hand tracking data to generate 3D manipulation commands.
    
    Gestures:
    - Single hand movement: Rotation
    - Two hands distance: Scale
    - Two hands same direction: Position
    - Closed fist: Grab/activate manipulation
    """
    
    def __init__(self):
        # Previous positions for delta calculation
        self.prev_left: Optional[Tuple[float, float]] = None
        self.prev_right: Optional[Tuple[float, float]] = None
        
        # Accumulated state
        self.total_rotate_x = 0.0
        self.total_rotate_y = 0.0
        self.total_scale = 1.0
        self.total_pos_x = 0.0
        self.total_pos_y = 0.0
        
        # Previous distance for scale
        self.prev_distance: Optional[float] = None
        
        # Sensitivity settings
        self.rotation_sensitivity = 2.0
        self.scale_sensitivity = 1.5
        self.position_sensitivity = 1.0
        
        # State
        self.is_grabbing = False
        self.grab_mode = 'none'  # 'left', 'right', 'both', 'none'
        
    def calculate_rotation(self, hand_pos: Tuple[float, float], 
                          prev_pos: Optional[Tuple[float, float]]) -> Tuple[float, float]:
        """
        Calculate rotation deltas from single hand movement.
        
        Moving hand left/right → Y-axis rotation
        Moving hand up/down → X-axis rotation
        
        Args:
            hand_pos: Current hand position (x, y) in -1 to 1 range
            prev_pos: Previous hand position
            
        Returns:
            (rotate_x_delta, rotate_y_delta) in radians
        """
        if prev_pos is None:
            return (0.0, 0.0)
            
        dx = hand_pos[0] - prev_pos[0]
        dy = hand_pos[1] - prev_pos[1]
        
        # Horizontal movement → Y rotation
        rotate_y = dx * self.rotation_sensitivity
        
        # Vertical movement → X rotation
        rotate_x = -dy * self.rotation_sensitivity
        
        return (rotate_x, rotate_y)
        
    def calculate_scale(self, left_pos: Tuple[float, float], 
                       right_pos: Tuple[float, float]) -> float:
        """
        Calculate scale factor from distance between two hands.
        
        Hands apart = scale up
        Hands together = scale down
        
        Args:
            left_pos: Left hand position
            right_pos: Right hand position
            
        Returns:
            Scale delta multiplier (e.g., 1.1 for 10% scale up)
        """
        current_distance = math.sqrt(
            (left_pos[0] - right_pos[0])**2 + 
            (left_pos[1] - right_pos[1])**2
        )
        
        if self.prev_distance is None:
            self.prev_distance = current_distance
            return 1.0
            
        # Calculate scale change
        if self.prev_distance > 0.01:
            scale_delta = current_distance / self.prev_distance
        else:
            scale_delta = 1.0
            
        self.prev_distance = current_distance
        
        # Apply sensitivity and clamp
        scale_delta = 1.0 + (scale_delta - 1.0) * self.scale_sensitivity
        scale_delta = max(0.9, min(1.1, scale_delta))  # Limit change per frame
        
        return scale_delta
        
    def calculate_position(self, left_pos: Tuple[float, float], 
                          right_pos: Tuple[float, float],
                          prev_left: Optional[Tuple[float, float]],
                          prev_right: Optional[Tuple[float, float]]) -> Tuple[float, float]:
        """
        Calculate position delta when both hands move in same direction.
        
        Args:
            left_pos: Current left hand position
            right_pos: Current right hand position
            prev_left: Previous left hand position
            prev_right: Previous right hand position
            
        Returns:
            (pos_x_delta, pos_y_delta)
        """
        if prev_left is None or prev_right is None:
            return (0.0, 0.0)
            
        # Calculate individual hand deltas
        left_dx = left_pos[0] - prev_left[0]
        left_dy = left_pos[1] - prev_left[1]
        right_dx = right_pos[0] - prev_right[0]
        right_dy = right_pos[1] - prev_right[1]
        
        # Check if hands are moving in the same direction
        # Using dot product to determine alignment
        dot_x = left_dx * right_dx
        dot_y = left_dy * right_dy
        
        pos_dx = 0.0
        pos_dy = 0.0
        
        # If both hands moving in same horizontal direction
        if dot_x > 0 and abs(left_dx) > 0.01 and abs(right_dx) > 0.01:
            pos_dx = (left_dx + right_dx) / 2 * self.position_sensitivity
            
        # If both hands moving in same vertical direction
        if dot_y > 0 and abs(left_dy) > 0.01 and abs(right_dy) > 0.01:
            pos_dy = (left_dy + right_dy) / 2 * self.position_sensitivity
            
        return (pos_dx, pos_dy)
        
    def detect_grab(self, left_open: bool, right_open: bool) -> str:
        """
        Detect grab gesture from hand open/closed states.
        
        Args:
            left_open: Is left hand open?
            right_open: Is right hand open?
            
        Returns:
            Grab mode: 'left', 'right', 'both', or 'none'
        """
        if not left_open and not right_open:
            return 'both'
        elif not left_open:
            return 'left'
        elif not right_open:
            return 'right'
        else:
            return 'none'
            
    def process(self, tracking_data: Dict) -> Dict:
        """
        Process tracking data and generate manipulation commands.
        
        Args:
            tracking_data: Dictionary from HandTracker with:
                - left_hand: (x, y) or None
                - right_hand: (x, y) or None
                - left_open: bool
                - right_open: bool
                
        Returns:
            Dictionary with manipulation commands:
                - rotateX, rotateY: rotation angles
                - scale: scale factor
                - posX, posY: position offsets
                - grabMode: current grab state
        """
        left_pos = tracking_data.get('left_hand')
        right_pos = tracking_data.get('right_hand')
        left_open = tracking_data.get('left_open', True)
        right_open = tracking_data.get('right_open', True)
        
        # Detect grab mode
        self.grab_mode = self.detect_grab(left_open, right_open)
        self.is_grabbing = self.grab_mode != 'none'
        
        rotate_x = 0.0
        rotate_y = 0.0
        scale = 1.0
        pos_x = 0.0
        pos_y = 0.0
        
        # Only manipulate when grabbing
        if self.is_grabbing:
            if left_pos is not None and right_pos is not None:
                # Both hands detected - can do scale and position
                scale = self.calculate_scale(left_pos, right_pos)
                pos_dx, pos_dy = self.calculate_position(
                    left_pos, right_pos, self.prev_left, self.prev_right
                )
                pos_x = pos_dx
                pos_y = pos_dy
                
                # Use center of hands for rotation reference
                center_x = (left_pos[0] + right_pos[0]) / 2
                center_y = (left_pos[1] + right_pos[1]) / 2
                if self.prev_left and self.prev_right:
                    prev_center_x = (self.prev_left[0] + self.prev_right[0]) / 2
                    prev_center_y = (self.prev_left[1] + self.prev_right[1]) / 2
                    # Mild rotation from center movement
                    rotate_x = -(center_y - prev_center_y) * 0.5
                    rotate_y = (center_x - prev_center_x) * 0.5
                    
            elif left_pos is not None:
                # Only left hand - rotation mode
                rotate_x, rotate_y = self.calculate_rotation(left_pos, self.prev_left)
                
            elif right_pos is not None:
                # Only right hand - rotation mode
                rotate_x, rotate_y = self.calculate_rotation(right_pos, self.prev_right)
                
        # Update accumulated state
        self.total_rotate_x += rotate_x
        self.total_rotate_y += rotate_y
        self.total_scale *= scale
        self.total_scale = max(0.1, min(5.0, self.total_scale))  # Clamp scale
        self.total_pos_x += pos_x
        self.total_pos_y += pos_y
        self.total_pos_x = max(-2.0, min(2.0, self.total_pos_x))  # Clamp position
        self.total_pos_y = max(-2.0, min(2.0, self.total_pos_y))
        
        # Store previous positions
        self.prev_left = left_pos
        self.prev_right = right_pos
        
        return {
            'rotateX': round(self.total_rotate_x, 4),
            'rotateY': round(self.total_rotate_y, 4),
            'scale': round(self.total_scale, 4),
            'posX': round(self.total_pos_x, 4),
            'posY': round(self.total_pos_y, 4),
            'grabMode': self.grab_mode,
            'isGrabbing': self.is_grabbing,
            # Delta values for smooth interpolation on frontend
            'deltaRotateX': round(rotate_x, 4),
            'deltaRotateY': round(rotate_y, 4),
            'deltaScale': round(scale, 4),
            'deltaPosX': round(pos_x, 4),
            'deltaPosY': round(pos_y, 4)
        }
        
    def reset(self):
        """Reset all accumulated state."""
        self.total_rotate_x = 0.0
        self.total_rotate_y = 0.0
        self.total_scale = 1.0
        self.total_pos_x = 0.0
        self.total_pos_y = 0.0
        self.prev_left = None
        self.prev_right = None
        self.prev_distance = None
        

class PinchDetector:
    """
    Optional: Detect pinch gesture for selection.
    Pinch = thumb and index finger touching.
    """
    
    def __init__(self, threshold: float = 0.05):
        """
        Args:
            threshold: Distance threshold for pinch detection
        """
        self.threshold = threshold
        self.is_pinching_left = False
        self.is_pinching_right = False
        
    def detect_pinch(self, landmarks, handedness: str) -> bool:
        """
        Detect pinch gesture from hand landmarks.
        
        Args:
            landmarks: MediaPipe hand landmarks
            handedness: 'Left' or 'Right'
            
        Returns:
            True if pinching
        """
        if not landmarks:
            return False
            
        THUMB_TIP = 4
        INDEX_TIP = 8
        
        thumb = landmarks.landmark[THUMB_TIP]
        index = landmarks.landmark[INDEX_TIP]
        
        distance = math.sqrt(
            (thumb.x - index.x)**2 + 
            (thumb.y - index.y)**2
        )
        
        is_pinching = distance < self.threshold
        
        if handedness == 'Left':
            self.is_pinching_left = is_pinching
        else:
            self.is_pinching_right = is_pinching
            
        return is_pinching


def test_gestures():
    """Test gesture processing with simulated data."""
    processor = GestureProcessor()
    
    # Simulate hand movements
    test_data = [
        {'left_hand': (-0.5, 0.0), 'right_hand': (0.5, 0.0), 
         'left_open': True, 'right_open': True},
        {'left_hand': (-0.5, 0.0), 'right_hand': (0.5, 0.0), 
         'left_open': False, 'right_open': False},  # Grab
        {'left_hand': (-0.6, 0.0), 'right_hand': (0.6, 0.0), 
         'left_open': False, 'right_open': False},  # Scale up
        {'left_hand': (-0.4, 0.1), 'right_hand': (0.4, 0.1), 
         'left_open': False, 'right_open': False},  # Scale down + move up
    ]
    
    print("Gesture Processor Test")
    print("=" * 50)
    
    for i, data in enumerate(test_data):
        result = processor.process(data)
        print(f"\nFrame {i + 1}:")
        print(f"  Input: L={data['left_hand']}, R={data['right_hand']}")
        print(f"  Grab: {result['grabMode']}")
        print(f"  Rotation: X={result['rotateX']:.2f}, Y={result['rotateY']:.2f}")
        print(f"  Scale: {result['scale']:.2f}")
        print(f"  Position: ({result['posX']:.2f}, {result['posY']:.2f})")


if __name__ == "__main__":
    test_gestures()
