import contextlib
import io
import re
import sys
import tomllib
import types
import unittest
from pathlib import Path
from unittest.mock import MagicMock, Mock, patch

import autoskip_dialogue as autoskip


class ConfigurationTests(unittest.TestCase):
    def test_valid_configuration(self):
        config = autoskip.validate_configuration(
            {"WIDTH": "1920", "HEIGHT": "1080", "CONFIRM_BUTTON": "F", "DEVICE": "mnk"}
        )

        self.assertEqual((config.screen_width, config.screen_height), (1920, 1080))
        self.assertEqual(config.confirm_button, "f")
        self.assertEqual(config.device, "mnk")

    def test_defaults_blank_device_to_keyboard(self):
        dotenv = types.ModuleType("dotenv")
        dotenv.dotenv_values = Mock(return_value={
            "WIDTH": "1920",
            "HEIGHT": "1080",
            "CONFIRM_BUTTON": "f",
            "DEVICE": "",
        })
        dotenv.set_key = Mock()

        with patch.dict(autoskip.os.environ, {}, clear=True):
            with patch.dict(sys.modules, {"dotenv": dotenv}):
                config = autoskip.load_configuration()

        self.assertEqual(config.device, "mnk")
        dotenv.set_key.assert_called_once_with(
            str(autoskip.CONFIG_PATH), "DEVICE", "mnk", quote_mode="never"
        )

    def test_existing_configuration_is_not_rewritten_for_environment_override(self):
        dotenv = types.ModuleType("dotenv")
        dotenv.dotenv_values = Mock(return_value={
            "WIDTH": "1920",
            "HEIGHT": "1080",
            "CONFIRM_BUTTON": "f",
            "DEVICE": "mnk",
        })
        dotenv.set_key = Mock()

        with patch.dict(autoskip.os.environ, {"WIDTH": "2560"}, clear=True):
            with patch.dict(sys.modules, {"dotenv": dotenv}):
                config = autoskip.load_configuration()

        self.assertEqual(config.screen_width, 2560)
        dotenv.set_key.assert_not_called()

    def test_detects_resolution_and_prompts_for_missing_key(self):
        dotenv = types.ModuleType("dotenv")
        dotenv.dotenv_values = Mock(return_value={})
        dotenv.set_key = Mock()
        win32api = types.ModuleType("win32api")
        win32api.GetSystemMetrics = Mock(side_effect=(2560, 1440))
        input_func = Mock(return_value="F")

        with patch.dict(autoskip.os.environ, {}, clear=True):
            with patch.dict(sys.modules, {"dotenv": dotenv, "win32api": win32api}):
                with contextlib.redirect_stdout(io.StringIO()):
                    config = autoskip.load_configuration(input_func)

        self.assertEqual(config, autoskip.Configuration(2560, 1440, "f", "mnk"))
        input_func.assert_called_once()
        self.assertEqual(dotenv.set_key.call_count, 4)

    def test_rejects_invalid_resolution_and_key(self):
        with self.assertRaisesRegex(ValueError, "WIDTH and HEIGHT"):
            autoskip.validate_configuration(
                {"WIDTH": "wide", "HEIGHT": "1080", "CONFIRM_BUTTON": "f", "DEVICE": "mnk"}
            )
        with self.assertRaisesRegex(ValueError, "CONFIRM_BUTTON"):
            autoskip.validate_configuration(
                {"WIDTH": "1920", "HEIGHT": "1080", "CONFIRM_BUTTON": "enter", "DEVICE": "mnk"}
            )
        with self.assertRaisesRegex(ValueError, "DEVICE"):
            autoskip.validate_configuration(
                {"WIDTH": "1920", "HEIGHT": "1080", "CONFIRM_BUTTON": "f", "DEVICE": "gamepad"}
            )


