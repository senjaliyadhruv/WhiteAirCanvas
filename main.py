import cv2
import numpy as np
from hand_tracker import HandTracker
from canvas import DrawingCanvas
from toolbar import Toolbar
from gestures import GestureRecognizer
from utils import save_canvas

# ── Layout ────────────────────────────────────────────────────────────────────
WIN_W, WIN_H = 1400, 720
TOOLBAR_H    = 60
SIDEBAR_W    = 80
CAM_W        = (WIN_W - SIDEBAR_W) // 2      # ~660
CANVAS_W     = WIN_W - SIDEBAR_W - CAM_W     # ~660
CANVAS_H     = WIN_H - TOOLBAR_H             # 660

# Canvas starts at pixel (SIDEBAR_W + CAM_W, TOOLBAR_H) in the window
CANVAS_X0    = SIDEBAR_W + CAM_W
CANVAS_Y0    = TOOLBAR_H

# ── Help overlay text ──────────────────────────────────────────────────────────
HELP_LINES = [
    "GESTURES (Hand Mode):",
    "  1 finger  → Draw",
    "  2 fingers → Pause / Hover",
    "  Fist (0)  → Stop stroke",
    "  5 fingers → Idle",
    "",
    "KEYS:",
    "  M  - Toggle Mouse / Hand mode",
    "  Z  - Undo",
    "  Y  - Redo",
    "  C  - Clear canvas",
    "  S  - Save drawing",
    "  H  - Toggle this help",
    "  Q  - Quit",
]

