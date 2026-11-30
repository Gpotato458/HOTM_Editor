import ctypes
import array
import json
import os
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
import pygame
from PIL import Image, ImageTk

BASE_DIR = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
TEXTURES_DIR = os.path.join(BASE_DIR, "textures")
BG_PATH = "hotm_bg.png"
SCALE = 1.0
SCALE_OPTIONS = ("75%", "100%", "125%", "150%", "175%", "200%")
CLICK_SOUND_VOLUME = 5  # Shared volume from 0 (mute) to 100 (maximum).
RESET_PRESS_DURATION_MS = 65
RESET_TWIST_REVERSE_MS = 32
RESET_STEP_PAUSE_MS = 30
RESET_WAVE_INTERVAL_MS = 160
GRADIENT_ANIMATION_INTERVAL_MS = 60
SHIFT_MASK = 0x0001
CONTROL_MASK = 0x0004
ORANGE_ACCENT_COLOR = (255, 165, 0)
POWDER_ACCENT_COLORS = {
    1: (0, 168, 0),
    2: (252, 84, 252),
    3: (84, 252, 252),
}
EMBEDDED_USE_INSTRUCTIONS = """## Use

- Left-click a perk to cycle forward.
- Right-click a perk to cycle backward.
- Hold **Shift** while dragging to cycle each perk you pass over on release.
- Hold **Ctrl** while clicking to set a perk to coal; **Ctrl+Shift-drag** sets every crossed perk to coal on release.

- Open **File > Save Build** or **File > Open Build** to keep named builds.
- Changes are automatically saved locally and restored the next time you run the app.
- Use **Reset** to cycle perks back to coal
- Choose **Help > Instructions** to view the usage instructions in a separate window."""

START_X = 25.5
START_Y = 60
SLOT_SIZE = 36
ICON_SIZE = 32