class DependencyManifestTests(unittest.TestCase):
    def test_project_and_lock_direct_dependencies_match(self):
        project = tomllib.loads(Path("pyproject.toml").read_text(encoding="utf-8"))["project"]
        lock = tomllib.loads(Path("uv.lock").read_text(encoding="utf-8"))
        locked_project = next(
            package for package in lock["package"] if package.get("source") == {"virtual": "."}
        )
        project_names = {
            re.split(r"[<=>!~ ]", dependency, maxsplit=1)[0].lower().replace("_", "-")
            for dependency in project["dependencies"]
        }
        lock_names = {dependency["name"].lower().replace("_", "-") for dependency in locked_project["dependencies"]}
        project_versions = {
            re.split(r"[<=>!~ ]", dependency, maxsplit=1)[0].lower().replace("_", "-"): dependency.split("==", 1)[1]
            for dependency in project["dependencies"]
        }
        lock_versions = {
            dependency["name"].lower().replace("_", "-"): dependency["specifier"].removeprefix("==")
            for dependency in locked_project["metadata"]["requires-dist"]
        }
        package_names = {package["name"].lower().replace("_", "-") for package in lock["package"]}

        self.assertEqual(project_names, lock_names)
        self.assertEqual(project_versions, lock_versions)
        for package in lock["package"]:
            for dependency in package.get("dependencies", []):
                self.assertIn(dependency["name"].lower().replace("_", "-"), package_names)
            if package.get("source") != {"virtual": "."}:
                artifacts = [package["sdist"], *package.get("wheels", [])] if "sdist" in package else package.get("wheels", [])
                self.assertTrue(artifacts, f"No locked artifacts for {package['name']}")
                self.assertTrue(all(artifact["hash"].startswith("sha256:") for artifact in artifacts))


class DialogueDetectionTests(unittest.TestCase):
    def setUp(self):
        self.config = autoskip.Configuration(1920, 1080, "e", "mnk")

    def test_detects_autoplay_indicator(self):
        seen = []

        def pixel_at(x, y):
            seen.append((x, y))
            return (236, 229, 216)

        self.assertEqual(autoskip.is_dialogue_playing(self.config, pixel_at), (True, False))
        self.assertEqual(seen, [(84, 46)])

    def test_detects_choice_but_ignores_white_loading_screen(self):
        self.assertEqual(
            autoskip.is_dialogue_option_available(
                self.config,
                lambda x, y: (255, 255, 255) if (x, y) == (1301, 808) else (0, 0, 0),
            ),
            (True, True),
        )
        self.assertEqual(
            autoskip.is_dialogue_option_available(self.config, lambda _x, _y: (255, 255, 255)),
            (False, False),
        )


