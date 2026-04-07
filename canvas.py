import cv2
import numpy as np

class DrawingCanvas:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.canvas = np.ones((height, width, 3), dtype=np.uint8) * 255
        self.undo_stack = []
        self.redo_stack = []
        self.tool = "freehand"
        self.color = (0, 0, 0)
        self.thickness = 5
        self.drawing = False
        self.start_point = None
        self.prev_point = None
        self.temp_canvas = None

    def _clamp(self, x, y):
        x = max(0, min(self.width - 1, x))
        y = max(0, min(self.height - 1, y))
        return x, y

    def save_state(self):
        self.undo_stack.append(self.canvas.copy())
        if len(self.undo_stack) > 30:
            self.undo_stack.pop(0)
        self.redo_stack.clear()

    def undo(self):
        if self.undo_stack:
            self.redo_stack.append(self.canvas.copy())
            self.canvas = self.undo_stack.pop()
            self.drawing = False

    def redo(self):
        if self.redo_stack:
            self.undo_stack.append(self.canvas.copy())
            self.canvas = self.redo_stack.pop()
            self.drawing = False

    def clear(self):
        self.save_state()
        self.canvas = np.ones((self.height, self.width, 3), dtype=np.uint8) * 255
        self.drawing = False

    def start_draw(self, x, y):
        x, y = self._clamp(x, y)
        self.drawing = True
        self.start_point = (x, y)
        self.prev_point = (x, y)
        self.save_state()
        self.temp_canvas = self.canvas.copy()

    def draw(self, x, y):
        if not self.drawing:
            return
        x, y = self._clamp(x, y)
        cur = (x, y)

        if self.tool == "freehand":
            if self.prev_point:
                cv2.line(self.canvas, self.prev_point, cur,
                         self.color, self.thickness, cv2.LINE_AA)
            self.prev_point = cur

        elif self.tool == "erase":
            cv2.circle(self.canvas, cur, self.thickness * 4,
                       (255, 255, 255), -1)
            self.prev_point = cur

        elif self.tool in ("line", "rectangle", "circle"):
            preview = self.temp_canvas.copy()
            if self.tool == "line":
                cv2.line(preview, self.start_point, cur,
                         self.color, self.thickness, cv2.LINE_AA)
            elif self.tool == "rectangle":
                cv2.rectangle(preview, self.start_point, cur,
                              self.color, self.thickness)
            elif self.tool == "circle":
                r = int(((cur[0] - self.start_point[0])**2 +
                          (cur[1] - self.start_point[1])**2) ** 0.5)
                if r > 0:
                    cv2.circle(preview, self.start_point, r,
                               self.color, self.thickness)
            self.canvas = preview

    def end_draw(self, x, y):
        if self.drawing:
            self.draw(x, y)
        self.drawing = False
        self.prev_point = None
        self.temp_canvas = None