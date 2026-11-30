import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, call, patch

from HOTM import (
    CONTROL_MASK,
    GRADIENT_ANIMATION_INTERVAL_MS,
    GRID_DATA,
    HotmApp,
    ORANGE_ACCENT_COLOR,
    SHIFT_MASK,
    TEXTURES_DIR,
    calculate_build_stats,
    make_powder_gradient,
    make_right_edge_gradient,
    next_gradient_position,
    normalize_click_audio,
    parse_grid,
    read_use_instructions,
    reset_wave_groups,
    reset_wave_positions,
    restart_command_args,
)


class HotmLogicTests(unittest.TestCase):
    def test_parse_grid_accepts_the_full_tree(self):
        grid = parse_grid("""
(1,0,0|2,3,5335845)
(0,0,0|2,1,1502539)
""")
        self.assertEqual(grid, [
            [(1, 0, 0), (2, 3, 5335845)],
            [(0, 0, 0), (2, 1, 1502539)],
        ])

    def test_calculate_build_stats_counts_diamond_powder_only(self):
        grid = [
            [(2, 1, 100), (2, 2, 200), (2, 3, 300)],
        ]
        states = {"0,0": 1, "0,1": 2, "0,2": 0}
        totals, active_perks = calculate_build_stats(grid, states)
        self.assertEqual(totals, {1: 100, 2: 0, 3: 0})
        self.assertEqual(active_perks, 2)

    def test_calculate_build_stats_treats_invalid_state_as_empty(self):
        grid = [[(2, 1, 100)]]
        totals, active_perks = calculate_build_stats(grid, {"0,0": 99})
        self.assertEqual(totals, {1: 0, 2: 0, 3: 0})
        self.assertEqual(active_perks, 0)

    def test_marked_mithril_perk_counts_diamond_powder(self):
        grid = parse_grid(GRID_DATA)
        totals, _ = calculate_build_stats(grid, {"8,4": 1})
        self.assertEqual(totals[1], 2_544_096)

    def test_reset_wave_starts_at_top_right_and_moves_diagonally(self):
        positions = reset_wave_positions(parse_grid(GRID_DATA))
        self.assertEqual(positions[:5], [
            (0, 6),
            (0, 5),
            (0, 4),
            (1, 5),
            (2, 6),
        ])

    def test_reset_wave_groups_expand_one_two_three_at_a_time(self):
        groups = reset_wave_groups(parse_grid(GRID_DATA))
        self.assertEqual([len(group) for group in groups[:4]], [1, 2, 3, 4])

    def test_click_audio_normalization_raises_quiet_samples_without_clipping(self):
        import array

        original = array.array("h", [1000, -10000, 0]).tobytes()
        normalized = array.array("h")
        normalized.frombytes(normalize_click_audio(original))
        self.assertEqual(max(abs(sample) for sample in normalized), 28000)

    def test_click_sound_loads_from_textures_directory(self):
        app = HotmApp.__new__(HotmApp)
        app.click_sounds = {}
        decoded_sound = Mock()
        decoded_sound.get_raw.return_value = b"decoded"
        playable_sound = Mock()

        with (
            patch("HOTM.os.path.isfile", return_value=True),
            patch("HOTM.pygame.mixer.get_init", return_value=(44100, -16, 2)),
            patch(
                "HOTM.pygame.mixer.Sound",
                side_effect=[decoded_sound, playable_sound],
            ) as sound_factory,
            patch("HOTM.normalize_click_audio", return_value=b"normalized"),
        ):
            app._play_click_sound("click_down.mp3")

        sound_factory.assert_any_call(
            str(Path(TEXTURES_DIR) / "click_down.mp3")
        )

    def test_right_edge_gradient_fades_from_base_to_darker_gray(self):
        gradient = make_right_edge_gradient(5, 3)
        self.assertEqual(gradient.size, (5, 3))
        self.assertEqual(gradient.getpixel((0, 1)), (198, 198, 198))
        self.assertEqual(gradient.getpixel((4, 1)), (172, 172, 172))

    def test_sliding_gradient_bounces_within_background_edge_and_window(self):
        self.assertEqual(next_gradient_position(21, 20, 30, -1), (20, 1))
        self.assertEqual(next_gradient_position(29, 20, 30, 1), (30, -1))
        self.assertEqual(next_gradient_position(20, 20, 20, -1), (20, -1))

    def test_gradient_animation_moves_and_schedules_the_next_frame(self):
        app = HotmApp.__new__(HotmApp)
        app.root = Mock()
        app.root.after.return_value = "timer"
        app.canvas = Mock()
        app.canvas.coords.return_value = (30, 0)
        app.gradient_item_id = 5
        app.gradient_min_x = 20
        app.gradient_max_x = 30
        app.gradient_direction = -1

        app._animate_gradient()

        self.assertEqual(app.gradient_animation_id, "timer")
        app.root.after.assert_called_once_with(
            GRADIENT_ANIMATION_INTERVAL_MS,
            app._animate_gradient,
        )
        app.canvas.coords.assert_called_with(5, 29, 0)

    def test_powder_gradient_tints_from_background_toward_icon_accent(self):
        gradient = make_powder_gradient(2, 3, (0, 168, 0))
        self.assertEqual(gradient.size, (2, 3))
        self.assertEqual(gradient.getpixel((0, 1)), (198, 198, 198))
        self.assertEqual(gradient.getpixel((1, 1)), (154, 191, 154))

    def test_orange_gradient_matches_cotm_and_tokens_accent(self):
        gradient = make_powder_gradient(2, 1, ORANGE_ACCENT_COLOR)
        self.assertEqual(gradient.getpixel((1, 0)), (211, 191, 154))

    def test_row_gradient_reaches_the_window_edge(self):
        app = HotmApp.__new__(HotmApp)
        app.extra_images_tk = []
        app.canvas = Mock()
        with patch("HOTM.ImageTk.PhotoImage", return_value="gradient") as photo_image:
            app._draw_row_gradient(
                ORANGE_ACCENT_COLOR,
                right_x=100,
                canvas_w=267,
                y_pos=40,
            )
        self.assertEqual(photo_image.call_args.args[0].size, (175, 38))
        app.canvas.create_image.assert_called_once_with(
            92,
            21,
            image="gradient",
            anchor="nw",
        )

    def test_read_use_instructions_returns_the_readme_use_section(self):
        instructions = read_use_instructions(Path(__file__).with_name("README.md"))
        self.assertIn("## Use", instructions)
        self.assertIn("Ctrl+Shift-drag", instructions)

    def test_restart_arguments_work_for_source_and_frozen_app(self):
        source_args = restart_command_args(
            "python.exe",
            ["HOTM.py", "--safe"],
            frozen=False,
        )
        self.assertEqual(
            source_args,
            ["python.exe", str(Path("HOTM.py").resolve()), "--safe"],
        )
        self.assertEqual(
            restart_command_args(
                "HOTM.exe",
                ["HOTM.exe", "--safe"],
                frozen=True,
            ),
            ["HOTM.exe", "--safe"],
        )

    def test_startup_scale_finishes_at_150_percent(self):
        app = HotmApp.__new__(HotmApp)
        app.scale_var = Mock()
        app.draw_ui = Mock()

        app._apply_startup_scale()

        app.scale_var.set.assert_called_once_with("150%")
        app.draw_ui.assert_called_once_with()

    def test_dropdown_selection_moves_focus_back_to_window(self):
        app = HotmApp.__new__(HotmApp)
        app.root = Mock()

        app._clear_dropdown_focus()

        app.root.after_idle.assert_called_once_with(app.root.focus_set)

    def test_ctrl_shift_drag_collects_each_perk_once_and_applies_on_release(self):
        app = HotmApp.__new__(HotmApp)
        app.reset_in_progress = False
        app.slot_data = {
            1: {"pos": (0, 0)},
            2: {"pos": (0, 1)},
            3: {"pos": (0, 2)},
        }
        app.hover_item_id = None
        app.hover_glow_ids = []
        app.hover_glow_item_ids = ()
        app.pressed_item_id = None
        app.pressed_button = None
        app.pressed_ctrl = False
        app.shift_drag = False
        app.drag_seen = set()
        app.drag_actions = []
        app.canvas = Mock()
        app.canvas.find_overlapping.side_effect = lambda x, *_: [x] if x in app.slot_data else []
        app.canvas.create_line.return_value = 10
        app.canvas.winfo_rootx.return_value = 0
        app.canvas.winfo_rooty.return_value = 0
        app._set_slot_image = Mock()
        app._play_click_sound = Mock()
        app._apply_drag_actions = Mock()

        app._on_mouse_press(SimpleNamespace(
            x=1, y=5, num=1, state=SHIFT_MASK | CONTROL_MASK,
        ))
        app._on_drag_motion(SimpleNamespace(x=2, y=5))
        app._on_drag_motion(SimpleNamespace(x=2, y=5))
        app._on_drag_motion(SimpleNamespace(x=3, y=5))
        app._on_mouse_release(SimpleNamespace(
            x_root=3, y_root=5, num=1,
        ))

        app._apply_drag_actions.assert_called_once_with([1, 2, 3], True, 1)

    def test_drag_highlight_merges_neighbors_and_keeps_isolated_cells(self):
        app = HotmApp.__new__(HotmApp)
        app.slot_data = {
            1: {"pos": (0, 0)},
            2: {"pos": (0, 1)},
            3: {"pos": (2, 2)},
        }
        app.hover_item_id = None
        app.hover_glow_ids = []
        app.hover_glow_item_ids = ()
        app.pressed_item_id = None
        app.canvas = Mock()
        app.canvas.create_line.return_value = 10

        selected = [1, 2, 3]
        app._set_hover_glow(selected)

        first = app._slot_highlight_bounds(1)
        second = app._slot_highlight_bounds(2)
        isolated = app._slot_highlight_bounds(3)
        expected = {
            (first[0], first[1], second[2], first[1]),
            (first[0], first[3], second[2], first[3]),
            (first[0], first[1], first[0], first[3]),
            (second[2], second[1], second[2], second[3]),
            (isolated[0], isolated[1], isolated[2], isolated[1]),
            (isolated[0], isolated[3], isolated[2], isolated[3]),
            (isolated[0], isolated[1], isolated[0], isolated[3]),
            (isolated[2], isolated[1], isolated[2], isolated[3]),
        }
        actual_segments = app._highlight_segments(selected)
        self.assertEqual(set(actual_segments), expected)
        self.assertNotIn(
            (first[2], first[1], first[2], first[3]),
            actual_segments,
        )
        self.assertEqual(
            app.canvas.create_line.call_args_list,
            [call(*segment, fill="#ffe78a", width=3) for segment in actual_segments],
        )


if __name__ == "__main__":
    unittest.main()