class HotkeyAndWindowTests(unittest.TestCase):
    def setUp(self):
        autoskip.main_status.status = "pause"
        self.config = autoskip.Configuration(1920, 1080, "e", "mnk")

    def test_start_pause_and_exit_hotkeys(self):
        with contextlib.redirect_stdout(io.StringIO()):
            autoskip.on_press("Key.f8")
            self.assertEqual(autoskip.main_status.status, "run")
            autoskip.on_press("Key.f9")
            self.assertEqual(autoskip.main_status.status, "pause")
            should_stop_listener = autoskip.on_press("Key.f12")

        self.assertEqual(autoskip.main_status.status, "exit")
        self.assertIs(should_stop_listener, False)

    def test_window_guard_requires_exact_game_title(self):
        self.assertTrue(autoskip.is_genshin_impact_active(lambda: "Genshin Impact"))
        self.assertFalse(autoskip.is_genshin_impact_active(lambda: "Other Window"))

    def test_exit_received_before_loop_start_is_honored(self):
        autoskip.main_status.status = "exit"
        with patch.object(autoskip, "perf_counter", return_value=10.0):
            with contextlib.redirect_stdout(io.StringIO()):
                autoskip.run_loop(
                    self.config,
                    lambda _x, _y: (0, 0, 0),
                    Mock(),
                    lambda: "Genshin Impact",
                )

        self.assertEqual(autoskip.main_status.status, "exit")

    def test_active_dialogue_sends_key_and_inactive_window_sends_none(self):
        def run_with_window(title, choice=False):
            autoskip.main_status.status = "pause"
            clock = iter((10.0, 10.0, 20.0, 21.0, 22.0))
            sleep_count = 0
            sent_keys = []

            def advance_state(_duration):
                nonlocal sleep_count
                sleep_count += 1
                if sleep_count == 1:
                    autoskip.main_status.status = "run"
                elif title != "Genshin Impact" and sleep_count == 2:
                    autoskip.main_status.status = "exit"

            def send_key(key):
                sent_keys.append(key)
                autoskip.main_status.status = "exit"

            def pixel_at(x, y):
                if (x, y) == (84, 46):
                    return (236, 229, 216)
                if choice and (x, y) == (1301, 808):
                    return (255, 255, 255)
                return (0, 0, 0)

            with patch.object(autoskip, "perf_counter", side_effect=lambda: next(clock)):
                with patch.object(autoskip, "sleep", side_effect=advance_state):
                    with patch.object(autoskip, "random_f_key_interval", return_value=0.1):
                        with contextlib.redirect_stdout(io.StringIO()):
                            autoskip.run_loop(self.config, pixel_at, send_key, lambda: title)
            return sent_keys

        self.assertEqual(run_with_window("Genshin Impact"), ["f"])
        self.assertEqual(run_with_window("Genshin Impact", choice=True), ["e"])
        self.assertEqual(run_with_window("Other Window"), [])

    def test_keypress_error_does_not_print_configured_key_or_exception(self):
        autoskip.main_status.status = "pause"
        clock = iter((10.0, 10.0, 11.0, 12.0))
        sleep_count = 0

        def advance_state(_duration):
            nonlocal sleep_count
            sleep_count += 1
            autoskip.main_status.status = "run" if sleep_count == 1 else "exit"

        def pixel_at(x, y):
            return (236, 229, 216) if (x, y) == (84, 46) else (0, 0, 0)

        def fail_to_press(_key):
            raise RuntimeError("failure involving e")

        output = io.StringIO()
        with patch.object(autoskip, "perf_counter", side_effect=lambda: next(clock)):
            with patch.object(autoskip, "sleep", side_effect=advance_state):
                with patch.object(autoskip, "random_f_key_interval", return_value=0.1):
                    with contextlib.redirect_stdout(output):
                        autoskip.run_loop(self.config, pixel_at, fail_to_press, lambda: "Genshin Impact")

        self.assertNotIn("pressing e", output.getvalue())
        self.assertNotIn("failure involving e", output.getvalue())


class LauncherTests(unittest.TestCase):
    def test_launcher_uses_existing_project_environment_only(self):
        launcher = Path(__file__).with_name("run.bat").read_text(encoding="utf-8").lower()

        self.assertIn(".venv\\scripts\\python.exe", launcher)
        self.assertIn("import dotenv, pyautogui, pynput, win32api", launcher)
        self.assertLess(launcher.index("if not exist"), launcher.index("autoskip_dialogue.py"))
        self.assertLess(launcher.index("import dotenv"), launcher.index("autoskip_dialogue.py"))
        for unsafe_setup in ("net session", "pip install", "uv run", "powershell"):
            with self.subTest(unsafe_setup=unsafe_setup):
                self.assertNotIn(unsafe_setup, launcher)


class StartupOutputTests(unittest.TestCase):
    def test_main_does_not_print_configuration_values(self):
        pyautogui = types.ModuleType("pyautogui")
        pyautogui.getActiveWindowTitle = Mock()
        pyautogui.pixel = Mock()
        pyautogui.press = Mock()

        pynput = types.ModuleType("pynput")
        pynput.__path__ = []
        keyboard = types.ModuleType("pynput.keyboard")
        listener = Mock()
        listener_context = MagicMock()
        listener_context.__enter__.return_value = listener
        keyboard.Listener = Mock(return_value=listener_context)

        worker = Mock()
        config = autoskip.Configuration(12345, 67890, "CONFIGKEY", "CONFIGDEVICE")
        output = io.StringIO()
        with patch.dict(sys.modules, {"pyautogui": pyautogui, "pynput": pynput, "pynput.keyboard": keyboard}):
            with patch.object(autoskip, "Thread", return_value=worker):
                with patch.object(autoskip, "load_configuration", return_value=config):
                    with contextlib.redirect_stdout(output):
                        autoskip.main()

        for value in ("12345", "67890", "CONFIGDEVICE", "CONFIGKEY"):
            self.assertNotIn(value, output.getvalue())


if __name__ == "__main__":
    unittest.main()
