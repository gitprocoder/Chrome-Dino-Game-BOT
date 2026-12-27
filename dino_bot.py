
import tkinter as tk
from tkinter import ttk
import threading
import time
import queue

import cv2
import numpy as np
import mss
import pyautogui


# =========================================================
# CONFIGURATION
# =========================================================

BOX_X = 350
BOX_Y = 300
BOX_W = 400
BOX_H = 200

MIN_BOX_SIZE = 100
HEAD_Y = 100

IGNORE_LEFT = 0.20
IGNORE_TOP = 0.30
IGNORE_BOTTOM = 0.08

running = False
worker = None

BASE_AREA = 30
JUMP_COOLDOWN = 0.40

current_speed = 0
current_sensitivity = 25

last_jump = 0
jump_until = 0

result_queue = queue.Queue(maxsize=3)

# =========================================================
# MAIN GUI
# =========================================================

root = tk.Tk()
root.title("PyDino | Chrome Dino Bot")
root.geometry("380x480")
root.resizable(False, False)
root.configure(bg="#111827")

BG = "#111827"
PANEL = "#1F2937"
TEXT = "#F9FAFB"
MUTED = "#9CA3AF"
CYAN = "#22D3EE"
GREEN = "#22C55E"
RED = "#EF4444"

style = ttk.Style()
style.theme_use("clam")

style.configure(
    "Horizontal.TScale",
    background=PANEL
)

tk.Label(
    root,
    text="PYDINO",
    bg=BG,
    fg=CYAN,
    font=("Segoe UI", 22, "bold")
).pack(pady=(15, 2))

tk.Label(
    root,
    text="CHROME DINOSAUR AUTOMATION",
    bg=BG,
    fg=MUTED,
    font=("Segoe UI", 8)
).pack(pady=(0, 15))


# Status panel
status_panel = tk.Frame(
    root,
    bg=PANEL,
    padx=15,
    pady=12
)
status_panel.pack(fill="x", padx=18)

status_label = tk.Label(
    status_panel,
    text="● STOPPED",
    bg=PANEL,
    fg=RED,
    font=("Segoe UI", 11, "bold")
)
status_label.pack(anchor="w")

speed_label = tk.Label(
    status_panel,
    text="Game speed: 0",
    bg=PANEL,
    fg=TEXT,
    font=("Segoe UI", 10)
)
speed_label.pack(anchor="w", pady=(8, 0))

sensitivity_label = tk.Label(
    status_panel,
    text="Sensitivity: 25",
    bg=PANEL,
    fg=TEXT,
    font=("Segoe UI", 10)
)
sensitivity_label.pack(anchor="w", pady=3)

detection_label = tk.Label(
    status_panel,
    text="Detected: Nothing",
    bg=PANEL,
    fg=MUTED,
    font=("Segoe UI", 10)
)
detection_label.pack(anchor="w")


# =========================================================
# DETECTION OVERLAY
# =========================================================

overlay = tk.Toplevel(root)
overlay.overrideredirect(True)
overlay.attributes("-topmost", True)
overlay.configure(bg="#111827")

# Native alpha transparency, no pink color key
overlay.attributes("-alpha", 0.85)

canvas = tk.Canvas(
    overlay,
    bg="#111827",
    highlightthickness=0,
    bd=0
)
canvas.pack(fill="both", expand=True)

border_id = None

drag_mode = None
drag_start_x = 0
drag_start_y = 0

original_x = 0
original_y = 0
original_w = 0
original_h = 0


