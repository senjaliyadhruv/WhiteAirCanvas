class GestureRecognizer:
    """
    Gesture map (fingers up):
      1  → DRAW   (index only)
      2  → PAUSE  (index + middle)
      0  → FIST   (all down — stop drawing)
      5  → IDLE   (all open)
      else → NONE
    """
    def __init__(self):
        self.gesture_history = []
        self.history_len = 5  # smoothing window

    def recognize(self, finger_count, positions):
        if finger_count < 0:
            return "NONE"

        if finger_count == 1:
            raw = "DRAW"
        elif finger_count == 2:
            raw = "PAUSE"
        elif finger_count == 0:
            raw = "FIST"
        elif finger_count == 5:
            raw = "IDLE"
        else:
            raw = "NONE"

        # Smooth gesture to reduce jitter
        self.gesture_history.append(raw)
        if len(self.gesture_history) > self.history_len:
            self.gesture_history.pop(0)

        # Return most common gesture in history
        return max(set(self.gesture_history), key=self.gesture_history.count)