PAD_LEFT = 20
PAD_RIGHT = 167
PAD_TOP = 35
PAD_BOTTOM = 35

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
(0,0,0|1,0,0|3,0,0|2,1,2114821|2,1,2544096|1,0,0|0,0,0|0,0,0)
(0,0,0|0,0,0|0,0,0|2,1,1758267|0,0,0|0,0,0|0,0,0|0,0,0)
"""

POWDER_ROWS = [
    (1, "mithril.png", "Mithril", "#002900"),
    (2, "gemstone.png", "Gemstone", "#3e153e"),
    (3, "glacite.png", "Glacite", "#153e3e"),
]


def parse_grid(grid_str):
    parsed_rows = []
    for line in grid_str.strip().splitlines():
        line = line.strip()
        if not line:
            continue
        cells_raw = line.strip("()").split("|")
        row_cells = []
        for cell in cells_raw:
            parts = [int(value.strip()) for value in cell.split(",")]
            if len(parts) != 3:
                raise ValueError("Each grid cell must contain three values")
            row_cells.append(tuple(parts))
        parsed_rows.append(row_cells)
    return parsed_rows


def calculate_build_stats(grid, saved_states):
    totals = {1: 0, 2: 0, 3: 0}
    active_perks = 0
    for row_idx, row in enumerate(grid):
        for col_idx, (cell_type, powder_type, powder_value) in enumerate(row):
            cycle = CELL_CYCLES.get(cell_type)
            if not cycle:
                continue
            cycle_idx = saved_states.get(f"{row_idx},{col_idx}", 0)
            if not isinstance(cycle_idx, int) or not 0 <= cycle_idx < len(cycle):
                cycle_idx = 0
            texture = cycle[cycle_idx]
            if texture == TARGET_TEXTURE and powder_type in totals:
                totals[powder_type] += powder_value
            if cell_type != 4 and texture not in ("coal.png", "coal_block.png"):
                active_perks += 1
    return totals, active_perks


def reset_wave_positions(grid):
    positions = [
        (row_idx, col_idx)
        for row_idx, row in enumerate(grid)
        for col_idx, cell in enumerate(row)
        if CELL_CYCLES.get(cell[0])
    ]
    rightmost_col = max(pos[1] for pos in positions)
    return sorted(
        positions,
        key=lambda pos: (pos[0] + rightmost_col - pos[1], pos[0], -pos[1]),
    )


def reset_wave_groups(grid):
    positions = reset_wave_positions(grid)
    groups = []
    group_size = 1
    offset = 0
    while offset < len(positions):
        groups.append(positions[offset:offset + group_size])
        offset += group_size
        group_size += 1
    return groups


def normalize_click_audio(raw_audio):
    samples = array.array("h")
    samples.frombytes(raw_audio)
    if not samples:
        return raw_audio

    peak = max(abs(sample) for sample in samples)
    if peak == 0:
        return raw_audio

    gain = min(4.0, 28000 / peak)
    if gain == 1:
        return raw_audio
    return array.array("h", (round(sample * gain) for sample in samples)).tobytes()


def make_right_edge_gradient(width, height):
    base_color = (198, 198, 198)
    edge_color = (172, 172, 172)
    gradient = Image.new("RGB", (max(1, width), 1))
    pixels = []
    for x in range(gradient.width):
        blend = x / max(1, gradient.width - 1)
        pixels.append(tuple(
            round(base + (edge - base) * blend)
            for base, edge in zip(base_color, edge_color)
        ))
    gradient.putdata(pixels)
    return gradient.resize((gradient.width, max(1, height)), Image.Resampling.BILINEAR)


def make_powder_gradient(width, height, accent_color):
    base_color = (198, 198, 198)
    strength = 0.22
    gradient = Image.new("RGB", (max(1, width), 1))
    pixels = []
    for x in range(gradient.width):
        blend = strength * x / max(1, gradient.width - 1)
        pixels.append(tuple(
            round(base + (accent - base) * blend)
            for base, accent in zip(base_color, accent_color)
        ))
    gradient.putdata(pixels)
    return gradient.resize((gradient.width, max(1, height)), Image.Resampling.BILINEAR)


def next_gradient_position(current, minimum, maximum, direction, step=1):
    if minimum >= maximum:
        return minimum, direction
    position = current + direction * step
    if position <= minimum:
        return minimum, 1
    if position >= maximum:
        return maximum, -1
    return position, direction


def read_use_instructions(readme_path):
    with open(readme_path, "r", encoding="utf-8") as readme_file:
        lines = readme_file.read().splitlines()
    start = next(
        (index for index, line in enumerate(lines) if line.strip() == "## Use"),
        None,
    )
    if start is None:
        raise ValueError("README.md does not contain a '## Use' section")
    end = next(
        (
            index for index in range(start + 1, len(lines))
            if lines[index].startswith("#")
            or (
                len(lines[index].strip()) >= 3
                and len(set(lines[index].strip())) == 1
                and lines[index].strip()[0] in "-*_"
            )
        ),
        len(lines),
    )
    instructions = "\n".join(lines[start:end]).strip()
    if not instructions:
        raise ValueError("README.md has an empty '## Use' section")
    return instructions


def load_use_instructions(readme_path=None):
    if readme_path is None:
        return EMBEDDED_USE_INSTRUCTIONS
    return read_use_instructions(readme_path)


def restart_command_args(executable, argv, frozen):
    if frozen:
        return [executable, *argv[1:]]
    return [executable, os.path.abspath(argv[0]), *argv[1:]]


def default_config_path():
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        return os.path.join(local_app_data, "HOTM Editor", "build.json")
    return os.path.join(os.path.expanduser("~"), ".hotm-editor-build.json")


def read_build(path):
    with open(path, "r", encoding="utf-8") as build_file:
        data = json.load(build_file)
    if not isinstance(data, dict):
        raise ValueError("Build file must contain a JSON object")
    return data


def parse_saved_states(states, grid):
    if not isinstance(states, dict):
        return {}
    valid_states = {}
    for key, index in states.items():
        if not isinstance(key, str) or key.count(",") != 1 or not isinstance(index, int):
            continue
        try:
            row_idx, col_idx = (int(value) for value in key.split(","))
            cell_type = grid[row_idx][col_idx][0]
            cycle = CELL_CYCLES.get(cell_type, [])
        except (ValueError, IndexError):
            continue
        if 0 <= index < len(cycle):
            valid_states[key] = index
    return valid_states


class HotmApp:
    def __init__(self, root):
        global SCALE
        self.root = root
        self.grid = parse_grid(GRID_DATA)
        self.config_path = default_config_path()
        self.saved_states = {}
        self.scale = "125%"
        self.cotm = 0
        try:
            self._apply_build(read_build(self.config_path))
        except FileNotFoundError:
            pass
        except (OSError, ValueError, json.JSONDecodeError) as error:
            messagebox.showerror("Could not load saved build", str(error), parent=root)

        self.scale = "125%"
        SCALE = float(self.scale.rstrip("%")) / 100
        self.root.title("HOTM EDITOR")
        self.root.configure(bg="#c6c6c6")
        if sys.platform == "win32":
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("hotm.planner.app.1")
        icon_path = os.path.join(TEXTURES_DIR, "hotm_icon.png")
        self.icon = tk.PhotoImage(file=icon_path)
        root.iconphoto(False, self.icon)

        self._create_menu()
        self.canvas = tk.Canvas(root, bg="#c6c6c6", highlightthickness=0)
        self.canvas.pack()
        self.canvas.bind("<Motion>", self._update_hover_glow)
        self.canvas.bind("<Leave>", self._clear_hover_glow)
        self.canvas.bind("<ButtonPress-1>", self._on_mouse_press)
        self.canvas.bind("<ButtonPress-3>", self._on_mouse_press)
        self.canvas.bind("<B1-Motion>", self._on_drag_motion)
        self.canvas.bind("<B3-Motion>", self._on_drag_motion)
        self.root.bind_all("<ButtonRelease-1>", self._on_mouse_release, add="+")
        self.root.bind_all("<ButtonRelease-3>", self._on_mouse_release, add="+")

        self.bg_raw = Image.open(os.path.join(TEXTURES_DIR, BG_PATH))
        self.orig_w, self.orig_h = self.bg_raw.size
        self.frame_raw = Image.open(os.path.join(TEXTURES_DIR, "title_border.png")).convert("RGBA")
        pixels = self.frame_raw.getdata()
        self.frame_raw.putdata([
            (255, 255, 255, 0) if r > 240 and g > 240 and b > 240 else (r, g, b, a)
            for r, g, b, a in pixels
        ])

        self.scale_var = tk.StringVar(value=self.scale)
        self.cotm_var = tk.IntVar(value=self.cotm)
        self.scale_dropdown = ttk.Combobox(
            root,
            textvariable=self.scale_var,
            values=SCALE_OPTIONS,
            state="readonly",
            width=7,
            font=("System", max(9, int(9 * SCALE)), "bold"),
        )
        self.cotm_dropdown = ttk.Combobox(
            root,
            textvariable=self.cotm_var,
            values=list(range(11)),
            state="readonly",
            width=5,
            font=("System", max(9, int(9 * SCALE)), "bold"),
        )
        self.reset_button = ttk.Button(root, text="Reset", command=self.start_reset)
        self.scale_dropdown.bind("<<ComboboxSelected>>", self._on_scale_selected)
        self.cotm_dropdown.bind("<<ComboboxSelected>>", self._on_cotm_selected)
        for dropdown in (self.scale_dropdown, self.cotm_dropdown):
            dropdown.bind("<Escape>", self._clear_dropdown_focus, add="+")

        self.extra_images_tk = []
        self.powder_text_ids = {}
        self.cotm_text_ids = {}
        self.image_cache = {}
        self.slot_data = {}
        self.perk_count_id = None
        self.hover_item_id = None
        self.hover_glow_ids = []
        self.hover_glow_item_ids = ()
        self.pressed_item_id = None
        self.pressed_button = None
        self.pressed_ctrl = False
        self.shift_drag = False
        self.drag_seen = set()
        self.drag_actions = []
        self.drag_action_queue = []
        self.drag_in_progress = False
        self.click_sounds = {}
        self.audio_warning_shown = False
        self.reset_in_progress = False
        self.reset_waves = []
        self.reset_wave_index = 0
        self.reset_pending = set()
        self.gradient_item_id = None
        self.gradient_min_x = 0
        self.gradient_max_x = 0
        self.gradient_direction = -1
        self.gradient_animation_id = None
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.draw_ui()
        self.gradient_animation_id = self.root.after(
            GRADIENT_ANIMATION_INTERVAL_MS,
            self._animate_gradient,
        )
        self.root.after(100, self._apply_startup_scale)

    def _apply_startup_scale(self):
        self.scale_var.set("150%")
        self.draw_ui()

    def _on_scale_selected(self, event=None):
        del event
        self.draw_ui()
        self._clear_dropdown_focus()

    def _on_cotm_selected(self, event=None):
        self.update_sums(event=event)
        self._clear_dropdown_focus()

    def _clear_dropdown_focus(self, event=None):
        del event
        self.root.after_idle(self.root.focus_set)

    def _create_menu(self):
        menu = tk.Menu(self.root)
        file_menu = tk.Menu(menu, tearoff=False)
        file_menu.add_command(label="Open Build...", accelerator="Ctrl+O", command=self.load_build)
        file_menu.add_command(label="Save Build...", accelerator="Ctrl+S", command=self.save_build)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.destroy)
        menu.add_cascade(label="File", menu=file_menu)
        help_menu = tk.Menu(menu, tearoff=False)
        help_menu.add_command(label="Restart", command=self.restart_program)
        help_menu.add_command(label="Instructions", command=self.show_instructions)
        menu.add_cascade(label="Help", menu=help_menu)
        self.root.config(menu=menu)
        self.root.bind("<Control-o>", self.load_build)
        self.root.bind("<Control-s>", self.save_build)

    def show_instructions(self):
        executable_dir = os.path.dirname(os.path.abspath(sys.executable))
        source_dir = os.path.dirname(os.path.abspath(__file__))
        readme_candidates = [
            os.path.join(BASE_DIR, "README.md"),
            os.path.join(executable_dir, "README.md"),
            os.path.join(source_dir, "README.md"),
        ]
        readme_path = next(
            (path for path in readme_candidates if os.path.isfile(path)),
            None,
        )
        try:
            instructions = load_use_instructions(readme_path)
        except (OSError, ValueError) as error:
            messagebox.showerror(
                "Could not open instructions",
                str(error),
                parent=self.root,
            )
            return
        window = tk.Toplevel(self.root)
        window.title("HOTM Instructions")
        window.minsize(420, 300)
        window.transient(self.root)
        frame = ttk.Frame(window, padding=10)
        frame.pack(fill="both", expand=True)
        text = tk.Text(
            frame,
            wrap="word",
            width=78,
            height=24,
            padx=10,
            pady=8,
            font=("System", 10),
        )
        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=text.yview)
        text.configure(yscrollcommand=scrollbar.set)
        text.insert("1.0", instructions)
        text.configure(state="disabled")
        text.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    def restart_program(self):
        self.save_config()
        if pygame.mixer.get_init() is not None:
            pygame.mixer.quit()
        arguments = restart_command_args(
            sys.executable,
            sys.argv,
            getattr(sys, "frozen", False),
        )
        try:
            os.execl(sys.executable, *arguments)
        except OSError as error:
            messagebox.showerror(
                "Could not restart",
                str(error),
                parent=self.root,
            )

    def _apply_build(self, data):
        self.saved_states = parse_saved_states(data.get("states", {}), self.grid)
        scale = data.get("scale", self.scale)
        if scale in SCALE_OPTIONS:
            self.scale = scale
        cotm = data.get("cotm", self.cotm)
        if isinstance(cotm, int) and 0 <= cotm <= 10:
            self.cotm = cotm

    def _build_data(self):
        return {
            "states": self.saved_states,
            "scale": self.scale_var.get(),
            "cotm": self.cotm_var.get(),
        }

    def get_tk_image(self, filename, pressed=False, rotation=0):
        key = (filename, SCALE, pressed, rotation)
        if key not in self.image_cache:
            full_path = os.path.join(TEXTURES_DIR, filename)
            if not os.path.exists(full_path):
                raise FileNotFoundError(full_path)
            img = Image.open(full_path).convert("RGBA")
            multiplier = 1.05 if pressed else 1
            size = int(ICON_SIZE * SCALE * multiplier)
            img = img.resize((size, size), Image.Resampling.NEAREST)
            if rotation:
                img = img.rotate(rotation, resample=Image.Resampling.BICUBIC)
            self.image_cache[key] = ImageTk.PhotoImage(img)
        return self.image_cache[key]

    def load_side_image(self, filename, size):
        image = Image.open(os.path.join(TEXTURES_DIR, filename)).convert("RGBA")
        image = image.resize((int(size * SCALE), int(size * SCALE)), Image.Resampling.NEAREST)
        photo = ImageTk.PhotoImage(image)
        self.extra_images_tk.append(photo)
        return photo

    def update_sums(self, event=None, save=True):
        del event
        totals, active_perks = calculate_build_stats(self.grid, self.saved_states)
        for val_type, (text_id, label_name) in self.powder_text_ids.items():
            self.canvas.itemconfig(text_id, text=f"{label_name}\n{totals[val_type]:,}")

        cotm_costs = COTM_COSTS.get(self.cotm_var.get(), {1: 0, 2: 0, 3: 0})
        for val_type, (text_id, label_name) in self.cotm_text_ids.items():
            self.canvas.itemconfig(text_id, text=f"COTM {label_name}\n{cotm_costs[val_type]:,}")

        self.canvas.itemconfig(self.perk_count_id, text=f"Tokens Used {active_perks}")
        if save:
            self.save_config()

    def cycle_texture(self, canvas_item_id, step=1, save=True):
        data = self.slot_data[canvas_item_id]
        cycle = data["cycle"]
        next_idx = (data["cycle_idx"] + step) % len(cycle)
        data["cycle_idx"] = next_idx
        self.saved_states[data["key"]] = next_idx
        self.canvas.itemconfig(canvas_item_id, image=self.get_tk_image(cycle[next_idx]))
        self.update_sums(save=save)

    def draw_ui(self, event=None):
        global SCALE
        del event
        try:
            SCALE = float(self.scale_var.get().rstrip("%")) / 100
        except (AttributeError, ValueError):
            SCALE = 1.0
        self.scale = self.scale_var.get()

        self.canvas.delete("all")
        self.extra_images_tk.clear()
        self.powder_text_ids.clear()
        self.cotm_text_ids.clear()
        self.slot_data.clear()
        self.hover_item_id = None
        self.hover_glow_ids = []
        self.hover_glow_item_ids = ()

        bg_scaled = self.bg_raw.resize((int(self.orig_w * SCALE), int(self.orig_h * SCALE)), Image.Resampling.NEAREST)
        self.bg_tk = ImageTk.PhotoImage(bg_scaled)
        canvas_w = int((self.orig_w + PAD_LEFT + PAD_RIGHT) * SCALE)
        canvas_h = int((self.orig_h + PAD_TOP + PAD_BOTTOM) * SCALE)
        self.canvas.config(width=canvas_w, height=canvas_h)
        self.canvas.create_image(int(PAD_LEFT * SCALE), int(PAD_TOP * SCALE), image=self.bg_tk, anchor="nw")
        right_x = int((PAD_LEFT + self.orig_w) * SCALE)
        self.gradient_item_id = None
        self.gradient_min_x = right_x
        self.gradient_max_x = right_x
        gradient_width = (canvas_w - right_x) // 2
        if gradient_width > 0:
            self.gradient_max_x = canvas_w - gradient_width
            self.gradient_direction = -1
            gradient = make_right_edge_gradient(gradient_width, canvas_h)
            self.gradient_tk = ImageTk.PhotoImage(gradient)
            self.extra_images_tk.append(self.gradient_tk)
            self.gradient_item_id = self.canvas.create_image(
                self.gradient_max_x,
                0,
                image=self.gradient_tk,
                anchor="nw",
            )

        self.canvas.create_text(
            int((PAD_LEFT + self.orig_w / 2) * SCALE),
            int((PAD_TOP + 18) * SCALE),
            text="Heart of the Mountain Editor",
            anchor="s",
            fill="#222222",
            font=("System", max(8, int(12 * SCALE)), "bold"),
        )

        frame_w = int((self.orig_w + 30) * SCALE)
        frame_h = int((self.frame_raw.height * ((self.orig_w + 30) / self.frame_raw.width)) * SCALE)
        frame_scaled = self.frame_raw.resize((frame_w, frame_h), Image.Resampling.NEAREST)
        self.frame_tk = ImageTk.PhotoImage(frame_scaled)
        self.extra_images_tk.append(self.frame_tk)
        center_x = int((PAD_LEFT + self.orig_w / 2) * SCALE)
        self.canvas.create_image(center_x, int((PAD_TOP - 35) * SCALE), image=self.frame_tk, anchor="n")

        start_list_y = int((PAD_TOP + 63) * SCALE)
        row_spacing = int(48 * SCALE)
        for idx, (val_type, icon_file, label_name, text_color) in enumerate(POWDER_ROWS):
            y_pos = start_list_y + idx * row_spacing
            self._draw_row_gradient(
                POWDER_ACCENT_COLORS[val_type],
                right_x,
                canvas_w,
                y_pos,
            )
            icon = self.load_side_image(icon_file, 26)
            self.canvas.create_image(right_x, y_pos, image=icon, anchor="w")
            text_id = self.canvas.create_text(
                right_x + int(34 * SCALE), y_pos,
                text=f"{label_name}\n0", anchor="w", fill=text_color,
                font=("System", max(8, int(9 * SCALE)), "bold"),
            )
            self.powder_text_ids[val_type] = (text_id, label_name)

        cotm_y = start_list_y + len(POWDER_ROWS) * row_spacing + int(10 * SCALE)
        self._draw_row_gradient(
            ORANGE_ACCENT_COLOR,
            right_x,
            canvas_w,
            cotm_y - int(13 * SCALE),
        )
        self.canvas.create_text(
            right_x + int(1 * SCALE), cotm_y - int(25 * SCALE),
            text="COTM", anchor="nw", fill="#222222",
            font=("System", max(8, int(9 * SCALE)), "bold"),
        )
        self.cotm_dropdown.config(font=("System", max(8, int(9 * SCALE)), "bold"))
        self.canvas.create_window(
            right_x + int(50 * SCALE), cotm_y - int(26 * SCALE),
            window=self.cotm_dropdown, anchor="nw",
        )
        cotm_list_y = cotm_y + int(30 * SCALE)
        for idx, (val_type, icon_file, label_name, text_color) in enumerate(POWDER_ROWS):
            y_pos = cotm_list_y + idx * row_spacing
            self._draw_row_gradient(
                POWDER_ACCENT_COLORS[val_type],
                right_x,
                canvas_w,
                y_pos,
            )
            icon = self.load_side_image(icon_file, 26)
            self.canvas.create_image(right_x, y_pos, image=icon, anchor="w")
            text_id = self.canvas.create_text(
                right_x + int(34 * SCALE), y_pos,
                text=f"{label_name}\n0", anchor="w", fill=text_color,
                font=("System", max(8, int(9 * SCALE)), "bold"),
            )
            self.cotm_text_ids[val_type] = (text_id, label_name)

        tokens_y = cotm_list_y + len(POWDER_ROWS) * row_spacing - int(18 * SCALE)
        self._draw_row_gradient(
            ORANGE_ACCENT_COLOR,
            right_x,
            canvas_w,
            tokens_y + int(9 * SCALE),
            height=30,
        )
        self.perk_count_id = self.canvas.create_text(
            right_x + int(1 * SCALE),
            tokens_y,
            text="Tokens Used",
            anchor="nw",
            fill="#222222",
            font=("System", max(8, int(9 * SCALE)), "bold"),
        )

        for row_idx, row in enumerate(self.grid):
            for col_offset, (cell_type, val_type, custom_val) in enumerate(row):
                cycle = CELL_CYCLES.get(cell_type)
                if not cycle:
                    continue
                col = col_offset + 1
                x = int((START_X + col * SLOT_SIZE + SLOT_SIZE // 2) * SCALE)
                y = int((START_Y + row_idx * SLOT_SIZE + SLOT_SIZE // 2) * SCALE)
                key = f"{row_idx},{col_offset}"
                c_idx = self.saved_states.get(key, 0)
                if not 0 <= c_idx < len(cycle):
                    c_idx = 0
                first_img = self.get_tk_image(cycle[c_idx])
                item_id = self.canvas.create_image(x, y, image=first_img, anchor="center")
                self.slot_data[item_id] = {
                    "key": key,
                    "pos": (row_idx, col_offset),
                    "cell_type": cell_type,
                    "cycle": cycle,
                    "cycle_idx": c_idx,
                    "val_type": val_type,
                    "value": custom_val,
                }
        self.scale_dropdown.place(relx=1.0, x=-10, y=10, anchor="ne")
        self.reset_button.place(relx=1.0, x=-105, y=10, anchor="ne")
        self.update_sums()
        self.root.update_idletasks()
        window_w = max(canvas_w, self.root.winfo_reqwidth())
        window_h = max(canvas_h, self.root.winfo_reqheight())
        self.root.minsize(window_w, window_h)
        if not hasattr(self, "window_positioned"):
            screen_w = self.root.winfo_screenwidth()
            x_pos = (screen_w - window_w) // 2
            self.root.geometry(f"{window_w}x{window_h}+{x_pos}+50")
            self.window_positioned = True
        else:
            self.root.geometry(f"{window_w}x{window_h}")

    def _animate_gradient(self):
        self.gradient_animation_id = self.root.after(
            GRADIENT_ANIMATION_INTERVAL_MS,
            self._animate_gradient,
        )
        if self.gradient_item_id is None:
            return
        coordinates = self.canvas.coords(self.gradient_item_id)
        if len(coordinates) < 2:
            return
        position, self.gradient_direction = next_gradient_position(
            coordinates[0],
            self.gradient_min_x,
            self.gradient_max_x,
            self.gradient_direction,
        )
        self.canvas.coords(self.gradient_item_id, position, coordinates[1])

    def _draw_row_gradient(self, accent_color, right_x, canvas_w, y_pos, height=38):
        x_pos = right_x - int(8 * SCALE)
        width = max(1, canvas_w - x_pos)
        height = max(1, int(height * SCALE))
        image = make_powder_gradient(
            width,
            height,
            accent_color,
        )
        gradient_tk = ImageTk.PhotoImage(image)
        self.extra_images_tk.append(gradient_tk)
        self.canvas.create_image(
            x_pos,
            y_pos - int(height / 2),
            image=gradient_tk,
            anchor="nw",
        )

    def _update_hover_glow(self, event):
        if self.pressed_item_id is not None and self.shift_drag:
            self._set_hover_glow(self.drag_actions)
            return
        overlaps = self.canvas.find_overlapping(event.x, event.y, event.x, event.y)
        item_id = next((item for item in reversed(overlaps) if item in self.slot_data), None)
        self._set_hover_glow([item_id] if item_id is not None else [])

    def _slot_highlight_bounds(self, item_id):
        row, col_offset = self.slot_data[item_id]["pos"]
        center_x = int(
            (START_X + (col_offset + 1) * SLOT_SIZE + SLOT_SIZE // 2) * SCALE
        )
        center_y = int(
            (START_Y + row * SLOT_SIZE + SLOT_SIZE // 2) * SCALE
        )
        half_size = SLOT_SIZE * SCALE / 2
        return (
            center_x - half_size,
            center_y - half_size,
            center_x + half_size,
            center_y + half_size,
        )

    def _highlight_segments(self, item_ids):
        selected_positions = {
            self.slot_data[item_id]["pos"]
            for item_id in item_ids
            if item_id in self.slot_data
        }
        horizontal = {}
        vertical = {}
        for item_id in item_ids:
            data = self.slot_data.get(item_id)
            if data is None:
                continue
            row, col = data["pos"]
            x1, y1, x2, y2 = self._slot_highlight_bounds(item_id)
            if (row - 1, col) not in selected_positions:
                horizontal.setdefault(y1, []).append((x1, x2))
            if (row + 1, col) not in selected_positions:
                horizontal.setdefault(y2, []).append((x1, x2))
            if (row, col - 1) not in selected_positions:
                vertical.setdefault(x1, []).append((y1, y2))
            if (row, col + 1) not in selected_positions:
                vertical.setdefault(x2, []).append((y1, y2))

        segments = []
        for y, intervals in horizontal.items():
            for x1, x2 in self._merge_highlight_intervals(intervals):
                segments.append((x1, y, x2, y))
        for x, intervals in vertical.items():
            for y1, y2 in self._merge_highlight_intervals(intervals):
                segments.append((x, y1, x, y2))
        return segments

    @staticmethod
    def _merge_highlight_intervals(intervals):
        if not intervals:
            return []
        intervals = sorted(intervals)
        merged = []
        start, end = intervals[0]
        for next_start, next_end in intervals[1:]:
            if next_start <= end:
                end = max(end, next_end)
            else:
                merged.append((start, end))
                start, end = next_start, next_end
        merged.append((start, end))
        return merged

    def _set_hover_glow(self, item_ids):
        item_ids = tuple(dict.fromkeys(
            item_id for item_id in item_ids if item_id in self.slot_data
        ))
        if item_ids == self.hover_glow_item_ids:
            return
        self._clear_hover_glow(force=True)
        if not item_ids:
            return
        for segment in self._highlight_segments(item_ids):
            glow_id = self.canvas.create_line(
                *segment,
                fill="#ffe78a",
                width=max(3, int(2.5 * SCALE)),
            )
            self.canvas.tag_raise(glow_id)
            self.hover_glow_ids.append(glow_id)
        self.hover_item_id = item_ids[0] if len(item_ids) == 1 else None
        self.hover_glow_item_ids = item_ids

    def _clear_hover_glow(self, event=None, force=False):
        del event
        if self.pressed_item_id is not None and self.shift_drag and not force:
            return
        for glow_id in self.hover_glow_ids:
            self.canvas.delete(glow_id)
        self.hover_item_id = None
        self.hover_glow_ids.clear()
        self.hover_glow_item_ids = ()

    def _slot_at(self, x, y):
        overlaps = self.canvas.find_overlapping(x, y, x, y)
        return next((item for item in reversed(overlaps) if item in self.slot_data), None)

    def _on_mouse_press(self, event):
        if self.reset_in_progress:
            return
        item_id = self._slot_at(event.x, event.y)
        if item_id is None:
            return
        if self.pressed_item_id is not None:
            self._restore_pressed_item()
        self._update_hover_glow(event)
        self.pressed_item_id = item_id
        self.pressed_button = event.num
        self.pressed_ctrl = bool(event.state & CONTROL_MASK)
        self.shift_drag = bool(event.state & SHIFT_MASK)
        self.drag_seen = {item_id}
        self.drag_actions = [item_id] if self.shift_drag else []
        self._set_slot_image(item_id, pressed=True)
        self._play_click_sound("click_down.mp3")

    def _on_drag_motion(self, event):
        if self.pressed_item_id is None or not self.shift_drag:
            return
        item_id = self._slot_at(event.x, event.y)
        if item_id is not None and item_id not in self.drag_seen:
            self.drag_seen.add(item_id)
            self.drag_actions.append(item_id)
            self._set_hover_glow(self.drag_actions)

    def _on_mouse_release(self, event):
        if self.pressed_item_id is None or event.num != self.pressed_button:
            return

        item_id = self.pressed_item_id
        button = self.pressed_button
        release_x = event.x_root - self.canvas.winfo_rootx()
        release_y = event.y_root - self.canvas.winfo_rooty()
        release_item_id = self._slot_at(release_x, release_y)
        should_cycle = release_item_id == item_id
        shift_drag = self.shift_drag
        ctrl = self.pressed_ctrl
        drag_actions = list(self.drag_actions)
        self._restore_pressed_item()
        self._play_click_sound("click_up.mp3")
        self.pressed_ctrl = False
        self.shift_drag = False
        self.drag_seen.clear()
        self.drag_actions.clear()
        self._set_hover_glow(
            [release_item_id] if release_item_id is not None else []
        )

        if shift_drag:
            if release_item_id is not None and release_item_id not in drag_actions:
                drag_actions.append(release_item_id)
            self._apply_drag_actions(drag_actions, ctrl, 1 if button == 1 else -1)
        elif should_cycle:
            if ctrl:
                self._set_slot_cycle_index(item_id, 0)
            else:
                self.cycle_texture(item_id, 1 if button == 1 else -1)

    def _apply_drag_actions(self, item_ids, set_to_coal, step):
        if not item_ids:
            return
        for item_id in item_ids:
            if item_id not in self.slot_data:
                continue
            if set_to_coal:
                self._set_slot_cycle_index(item_id, 0, save=False)
            else:
                self.cycle_texture(item_id, step, save=False)
        self.update_sums()

    def _set_slot_cycle_index(self, item_id, cycle_idx, save=True):
        data = self.slot_data.get(item_id)
        if data is None:
            return
        data["cycle_idx"] = cycle_idx
        self.saved_states[data["key"]] = cycle_idx
        self._set_slot_image(item_id, pressed=False)
        self.update_sums(save=save)

    def _set_slot_image(self, item_id, pressed, rotation=0):
        data = self.slot_data.get(item_id)
        if data is None:
            return
        filename = data["cycle"][data["cycle_idx"]]
        self.canvas.itemconfig(
            item_id,
            image=self.get_tk_image(filename, pressed=pressed, rotation=rotation),
        )

    def _restore_pressed_item(self):
        item_id = self.pressed_item_id
        self.pressed_item_id = None
        self.pressed_button = None
        self.pressed_ctrl = False
        self.shift_drag = False
        self.drag_seen.clear()
        self.drag_actions.clear()
        if item_id is not None:
            self._set_slot_image(item_id, pressed=False)

    def _play_click_sound(self, filename):
        path = os.path.join(TEXTURES_DIR, filename)
        if not os.path.isfile(path):
            return

        try:
            if pygame.mixer.get_init() is None:
                pygame.mixer.init(frequency=44100, size=-16, channels=2)
                pygame.mixer.set_num_channels(32)
            sound = self.click_sounds.get(filename)
            if sound is None:
                sound = pygame.mixer.Sound(path)
                sound = pygame.mixer.Sound(buffer=normalize_click_audio(sound.get_raw()))
                self.click_sounds[filename] = sound
            volume = max(0, min(100, int(CLICK_SOUND_VOLUME))) / 100
            sound.set_volume(volume)
            sound.play()
        except pygame.error as error:
            self._show_audio_error(error)

    def _show_audio_error(self, error):
        if self.audio_warning_shown:
            return
        self.audio_warning_shown = True
        messagebox.showwarning(
            "Could not play click sound",
            str(error),
            parent=self.root,
        )

    def close(self):
        if pygame.mixer.get_init() is not None:
            pygame.mixer.quit()
        self.root.destroy()

    def start_reset(self):
        if self.reset_in_progress:
            return
        self.reset_in_progress = True
        self.reset_button.configure(state="disabled")
        self.scale_dropdown.configure(state="disabled")
        self.cotm_dropdown.configure(state="disabled")

        slots_by_position = {
            data["pos"]: item_id for item_id, data in self.slot_data.items()
        }
        self.reset_pending = {
            item_id
            for item_id, data in self.slot_data.items()
            if data["cycle_idx"] != 0
        }
        self.reset_waves = [
            [
                slots_by_position[pos]
                for pos in wave
                if pos in slots_by_position and slots_by_position[pos] in self.reset_pending
            ]
            for wave in reset_wave_groups(self.grid)
        ]
        self.reset_waves = [wave for wave in self.reset_waves if wave]
        self.reset_wave_index = 0
        self._start_next_reset_wave()

    def _start_next_reset_wave(self):
        if self.reset_wave_index >= len(self.reset_waves):
            self._finish_reset_if_done()
            return
        wave = self.reset_waves[self.reset_wave_index]
        self.reset_wave_index += 1
        for item_id in wave:
            self._reset_one_step(item_id)
        if self.reset_wave_index < len(self.reset_waves):
            self.root.after(RESET_WAVE_INTERVAL_MS, self._start_next_reset_wave)
        else:
            self._finish_reset_if_done()

    def _finish_reset_if_done(self):
        if not self.reset_in_progress:
            return
        if self.reset_wave_index < len(self.reset_waves) or self.reset_pending:
            return
        self.reset_in_progress = False
        self.reset_button.configure(state="normal")
        self.scale_dropdown.configure(state="readonly")
        self.cotm_dropdown.configure(state="readonly")
        self.save_config()

    def _reset_one_step(self, item_id):
        if item_id not in self.reset_pending:
            return
        row, col = self.slot_data[item_id]["pos"]
        twist_direction = 1 if (row + col) % 2 == 0 else -1
        self._set_slot_image(item_id, pressed=True, rotation=twist_direction * 3)
        self.root.after(
            RESET_TWIST_REVERSE_MS,
            lambda: self._reverse_reset_twist(item_id, twist_direction),
        )
        self.root.after(
            RESET_PRESS_DURATION_MS,
            lambda: self._finish_reset_step(item_id),
        )

    def _reverse_reset_twist(self, item_id, direction):
        if item_id in self.reset_pending:
            self._set_slot_image(item_id, pressed=True, rotation=direction * -2)

    def _finish_reset_step(self, item_id):
        if item_id not in self.reset_pending:
            return
        self._set_slot_image(item_id, pressed=False)
        self.cycle_texture(item_id, save=False)
        if self.slot_data[item_id]["cycle_idx"] == 0:
            self.reset_pending.remove(item_id)
            self._finish_reset_if_done()
        else:
            self.root.after(
                RESET_STEP_PAUSE_MS,
                lambda: self._reset_one_step(item_id),
            )

    def save_config(self):
        try:
            directory = os.path.dirname(self.config_path)
            if directory:
                os.makedirs(directory, exist_ok=True)
            with open(self.config_path, "w", encoding="utf-8") as config_file:
                json.dump(self._build_data(), config_file, indent=2)
        except OSError as error:
            messagebox.showerror("Could not save build", str(error), parent=self.root)

    def save_build(self, event=None):
        del event
        if self.reset_in_progress:
            return
        path = filedialog.asksaveasfilename(
            parent=self.root,
            title="Save HOTM Build",
            defaultextension=".hotm.json",
            filetypes=[("HOTM Build", "*.hotm.json"), ("JSON", "*.json")],
        )
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as build_file:
                json.dump(self._build_data(), build_file, indent=2)
        except OSError as error:
            messagebox.showerror("Could not save build", str(error), parent=self.root)

    def load_build(self, event=None):
        del event
        if self.reset_in_progress:
            return
        path = filedialog.askopenfilename(
            parent=self.root,
            title="Open HOTM Build",
            filetypes=[("HOTM Build", "*.hotm.json"), ("JSON", "*.json")],
        )
        if not path:
            return
        try:
            self._apply_build(read_build(path))
        except (OSError, ValueError, json.JSONDecodeError) as error:
            messagebox.showerror("Could not open build", str(error), parent=self.root)
            return
        self.scale_var.set(self.scale)
        self.cotm_var.set(self.cotm)
        self.draw_ui()


def main():
    root = tk.Tk()
    app = HotmApp(root)
    del app
    root.mainloop()


if __name__ == "__main__":
    main()
