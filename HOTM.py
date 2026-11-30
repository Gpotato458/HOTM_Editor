import os
import ctypes
import sys
import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk

BASE_DIR = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
TEXTURES_DIR = os.path.join(BASE_DIR, "textures")
BG_PATH = "hotm_bg.png"
SCALE = 1.0

START_X = 25.5
START_Y = 60
SLOT_SIZE = 36
ICON_SIZE = 32

PAD_LEFT = 20
PAD_RIGHT = 150
PAD_TOP = 35
PAD_BOTTOM = 0

TARGET_TEXTURE = "diamond.png"

COTM_COSTS = {
    1: {1: 0,       2: 0,       3: 0},
    2: {1: 50000,   2: 0,       3: 0},
    3: {1: 150000,  2: 0,       3: 0},
    4: {1: 150000,  2: 200000,  3: 0},
    5: {1: 150000,  2: 500000,  3: 0},
    6: {1: 150000,  2: 900000,  3: 0},
    7: {1: 150000,  2: 1400000, 3: 0},
    8: {1: 150000,  2: 1400000, 3: 750000},
    9: {1: 150000,  2: 1400000, 3: 1750000},
    10: {1: 150000, 2: 1400000, 3: 3000000}, 
}

CELL_CYCLES = {
    0: [],
    1: ["coal_block.png", "emerald_block.png", "redstone_block.png"],
    2: ["coal.png", "diamond.png", "emerald.png", "redstone_block.png"],
    3: ["coal.png", "diamond.png", "redstone_block.png"],
    4: ["coal_block.png", "redstone_block.png"],
}

# Grid Layout (Celltype,Powdertype,Powdervalue)    1=ability,mithril 2=perk,gemstone 3=singleperk,glacite
GRID_DATA = """
(1,0,0|2,3,5335845|2,3,2423618|2,3,4705857|2,3,3683370|2,3,2544096|1,0,0|0,0,0)
(0,0,0|2,3,917130|0,0,0|2,3,2114821|0,0,0|2,3,1267045|0,0,0|0,0,0)
(3,0,0|2,3,2114821|2,3,1267045|2,3,4644659|2,3,2544096|2,3,917130|3,0,0|0,0,0)
(0,0,0|2,2,3683370|0,0,0|2,2,3683370|0,0,0|2,2,3683370|0,0,0|0,0,0)
(1,0,0|2,2,917130|2,2,945621|2,2,2277033|2,2,1502539|2,2,917130|1,0,0|0,0,0)
(0,0,0|3,0,0|0,0,0|4,0,0|0,0,0|3,0,0|0,0,0|0,0,0)
(3,0,0|2,2,917130|2,2,3792862|2,2,6646936|2,2,917130|2,2,1267045|3,0,0)
(0,0,0|2,1,1502539|0,0,0|2,1,4644659|0,0,0|2,1,93838|0,0,0|0,0,0)
(0,0,0|1,0,0|3,0,0|2,1,2114821|2,1,0|1,0,0|0,0,0|0,0,0)
(0,0,0|0,0,0|0,0,0|2,1,1758267|0,0,0|0,0,0|0,0,0|0,0,0)
"""

def parse_grid(grid_str):
    parsed_rows = []
    for line in grid_str.strip().splitlines():
        line = line.strip()
        if not line:
            continue
        cells_raw = line.strip("()").split("|")
        row_cells = []
        for cell in cells_raw:
            parts = [int(x.strip()) for x in cell.split(",")]
            while len(parts) < 3:
                parts.append(0)
            row_cells.append(tuple(parts))
        parsed_rows.append(row_cells)
    return parsed_rows

ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("hotm.planner.app.1")
root = tk.Tk()
root.title("HOTM EDITOR")
root.configure(bg="#c6c6c6")
icon = tk.PhotoImage(file=os.path.join(TEXTURES_DIR, "hotm_icon.png"))
root.iconphoto(False, icon)

bg_full_path = os.path.join(TEXTURES_DIR, BG_PATH)
bg_raw = Image.open(bg_full_path)
orig_w, orig_h = bg_raw.size

canvas = tk.Canvas(root, bg="#c6c6c6", highlightthickness=0)
canvas.pack()

frame_raw = Image.open(os.path.join(TEXTURES_DIR, "title_border.png")).convert("RGBA")
pixels = frame_raw.getdata()
frame_raw.putdata([
    (255, 255, 255, 0) if (r > 240 and g > 240 and b > 240) else (r, g, b, a)
    for r, g, b, a in pixels
])

powder_rows = [
    (1, "mithril.png", "Mithril", "#002900"),
    (2, "gemstone.png", "Gemstone", "#3e153e"),
    (3, "glacite.png", "Glacite", "#153e3e"),
]

