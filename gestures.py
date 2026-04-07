class GestureRecognizer:
    def __init__(self):
        self.gesture_history = []

    def recognize(self, finger_count, positions):
        if finger_count == 1:
            return "DRAW"
        elif finger_count == 2:
            return "PAUSE"
        elif finger_count == 0:
            return "ERASE"
        elif finger_count == 5:
            return "IDLE"
        else:
            return "NONE"