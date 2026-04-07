import cv2
from PIL import Image
from datetime import datetime
import os

def save_canvas(canvas):
    filename = f"drawing_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
    img = Image.fromarray(cv2.cvtColor(canvas, cv2.COLOR_BGR2RGB))
    img.save(filename)
    print(f"[Saved] {os.path.abspath(filename)}")
    return filename