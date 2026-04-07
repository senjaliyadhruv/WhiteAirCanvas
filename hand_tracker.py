import cv2
import mediapipe as mp

class HandTracker:
    def __init__(self):
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.6
        )
        self.mp_draw = mp.solutions.drawing_utils
        self.results = None

    def find_hands(self, frame, draw=True):
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        rgb.flags.writeable = False
        self.results = self.hands.process(rgb)
        rgb.flags.writeable = True
        if self.results.multi_hand_landmarks and draw:
            for hand_lm in self.results.multi_hand_landmarks:
                self.mp_draw.draw_landmarks(
                    frame, hand_lm, self.mp_hands.HAND_CONNECTIONS
                )
        return frame

    def get_finger_positions(self, frame):
        """Returns pixel positions of all 21 landmarks + named fingertips."""
        positions = {}
        if self.results and self.results.multi_hand_landmarks:
            h, w, _ = frame.shape
            hand = self.results.multi_hand_landmarks[0]
            # All landmarks
            positions['landmarks'] = [(int(lm.x * w), int(lm.y * h)) for lm in hand.landmark]
            # Named fingertips
            for tip_id, name in [(4,'thumb'),(8,'index'),(12,'middle'),(16,'ring'),(20,'pinky')]:
                lm = hand.landmark[tip_id]
                positions[name] = (int(lm.x * w), int(lm.y * h))
        return positions

    def count_fingers(self, frame):
        """Count raised fingers. Works for both hands (mirrored camera)."""
        if not self.results or not self.results.multi_hand_landmarks:
            return -1
        hand = self.results.multi_hand_landmarks[0]
        lm = hand.landmark
        fingers = []

        # Thumb: compare tip x to IP joint x (works for mirrored feed)
        # After flip, right hand: tip.x < ip.x means raised
        fingers.append(1 if lm[4].x < lm[3].x else 0)

        # Other four fingers: tip.y < pip.y means raised
        for tip in [8, 12, 16, 20]:
            fingers.append(1 if lm[tip].y < lm[tip - 2].y else 0)

        return sum(fingers)

    def get_index_tip(self, frame):
        """Convenience: returns (x, y) of index fingertip or None."""
        positions = self.get_finger_positions(frame)
        return positions.get('index', None)