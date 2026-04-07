import cv2
import numpy as np

COLORS = {
    "Black":     (0, 0, 0),
    "Red":       (0, 0, 255),
    "Green":     (0, 200, 0),
    "Blue":      (255, 0, 0),
    "Yellow":    (0, 255, 255),
    "Orange":    (0, 165, 255),
    "Pink":      (180, 105, 255),
    "Purple":    (128, 0, 128),
    "Turquoise": (208, 224, 64),
    "White":     (255, 255, 255),
}

TOOLS = ["freehand", "line", "rectangle", "circle", "erase", "undo", "redo", "thicker", "thinner"]

TOOL_ICONS = {
    "freehand":  "Pen",
    "line":      "Line",
    "rectangle": "Rect",
    "circle":    "Circ",
    "erase":     "Eras",
    "undo":      "Undo",
    "redo":      "Redo",
    "thicker":   " +  ",
    "thinner":   " -  ",
}

class Toolbar:
    def __init__(self, canvas_h, canvas_w):
        self.canvas_h = canvas_h
        self.canvas_w = canvas_w
        self.toolbar_h = 60
        self.sidebar_w = 80
        self.color_rects = {}
        self.tool_rects = {}
        self.button_rects = {}

    def draw_toolbar(self, frame, current_color, current_tool, mode):
        # Background
        cv2.rectangle(frame, (0, 0), (frame.shape[1], self.toolbar_h), (45, 45, 45), -1)

        # Color swatches
        x = 10
        for name, bgr in COLORS.items():
            cv2.rectangle(frame, (x, 8), (x + 36, 44), bgr, -1)
            # White outline around white swatch always
            if name == "White":
                cv2.rectangle(frame, (x, 8), (x + 36, 44), (150, 150, 150), 1)
            # Highlight active color
            if bgr == current_color:
                cv2.rectangle(frame, (x - 2, 6), (x + 38, 46), (0, 220, 255), 2)
            self.color_rects[name] = (x, 8, x + 36, 44)
            x += 42

        # Action buttons: Clear, Save, Exit
        for label, offset in [("Clear", 0), ("Save", 68), ("Exit", 136)]:
            bx = x + 10 + offset
            cv2.rectangle(frame, (bx, 10), (bx + 58, 44), (80, 80, 80), -1)
            cv2.putText(frame, label, (bx + 8, 33),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.52, (255, 255, 255), 1)
            self.button_rects[label] = (bx, 10, bx + 58, 44)

        # Mode toggle button
        mx = x + 224
        mode_color = (0, 140, 0) if mode == "hand" else (140, 70, 0)
        cv2.rectangle(frame, (mx, 10), (mx + 130, 44), mode_color, -1)
        label = "Hand Mode" if mode == "hand" else "Mouse Mode"
        cv2.putText(frame, label, (mx + 6, 33),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.48, (255, 255, 255), 1)
        self.button_rects["mode"] = (mx, 10, mx + 130, 44)

        return frame

    def draw_sidebar(self, frame, current_tool):
        top = self.toolbar_h
        cv2.rectangle(frame, (0, top), (self.sidebar_w, frame.shape[0]), (30, 30, 30), -1)
        y = top + 10
        for tool in TOOLS:
            is_active = tool == current_tool
            bg = (60, 60, 60) if is_active else (30, 30, 30)
            color = (0, 200, 255) if is_active else (180, 180, 180)
            cv2.rectangle(frame, (5, y), (self.sidebar_w - 5, y + 42), bg, -1)
            label = TOOL_ICONS.get(tool, tool[:4])
            cv2.putText(frame, label, (10, y + 27),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.44, color, 1)
            self.tool_rects[tool] = (5, y, self.sidebar_w - 5, y + 42)
            y += 48
        return frame

    def check_click(self, x, y, canvas_obj):
        """Returns action string or None. Mutates canvas_obj for color/tool/thickness."""
        for name, (x1, y1, x2, y2) in self.color_rects.items():
            if x1 <= x <= x2 and y1 <= y <= y2:
                canvas_obj.color = COLORS[name]
                return "COLOR"

        for tool, (x1, y1, x2, y2) in self.tool_rects.items():
            if x1 <= x <= x2 and y1 <= y <= y2:
                if tool == "undo":
                    canvas_obj.undo(); return "ACTION"
                if tool == "redo":
                    canvas_obj.redo(); return "ACTION"
                if tool == "thicker":
                    canvas_obj.thickness = min(40, canvas_obj.thickness + 2); return "ACTION"
                if tool == "thinner":
                    canvas_obj.thickness = max(1, canvas_obj.thickness - 2); return "ACTION"
                canvas_obj.tool = tool
                return "TOOL"

        for label, (x1, y1, x2, y2) in self.button_rects.items():
            if x1 <= x <= x2 and y1 <= y <= y2:
                return label  # "Clear", "Save", "Exit", "mode"

        return None

    def draw_hand_cursor(self, frame, x, y, gesture, color):
        """Draw a visual cursor at (x,y) on the frame for hand mode."""
        if gesture == "DRAW":
            cv2.circle(frame, (x, y), 10, color, -1)
            cv2.circle(frame, (x, y), 12, (255, 255, 255), 2)
        elif gesture == "PAUSE":
            cv2.circle(frame, (x, y), 12, (0, 200, 255), 2)
            cv2.putText(frame, "II", (x - 8, y + 5),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 200, 255), 2)
        elif gesture == "FIST":
            cv2.circle(frame, (x, y), 14, (0, 0, 255), 2)
        else:
            cv2.circle(frame, (x, y), 8, (180, 180, 180), 1)