def update_overlay():

    global border_id

    overlay.geometry(
        f"{BOX_W}x{BOX_H}+{BOX_X}+{BOX_Y}"
    )

    canvas.configure(
        width=BOX_W,
        height=BOX_H
    )

    canvas.delete("all")

    border_id = canvas.create_rectangle(
        2, 2,
        BOX_W - 2,
        BOX_H - 2,
        outline=CYAN,
        width=3
    )

    canvas.create_text(
        10, 12,
        text="DETECTION AREA",
        fill=TEXT,
        anchor="nw",
        font=("Segoe UI", 9, "bold")
    )

    canvas.create_line(
        2,
        HEAD_Y,
        BOX_W - 2,
        HEAD_Y,
        fill=GREEN,
        width=2
    )

    # Diagonal handle
    canvas.create_rectangle(
        BOX_W - 12,
        BOX_H - 12,
        BOX_W - 2,
        BOX_H - 2,
        fill=CYAN,
        outline=""
    )

    # Horizontal handle
    canvas.create_rectangle(
        BOX_W - 5,
        BOX_H // 2 - 5,
        BOX_W - 1,
        BOX_H // 2 + 5,
        fill="#F59E0B",
        outline=""
    )

    # Vertical handle
    canvas.create_rectangle(
        BOX_W // 2 - 5,
        BOX_H - 5,
        BOX_W // 2 + 5,
        BOX_H - 1,
        fill="#FACC15",
        outline=""
    )


# =========================================================
# RESIZING
# =========================================================