def draw_help(frame):
    ox, oy = SIDEBAR_W + 10, TOOLBAR_H + 20
    cv2.rectangle(frame, (ox - 5, oy - 15),
                  (ox + 250, oy + len(HELP_LINES) * 20 + 5),
                  (20, 20, 20), -1)
    for i, line in enumerate(HELP_LINES):
        cv2.putText(frame, line, (ox, oy + i * 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.43,
                    (200, 220, 255) if line.startswith(" ") else (0, 200, 255), 1)


def main():
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("ERROR: Could not open camera. Try changing VideoCapture(0) to VideoCapture(1).")
        return

    cap.set(cv2.CAP_PROP_FRAME_WIDTH,  CAM_W)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CANVAS_H)

    tracker = HandTracker()
    drawing = DrawingCanvas(CANVAS_W, CANVAS_H)
    toolbar = Toolbar(CANVAS_H, WIN_W)
    gesture = GestureRecognizer()

    mode            = "mouse"   # "mouse" | "hand"
    running         = [True]
    mouse_btn_down  = [False]
    show_help       = [True]

    # ── Mouse callback (Mouse Mode only) ──────────────────────────────────────
    def mouse_callback(event, x, y, flags, param):
        nonlocal mode

        # --- toolbar / sidebar clicks always work regardless of mode ---
        if event == cv2.EVENT_LBUTTONDOWN:
            result = toolbar.check_click(x, y, drawing)
            if result == "Clear":
                drawing.clear(); return
            if result == "Save":
                save_canvas(drawing.canvas); return
            if result == "Exit":
                running[0] = False; return
            if result == "mode":
                mode = "hand" if mode == "mouse" else "mouse"
                drawing.drawing = False
                gesture.gesture_history.clear()
                return
            if result in ("COLOR", "TOOL", "ACTION"):
                return

        if mode != "mouse":
            return

        # Convert window coords → canvas coords
        cx = x - CANVAS_X0
        cy = y - CANVAS_Y0

        if event == cv2.EVENT_LBUTTONDOWN:
            mouse_btn_down[0] = True
            if cx >= 0 and cy >= 0 and cx < CANVAS_W and cy < CANVAS_H:
                drawing.start_draw(cx, cy)

        elif event == cv2.EVENT_MOUSEMOVE:
            if mouse_btn_down[0] and 0 <= cx < CANVAS_W and 0 <= cy < CANVAS_H:
                drawing.draw(cx, cy)

        elif event == cv2.EVENT_LBUTTONUP:
            mouse_btn_down[0] = False
            if 0 <= cx < CANVAS_W and 0 <= cy < CANVAS_H:
                drawing.end_draw(cx, cy)
            else:
                drawing.drawing = False

    cv2.namedWindow("White Air Canvas")
    cv2.setMouseCallback("White Air Canvas", mouse_callback)

    prev_gesture = "NONE"

    print("White Air Canvas started!")
    print("Press H for help, Q to quit, M to toggle hand/mouse mode.")

    while running[0]:
        ret, cam_frame = cap.read()
        if not ret:
            print("Camera read failed!")
            break

        cam_frame = cv2.flip(cam_frame, 1)
        cam_frame = cv2.resize(cam_frame, (CAM_W, CANVAS_H))

        # ── Hand tracking ──────────────────────────────────────────────────
        cam_frame       = tracker.find_hands(cam_frame)
        positions       = tracker.get_finger_positions(cam_frame)
        finger_count    = tracker.count_fingers(cam_frame)
        current_gesture = gesture.recognize(finger_count, positions)

        # ── Hand Mode drawing logic ────────────────────────────────────────
        if mode == "hand" and "index" in positions:
            # Index fingertip is in cam_frame pixel space (0..CAM_W, 0..CANVAS_H)
            ix_cam, iy_cam = positions["index"]

            # Map camera coords → canvas coords
            # Camera occupies the left half; canvas is the right half — same height.
            # We map the full camera width → full canvas width linearly.
            cx = int(ix_cam * CANVAS_W / CAM_W)
            cy = iy_cam  # same height, no scaling needed

            # Draw cursor dot on camera feed
            toolbar.draw_hand_cursor(cam_frame, ix_cam, iy_cam, current_gesture, drawing.color)

            if current_gesture == "DRAW":
                if prev_gesture != "DRAW":
                    drawing.start_draw(cx, cy)
                else:
                    drawing.draw(cx, cy)

            elif current_gesture == "FIST":
                # Fist = stop current stroke
                if drawing.drawing:
                    drawing.end_draw(cx, cy)

            elif current_gesture in ("PAUSE", "IDLE", "NONE"):
                if drawing.drawing:
                    drawing.end_draw(cx, cy)

        elif mode == "hand" and "index" not in positions:
            # No hand detected — end any open stroke
            if drawing.drawing:
                drawing.drawing = False

        prev_gesture = current_gesture

        # ── Compose display frame ──────────────────────────────────────────
        display = np.zeros((WIN_H, WIN_W, 3), dtype=np.uint8)

        # Camera feed
        display[TOOLBAR_H:TOOLBAR_H + CANVAS_H, SIDEBAR_W:SIDEBAR_W + CAM_W] = cam_frame

        # Drawing canvas
        display[TOOLBAR_H:TOOLBAR_H + CANVAS_H, CANVAS_X0:CANVAS_X0 + CANVAS_W] = drawing.canvas

        # Divider line
        cv2.line(display,
                 (CANVAS_X0, TOOLBAR_H),
                 (CANVAS_X0, WIN_H),
                 (100, 100, 100), 2)

        # UI chrome
        toolbar.draw_toolbar(display, drawing.color, drawing.tool, mode)
        toolbar.draw_sidebar(display, drawing.tool)

        # Help overlay
        if show_help[0]:
            draw_help(display)

        # Status bar
        undo_n = len(drawing.undo_stack)
        status = (f"Tool: {drawing.tool}  |  Size: {drawing.thickness}  |  "
                  f"Mode: {mode.upper()}  |  Gesture: {current_gesture}  |  "
                  f"Undo: {undo_n}  |  H=help  Q=quit")
        cv2.putText(display, status, (SIDEBAR_W + 10, WIN_H - 8),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.42, (160, 160, 160), 1)

        cv2.imshow("White Air Canvas", display)

        # ── Key handling ───────────────────────────────────────────────────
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
        elif key == ord('h'):
            show_help[0] = not show_help[0]
        elif key == ord('m'):
            mode = "hand" if mode == "mouse" else "mouse"
            drawing.drawing = False
            gesture.gesture_history.clear()
            print(f"Switched to {mode.upper()} mode")

    cap.release()
    cv2.destroyAllWindows()
    print("Goodbye!")


if __name__ == "__main__":
    main()