cotm_var = tk.IntVar(value=0)
cotm_dropdown = ttk.Combobox(
    root,
    textvariable=cotm_var,
    values=[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
    state="readonly",
    width=5,
    font=("System", max(9, int(9 * SCALE)), "bold")
)

scale_var = tk.StringVar(value="100%")
scale_dropdown = ttk.Combobox(
    root,
    textvariable=scale_var,
    values=["75%", "100%", "125%", "150%", "175%", "200%"],
    state="readonly",
    width=7,
    font=("System", max(9, int(9 * SCALE)), "bold")
)
scale_dropdown.place(relx=1.0, x=-10, y=10, anchor="ne")

extra_images_tk = []
powder_text_ids = {}
cotm_text_ids = {}
image_cache = {}
slot_data = {}
saved_states = {}
perk_count_id = None
bg_tk = None
frame_tk = None
canvas_w = 0
canvas_h = 0

def get_tk_image(filename):
    key = (filename, SCALE)
    if key not in image_cache:
        full_path = os.path.join(TEXTURES_DIR, filename)
        if not os.path.exists(full_path):
            print(f"ERROR: Could not find '{filename}' inside folder: {BASE_DIR}")
            print("Files actually in that folder:", os.listdir(BASE_DIR))
            raise FileNotFoundError(full_path)
        img = Image.open(full_path).convert("RGBA")
        img = img.resize((int(ICON_SIZE * SCALE), int(ICON_SIZE * SCALE)), Image.Resampling.NEAREST)
        image_cache[key] = ImageTk.PhotoImage(img)
    return image_cache[key]

def load_side_image(filename, size):
    image = Image.open(os.path.join(TEXTURES_DIR, filename)).convert("RGBA")
    image = image.resize((int(size * SCALE), int(size * SCALE)), Image.Resampling.NEAREST)
    photo = ImageTk.PhotoImage(image)
    extra_images_tk.append(photo)
    return photo

def update_sums(event=None):
    del event
    totals = {1: 0, 2: 0, 3: 0}
    active_perks = 0

    for data in slot_data.values():
        current_tex = data["cycle"][data["cycle_idx"]]

        if current_tex == TARGET_TEXTURE:
            v_type = data["val_type"]
            if v_type in totals:
                totals[v_type] += data["value"]

        if data["cell_type"] != 4 and current_tex not in ("coal.png", "coal_block.png"):
            active_perks += 1

    for val_type, (txt_id, label_name) in powder_text_ids.items():
        canvas.itemconfig(txt_id, text=f"{label_name}\n{totals[val_type]:,}")

    level = cotm_var.get()
    cotm_costs = COTM_COSTS.get(level, {1: 0, 2: 0, 3: 0})
    for val_type, (txt_id, label_name) in cotm_text_ids.items():
        canvas.itemconfig(txt_id, text=f"COTM {label_name}\n{cotm_costs[val_type]:,}")

    canvas.itemconfig(perk_count_id, text=f"Tokens Used {active_perks}")

cotm_dropdown.bind("<<ComboboxSelected>>", update_sums)

def cycle_texture(event, canvas_item_id, step=1):
    del event
    data = slot_data[canvas_item_id]
    cycle_list = data["cycle"]

    next_idx = (data["cycle_idx"] + step) % len(cycle_list)
    data["cycle_idx"] = next_idx
    saved_states[data["pos"]] = next_idx

    next_filename = cycle_list[next_idx]
    canvas.itemconfig(canvas_item_id, image=get_tk_image(next_filename))
    update_sums()

grid = parse_grid(GRID_DATA)

def draw_ui(event=None):
    global SCALE, bg_tk, frame_tk, perk_count_id, canvas_w, canvas_h
    selected_scale = scale_var.get()
    try:
        SCALE = float(selected_scale.rstrip("%")) / 100
    except (AttributeError, ValueError):
        SCALE = 1.0

    canvas.delete("all")
    extra_images_tk.clear()
    powder_text_ids.clear()
    cotm_text_ids.clear()
    slot_data.clear()

    bg_scaled = bg_raw.resize((int(orig_w * SCALE), int(orig_h * SCALE)), Image.Resampling.NEAREST)
    bg_tk = ImageTk.PhotoImage(bg_scaled)

    canvas_w = int((orig_w + PAD_LEFT + PAD_RIGHT) * SCALE)
    canvas_h = int((orig_h + PAD_TOP + PAD_BOTTOM) * SCALE)

    canvas.config(width=canvas_w, height=canvas_h)
    canvas.create_image(int(PAD_LEFT * SCALE), int(PAD_TOP * SCALE), image=bg_tk, anchor="nw")

    canvas.create_text(
        int((PAD_LEFT + orig_w / 2) * SCALE),
        int((PAD_TOP + 18) * SCALE),
        text="Heart of the Mountain Editor",
        anchor="s",
        fill="#222222",
        font=("System", max(8, int(12 * SCALE)), "bold")
    )

    frame_w = int((orig_w + 30) * SCALE)
    frame_h = int((frame_raw.height * ((orig_w + 30) / frame_raw.width)) * SCALE)
    frame_scaled = frame_raw.resize((frame_w, frame_h), Image.Resampling.NEAREST)
    frame_tk = ImageTk.PhotoImage(frame_scaled)
    extra_images_tk.append(frame_tk)

    center_x = int((PAD_LEFT + orig_w / 2) * SCALE)
    top_y = int((PAD_TOP - 35) * SCALE)
    canvas.create_image(center_x, top_y, image=frame_tk, anchor="n")

    right_x = int((PAD_LEFT + orig_w) * SCALE)
    start_list_y = int((PAD_TOP + 63) * SCALE)
    row_spacing = int(48 * SCALE)

    for idx, (val_type, icon_file, label_name, text_color) in enumerate(powder_rows):
        y_pos = start_list_y + idx * row_spacing
        p_tk = load_side_image(icon_file, 26)
        canvas.create_image(right_x, y_pos, image=p_tk, anchor="w")
        txt_id = canvas.create_text(
            right_x + int(34 * SCALE),
            y_pos,
            text=f"{label_name}\n0",
            anchor="w",
            fill=text_color,
            font=("System", max(8, int(9 * SCALE)), "bold")
        )
        powder_text_ids[val_type] = (txt_id, label_name)

    cotm_y = start_list_y + len(powder_rows) * row_spacing + int(10 * SCALE)

    canvas.create_text(
        right_x + int(1 * SCALE),
        cotm_y - int(25 * SCALE),
        text="COTM",
        anchor="nw",
        fill="#222222",
        font=("System", max(8, int(9 * SCALE)), "bold")
    )

    cotm_dropdown.config(font=("System", max(8, int(9 * SCALE)), "bold"))
    canvas.create_window(
        right_x + int(50 * SCALE),
        cotm_y - int(26 * SCALE),
        window=cotm_dropdown,
        anchor="nw"
    )

    cotm_text_ids.clear()
    cotm_list_y = cotm_y + int(30 * SCALE)

    for idx, (val_type, icon_file, label_name, text_color) in enumerate(powder_rows):
        y_pos = cotm_list_y + idx * row_spacing

        p_tk = load_side_image(icon_file, 26)
        canvas.create_image(right_x, y_pos, image=p_tk, anchor="w")

        txt_id = canvas.create_text(
            right_x + int(34 * SCALE),
            y_pos,
            text=f"{label_name}\n0",
            anchor="w",
            fill=text_color,
            font=("System", max(8, int(9 * SCALE)), "bold")
        )
        cotm_text_ids[val_type] = (txt_id, label_name)

    perk_count_id = canvas.create_text(
        right_x + int(1 * SCALE),
        cotm_list_y + len(powder_rows) * row_spacing - int(18 * SCALE),
        text="Tokens Used",
        anchor="nw",
        fill="#222222",
        font=("System", max(8, int(9 * SCALE)), "bold")
    )

    for row_idx, row in enumerate(grid):
        for col_offset, (cell_type, val_type, custom_val) in enumerate(row):
            if cell_type == 0 or cell_type not in CELL_CYCLES or not CELL_CYCLES[cell_type]:
                continue

            col = col_offset + 1
            x = int((START_X + col * SLOT_SIZE + SLOT_SIZE // 2) * SCALE)
            y = int((START_Y + row_idx * SLOT_SIZE + SLOT_SIZE // 2) * SCALE)

            cycle_list = CELL_CYCLES[cell_type]
            c_idx = saved_states.get((row_idx, col_offset), 0)
            first_img = get_tk_image(cycle_list[c_idx])

            item_id = canvas.create_image(x, y, image=first_img, anchor="center")

            slot_data[item_id] = {
                "pos": (row_idx, col_offset),
                "cell_type": cell_type,
                "cycle": cycle_list,
                "cycle_idx": c_idx,
                "val_type": val_type,
                "value": custom_val
            }

            canvas.tag_bind(item_id, "<Button-1>", lambda event, cid=item_id: cycle_texture(event, cid, 1))
            canvas.tag_bind(item_id, "<Button-3>", lambda event, cid=item_id: cycle_texture(event, cid, -1))

    update_sums()
    if event is None:
        screen_w = root.winfo_screenwidth()
        x_pos = (screen_w - canvas_w) // 2
        y_pos = 50
        root.geometry(f"{canvas_w}x{canvas_h}+{x_pos}+{y_pos}")
    else:
        root.geometry(f"{canvas_w}x{canvas_h}")

scale_dropdown.bind("<<ComboboxSelected>>", draw_ui)
draw_ui()
root.mainloop()
