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
    "thicker":   " + ",
    "thinner":   " - ",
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
        cv2.rectangle(frame, (0, 0), (frame.shape[1], self.toolbar_h),
                      (45, 45, 45), -1)
        x = 10
        for name, bgr in COLORS.items():
            cv2.rectangle(frame, (x, 8), (x + 36, 44), bgr, -1)
            if bgr == current_color:
                cv2.rectangle(frame, (x - 2, 6), (x + 38, 46), (255, 255, 255), 2)
            self.color_rects[name] = (x, 8, x + 36, 44)
            x += 42

        for label, offset in [("Clear", 0), ("Save", 70), ("Exit", 140)]:
            bx = x + 10 + offset
            cv2.rectangle(frame, (bx, 10), (bx + 58, 44), (80, 80, 80), -1)
            cv2.putText(frame, label, (bx + 8, 33),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1)
            self.button_rects[label] = (bx, 10, bx + 58, 44)

        mx = x + 220
        mode_color = (0, 150, 0) if mode == "hand" else (150, 80, 0)
        cv2.rectangle(frame, (mx, 10), (mx + 140, 44), mode_color, -1)
        label = "Hand Mode" if mode == "hand" else "Mouse Mode"
        cv2.putText(frame, label, (mx + 6, 33),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        self.button_rects["mode"] = (mx, 10, mx + 140, 44)
        return frame

    def draw_sidebar(self, frame, current_tool):
        top = self.toolbar_h
        cv2.rectangle(frame, (0, top), (self.sidebar_w, frame.shape[0]),
                      (30, 30, 30), -1)
        y = top + 15
        for tool in TOOLS:
            is_active = tool == current_tool
            bg = (60, 60, 60) if is_active else (30, 30, 30)
            color = (0, 200, 255) if is_active else (180, 180, 180)
            cv2.rectangle(frame, (5, y), (self.sidebar_w - 5, y + 44), bg, -1)
            label = TOOL_ICONS.get(tool, tool[:4])
            cv2.putText(frame, label, (10, y + 28),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.45, color, 1)
            self.tool_rects[tool] = (5, y, self.sidebar_w - 5, y + 44)
            y += 50
        return frame

    def check_click(self, x, y, canvas_obj):
        for name, (x1, y1, x2, y2) in self.color_rects.items():
            if x1 <= x <= x2 and y1 <= y <= y2:
                canvas_obj.color = COLORS[name]
                return "COLOR"

        for tool, (x1, y1, x2, y2) in self.tool_rects.items():
            if x1 <= x <= x2 and y1 <= y <= y2:
                if tool == "undo":    canvas_obj.undo();   return "ACTION"
                if tool == "redo":    canvas_obj.redo();   return "ACTION"
                if tool == "thicker": canvas_obj.thickness = min(30, canvas_obj.thickness + 2); return "ACTION"
                if tool == "thinner": canvas_obj.thickness = max(1,  canvas_obj.thickness - 2); return "ACTION"
                canvas_obj.tool = tool
                return "TOOL"

        for label, (x1, y1, x2, y2) in self.button_rects.items():
            if x1 <= x <= x2 and y1 <= y <= y2:
                return label

        return None