def get_resize_mode(x, y):

    if x >= BOX_W - 20 and y >= BOX_H - 20:
        return "diagonal"

    if x >= BOX_W - 15 and abs(y - BOX_H // 2) <= 15:
        return "horizontal"

    if y >= BOX_H - 15 and abs(x - BOX_W // 2) <= 15:
        return "vertical"

    return "move"


def mouse_down(event):

    global drag_mode
    global drag_start_x, drag_start_y
    global original_x, original_y
    global original_w, original_h

    drag_mode = get_resize_mode(event.x, event.y)

    drag_start_x = event.x_root
    drag_start_y = event.y_root

    original_x = BOX_X
    original_y = BOX_Y
    original_w = BOX_W
    original_h = BOX_H


def mouse_move(event):

    global BOX_X, BOX_Y, BOX_W, BOX_H

    if drag_mode is None:
        return

    dx = event.x_root - drag_start_x
    dy = event.y_root - drag_start_y

    if drag_mode == "move":

        BOX_X = max(0, original_x + dx)
        BOX_Y = max(0, original_y + dy)

    elif drag_mode == "diagonal":

        BOX_W = max(MIN_BOX_SIZE, original_w + dx)
        BOX_H = max(MIN_BOX_SIZE, original_h + dy)

    elif drag_mode == "horizontal":

        BOX_W = max(MIN_BOX_SIZE, original_w + dx)

    elif drag_mode == "vertical":

        BOX_H = max(MIN_BOX_SIZE, original_h + dy)

    update_overlay()


def mouse_up(event):

    global drag_mode
    drag_mode = None


canvas.bind("<ButtonPress-1>", mouse_down)
canvas.bind("<B1-Motion>", mouse_move)
canvas.bind("<ButtonRelease-1>", mouse_up)


# =========================================================
# DETECTION MODEL
# =========================================================

def create_detector():

    return cv2.createBackgroundSubtractorMOG2(
        history=180,
        varThreshold=24,
        detectShadows=False
    )


def create_mask(image, subtractor):

    gray = cv2.cvtColor(
        image,
        cv2.COLOR_BGRA2GRAY
    )

    height, width = gray.shape

    mask = subtractor.apply(
        gray,
        learningRate=0.002
    )

    _, mask = cv2.threshold(
        mask,
        220,
        255,
        cv2.THRESH_BINARY
    )

    # Ignore dinosaur region
    mask[:, :int(width * IGNORE_LEFT)] = 0

    # Ignore clouds
    mask[:int(height * IGNORE_TOP), :] = 0

    # Ignore ground
    mask[int(height * (1 - IGNORE_BOTTOM)):, :] = 0

    # Ignore edges
    mask[:4, :] = 0
    mask[-4:, :] = 0
    mask[:, :4] = 0
    mask[:, -4:] = 0

    # Ignore reference line
    line = max(0, min(height - 1, HEAD_Y))

    mask[
        max(0, line - 3):
        min(height, line + 4),
        :
    ] = 0

    kernel = np.ones((2, 2), np.uint8)

    mask = cv2.morphologyEx(
        mask,
        cv2.MORPH_OPEN,
        kernel
    )

    return mask


# =========================================================
# OBSTACLE DETECTION
# =========================================================

def find_obstacles(mask):

    global current_speed

    count, labels, stats, centroids = (
        cv2.connectedComponentsWithStats(
            mask,
            connectivity=8
        )
    )

    obstacles = []

    height, width = mask.shape

    min_area = max(
        15,
        int(BASE_AREA - current_speed * 0.015)
    )

    for i in range(1, count):

        x = int(stats[i, cv2.CC_STAT_LEFT])
        y = int(stats[i, cv2.CC_STAT_TOP])

        w = int(stats[i, cv2.CC_STAT_WIDTH])
        h = int(stats[i, cv2.CC_STAT_HEIGHT])

        area = int(stats[i, cv2.CC_STAT_AREA])

        if area < min_area:
            continue

        if w < 5 or h < 8:
            continue

        if w > width * 0.50:
            continue

        if h > height * 0.50:
            continue

        ratio = w / max(h, 1)

        kind = (
            "BIRD"
            if ratio > 1.3 and h < 45
            else "CACTUS"
        )

        obstacles.append({
            "x": x,
            "y": y,
            "w": w,
            "h": h,
            "kind": kind
        })

    return obstacles


# =========================================================
# FRAME CONFIRMATION
# =========================================================

def confirm_obstacles(current, history):

    history.append(current)

    if len(history) > 3:
        history.pop(0)

    confirmed = []

    for obj in current:

        cx = obj["x"] + obj["w"] / 2
        cy = obj["y"] + obj["h"] / 2

        matches = 0

        for old_frame in history[:-1]:

            for old in old_frame:

                ox = old["x"] + old["w"] / 2
                oy = old["y"] + old["h"] / 2

                if np.hypot(cx - ox, cy - oy) < 55:
                    matches += 1
                    break

        if matches >= 1:
            confirmed.append(obj)

    return confirmed


# =========================================================
# SPEED ESTIMATION
# =========================================================

def update_speed(obstacles, previous_x, previous_time):

    global current_speed

    now = time.monotonic()

    if obstacles:

        nearest = min(
            obstacles,
            key=lambda item: item["x"]
        )

        x = nearest["x"]

        if previous_x is not None and previous_time is not None:

            elapsed = now - previous_time

            if elapsed > 0:

                measured = (
                    previous_x - x
                ) / elapsed

                measured = max(
                    0,
                    min(measured, 900)
                )

                current_speed = (
                    current_speed * 0.75
                    + measured * 0.25
                )

        return x, now

    current_speed *= 0.97

    return previous_x, previous_time


# =========================================================
# JUMP LOGIC
# =========================================================

def should_jump(obstacles):

    for obj in obstacles:

        center_y = (
            obj["y"] + obj["h"] / 2
        )

        if obj["kind"] == "CACTUS":
            return True

        if obj["kind"] == "BIRD" and center_y <= HEAD_Y:
            return True

    return False


# =========================================================
# WORKER
# =========================================================

def detection_worker():

    global running
    global current_sensitivity
    global last_jump
    global jump_until

    history = []

    previous_x = None
    previous_time = None

    subtractor = create_detector()

    warmup = 0

    try:

        with mss.mss() as screen:

            while running:

                start = time.monotonic()

                # Snapshot geometry
                x = BOX_X
                y = BOX_Y
                w = BOX_W
                h = BOX_H

                screenshot = screen.grab({
                    "left": x,
                    "top": y,
                    "width": w,
                    "height": h
                })

                image = np.asarray(screenshot)

                mask = create_mask(
                    image,
                    subtractor
                )

                warmup += 1

                if warmup < 40:
                    time.sleep(0.04)
                    continue

                obstacles = find_obstacles(mask)

                confirmed = confirm_obstacles(
                    obstacles,
                    history
                )

                previous_x, previous_time = update_speed(
                    confirmed,
                    previous_x,
                    previous_time
                )

                current_sensitivity = max(
                    8,
                    int(18 - current_speed * 0.01)
                )

                now = time.monotonic()

                if (
                    should_jump(confirmed)
                    and now - last_jump > JUMP_COOLDOWN
                ):

                    last_jump = now
                    jump_until = now + 0.30

                    pyautogui.press("space")

                names = [
                    item["kind"]
                    for item in confirmed
                ]

                result = {
                    "speed": int(current_speed),
                    "sensitivity": current_sensitivity,
                    "detected": ", ".join(names) if names else "Nothing",
                    "jump": now < jump_until
                }

                # Keep newest result
                try:
                    result_queue.put_nowait(result)

                except queue.Full:

                    try:
                        result_queue.get_nowait()
                    except queue.Empty:
                        pass

                    try:
                        result_queue.put_nowait(result)
                    except queue.Full:
                        pass

                elapsed = time.monotonic() - start

                time.sleep(
                    max(0.005, 0.05 - elapsed)
                )

    except Exception as error:

        try:
            result_queue.put_nowait({
                "error": str(error)
            })
        except queue.Full:
            pass

    finally:
        running = False


# =========================================================
# UI UPDATE
# =========================================================

def update_gui():

    global running

    try:

        while True:

            result = result_queue.get_nowait()

            if "error" in result:

                status_label.config(
                    text="● ERROR",
                    fg=RED
                )

                detection_label.config(
                    text=result["error"]
                )

                running = False
                break

            speed_label.config(
                text=f"Game speed: {result['speed']}"
            )

            sensitivity_label.config(
                text=f"Sensitivity: {result['sensitivity']}"
            )

            detection_label.config(
                text=f"Detected: {result['detected']}"
            )

            if result["jump"] and border_id is not None:

                canvas.itemconfigure(
                    border_id,
                    outline=GREEN
                )

    except queue.Empty:
        pass

    if running:
        root.after(60, update_gui)


# =========================================================
# BORDER ANIMATION
# =========================================================

def animate_border():

    if border_id is not None:

        if not running:

            color = CYAN

        elif time.monotonic() < jump_until:

            color = GREEN

        else:

            color = (
                CYAN
                if int(time.monotonic() * 5) % 2 == 0
                else "#087D8C"
            )

        canvas.itemconfigure(
            border_id,
            outline=color
        )

    root.after(100, animate_border)


# =========================================================
# START / STOP
# =========================================================

def start_bot():

    global running
    global worker
    global current_speed

    if running:
        return

    current_speed = 0

    running = True

    status_label.config(
        text="● RUNNING",
        fg=GREEN
    )

    worker = threading.Thread(
        target=detection_worker,
        daemon=True
    )

    worker.start()

    update_gui()


def stop_bot():

    global running

    running = False

    status_label.config(
        text="● STOPPED",
        fg=RED
    )

    detection_label.config(
        text="Detected: Nothing"
    )


# =========================================================
# HEAD POSITION
# =========================================================

def change_head(value):

    global HEAD_Y

    HEAD_Y = int(float(value))

    update_overlay()


tk.Label(
    root,
    text="Dinosaur head position",
    bg=BG,
    fg=TEXT,
    font=("Segoe UI", 10)
).pack(pady=(15, 0))

tk.Scale(
    root,
    from_=20,
    to=150,
    orient="horizontal",
    command=change_head,
    bg=BG,
    fg=TEXT,
    troughcolor=PANEL,
    highlightthickness=0,
    activebackground=CYAN
).pack(fill="x", padx=25)


# =========================================================
# BUTTONS
# =========================================================

button_frame = tk.Frame(
    root,
    bg=BG
)
button_frame.pack(pady=18)

tk.Button(
    button_frame,
    text="START BOT",
    command=start_bot,
    bg=GREEN,
    fg="white",
    activebackground="#16A34A",
    relief="flat",
    width=14,
    height=2,
    font=("Segoe UI", 9, "bold")
).pack(side="left", padx=5)

tk.Button(
    button_frame,
    text="STOP BOT",
    command=stop_bot,
    bg=RED,
    fg="white",
    activebackground="#DC2626",
    relief="flat",
    width=14,
    height=2,
    font=("Segoe UI", 9, "bold")
).pack(side="left", padx=5)

tk.Label(
    root,
    text="Drag the box to move it.\nUse the colored handles to resize.",
    bg=BG,
    fg=MUTED,
    font=("Segoe UI", 9)
).pack(pady=5)


# =========================================================
# INITIALIZATION
# =========================================================

update_overlay()
animate_border()


def close_app():

    global running

    running = False

    root.destroy()


root.protocol(
    "WM_DELETE_WINDOW",
    close_app
)

root.mainloop()
# 