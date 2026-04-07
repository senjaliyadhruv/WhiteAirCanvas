import cv2
import numpy as np
from hand_tracker import HandTracker
from canvas import DrawingCanvas
from toolbar import Toolbar
from gestures import GestureRecognizer
from utils import save_canvas

WIN_W, WIN_H = 1400, 720
TOOLBAR_H = 60
SIDEBAR_W = 80
CAM_W = (WIN_W - SIDEBAR_W) // 2
CANVAS_W = WIN_W - SIDEBAR_W - CAM_W
CANVAS_H = WIN_H - TOOLBAR_H

def main():
    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, CAM_W)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CANVAS_H)

    tracker = HandTracker()
    drawing = DrawingCanvas(CANVAS_W, CANVAS_H)
    toolbar = Toolbar(CANVAS_H, WIN_W)
    gesture = GestureRecognizer()

    mode = "mouse"
    running = [True]
    mouse_btn_down = [False]

    def mouse_callback(event, x, y, flags, param):
        if mode != "mouse":
            return

        # Adjust coordinates relative to canvas area
        cx = x - SIDEBAR_W - CAM_W
        cy = y - TOOLBAR_H

        if event == cv2.EVENT_LBUTTONDOWN:
            mouse_btn_down[0] = True
            result = toolbar.check_click(x, y, drawing)
            if result == "Clear":
                drawing.clear()
            elif result == "Save":
                save_canvas(drawing.canvas)
            elif result == "Exit":
                running[0] = False
            elif result == "mode":
                pass  # handled below with 'm' key or button
            elif result is None and cx >= 0 and cy >= 0:
                drawing.start_draw(cx, cy)

        elif event == cv2.EVENT_MOUSEMOVE:
            if mouse_btn_down[0] and cx >= 0 and cy >= 0:
                drawing.draw(cx, cy)

        elif event == cv2.EVENT_LBUTTONUP:
            mouse_btn_down[0] = False
            if cx >= 0 and cy >= 0:
                drawing.end_draw(cx, cy)

    cv2.namedWindow("White Air Canvas")
    cv2.setMouseCallback("White Air Canvas", mouse_callback)

    prev_gesture = "NONE"

    while running[0]:
        ret, cam_frame = cap.read()
        if not ret:
            print("Camera not found!")
            break

        cam_frame = cv2.flip(cam_frame, 1)
        cam_frame = cv2.resize(cam_frame, (CAM_W, CANVAS_H))

        # Hand tracking
        cam_frame = tracker.find_hands(cam_frame)
        positions = tracker.get_finger_positions(cam_frame)
        finger_count = tracker.count_fingers(cam_frame)
        current_gesture = gesture.recognize(finger_count, positions)

        # Hand mode drawing
        if mode == "hand" and "index" in positions:
            ix, iy = positions["index"]
            dot_color = drawing.color
            cv2.circle(cam_frame, (ix, iy), 12, dot_color, -1)
            cv2.circle(cam_frame, (ix, iy), 14, (255, 255, 255), 2)

            if current_gesture == "DRAW":
                if prev_gesture != "DRAW":
                    drawing.start_draw(ix, iy)
                else:
                    drawing.draw(ix, iy)
            elif current_gesture == "ERASE":
                old_tool = drawing.tool
                drawing.tool = "erase"
                if prev_gesture != "ERASE":
                    drawing.start_draw(ix, iy)
                else:
                    drawing.draw(ix, iy)
            elif current_gesture in ("PAUSE", "IDLE", "NONE"):
                if drawing.drawing:
                    drawing.end_draw(ix, iy)

        prev_gesture = current_gesture

        # Build display
        display = np.zeros((WIN_H, WIN_W, 3), dtype=np.uint8)

        # Place camera feed
        display[TOOLBAR_H:TOOLBAR_H + CANVAS_H, SIDEBAR_W:SIDEBAR_W + CAM_W] = cam_frame

        # Place canvas
        display[TOOLBAR_H:TOOLBAR_H + CANVAS_H, SIDEBAR_W + CAM_W:] = drawing.canvas

        # Divider
        cv2.line(display,
                 (SIDEBAR_W + CAM_W, TOOLBAR_H),
                 (SIDEBAR_W + CAM_W, WIN_H),
                 (100, 100, 100), 2)

        # UI
        toolbar.draw_toolbar(display, drawing.color, drawing.tool, mode)
        toolbar.draw_sidebar(display, drawing.tool)

        # Status bar
        status = f"Tool: {drawing.tool}  |  Size: {drawing.thickness}  |  Mode: {mode.upper()}  |  Gesture: {current_gesture}"
        cv2.putText(display, status, (SIDEBAR_W + 10, WIN_H - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, (180, 180, 180), 1)

        cv2.imshow("White Air Canvas", display)

        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('z'):
            drawing.undo()
        elif key == ord('y'):
            drawing.redo()
        elif key == ord('s'):
            save_canvas(drawing.canvas)
        elif key == ord('c'):
            drawing.clear()
        elif key == ord('m'):
            mode = "hand" if mode == "mouse" else "mouse"
            drawing.drawing = False

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
    