import os
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from random import randint, uniform
from threading import Thread
from time import perf_counter, sleep

CONFIG_PATH = Path(__file__).resolve().with_name(".env")


COORDS = {
    "gamepad": {
        "default": {}
    },
    "mnk": {
        "default": {
            "PLAYING_ICON_X": ("width_adjust", 84),
            "PLAYING_ICON_Y": ("height_adjust", 46),

            "DIALOGUE_ICON_X": ("width_adjust", 1301),
            "DIALOGUE_ICON_LOWER_Y": ("height_adjust", 808),
            "DIALOGUE_ICON_HIGHER_Y": ("height_adjust", 790),

            "LOADING_SCREEN_X": ("width_adjust", 1200),
            "LOADING_SCREEN_Y": ("height_adjust", 700)
        },
        "wide_screen": {
            "PLAYING_ICON_X": ("get_position_left", 84, 230),

            "DIALOGUE_ICON_X": ("get_position_right", 1301, 2770, 0.02),
            "DIALOGUE_ICON_LOWER_Y": ("height_adjust", 810),
            "DIALOGUE_ICON_HIGHER_Y": ("height_adjust", 792)
        },
        (2880, 1800): {
            "PLAYING_ICON_X": ("static", 126),

            "DIALOGUE_ICON_X": ("static", 1947),
            "DIALOGUE_ICON_LOWER_Y": ("static", 1370),
            "DIALOGUE_ICON_HIGHER_Y": ("static", 1260)
        }
    }
}


def width_adjust(x: int, screen_width: int) -> int:
    """Adjust variables to the width of the screen."""
    return int(x / 1920 * screen_width)


def height_adjust(y: int, screen_height: int) -> int:
    """Adjust variables to the height of the screen."""
    return int(y / 1080 * screen_height)


def get_position_right(
    hdpos_x: int, doublehdpos_x: int, SCREEN_WIDTH: int, extra: float
) -> int:
    """
    Use this if the pixel is bound to the right side.
    Calculates the distance of the pixel from the right side of the screen. Returns position of pixel on x.
    """
    if SCREEN_WIDTH <= 3840:  # above 3840 we need an extra multiplier
        extra = 0
    diff = doublehdpos_x - hdpos_x
    change_per_pixel = diff / 1920
    screen_diff = SCREEN_WIDTH - 1920
    extra_pixels = screen_diff * (change_per_pixel + extra)
    position = int(hdpos_x + extra_pixels)
    return position


def get_position_left(hdpos_x: int, doublehdpos_x: int, SCREEN_WIDTH: int) -> int:
    """
    Use this if the pixel is bound to the left side.
    Calculates the distance of the pixel from the left side of the screen. Returns position of pixel on x
    """
    diff = doublehdpos_x - hdpos_x
    change_per_pixel = diff / 1920
    screen_diff = SCREEN_WIDTH - 1920
    extra_pixels = screen_diff * change_per_pixel
    position = int(hdpos_x + extra_pixels)
    return position


# Check if screen is 16:9 ratio
def is_screen_default_ratio(screen_width: int, screen_height: int) -> bool:
    if screen_width > 1920 and screen_height / screen_width != 0.5625:
        return False
    else:
        return True


def get_pixel(device: str, res: tuple[int,int], name: str):
    base = COORDS[device]["default"]
    override: dict = {}
    if res in COORDS[device]:
        override = COORDS[device].get(res, {})
    elif not is_screen_default_ratio(res[0], res[1]):
        override = COORDS[device].get("wide_screen", {})

    merged = {**base, **override}

    if merged[name][0] == "width_adjust":
        return width_adjust(merged[name][1], res[0])
    if merged[name][0] == "height_adjust":
        return height_adjust(merged[name][1], res[1])
    if merged[name][0] == "get_position_left":
        x = get_position_left(merged[name][1], merged[name][2], res[0])
        if x > 231:
            x = 230
        return x
    if merged[name][0] == "get_position_right":
        return get_position_right(merged[name][1], merged[name][2], res[0], merged[name][3])
    if merged[name][0] == "static":
        return merged[name][1]

    raise ValueError(f"Unknown coord handler: {merged[name][0]} for {device}.{name}")


@dataclass(frozen=True)
class Configuration:
    screen_width: int
    screen_height: int
    confirm_button: str
    device: str


def validate_configuration(values: Mapping[str, str | None]) -> Configuration:
    """Convert and validate the supported environment settings."""
    try:
        screen_width = int(values["WIDTH"] or "")
        screen_height = int(values["HEIGHT"] or "")
    except (KeyError, ValueError) as exc:
        raise ValueError("WIDTH and HEIGHT must be positive whole numbers.") from exc

    if screen_width <= 0 or screen_height <= 0:
        raise ValueError("WIDTH and HEIGHT must be positive whole numbers.")

    confirm_button = (values.get("CONFIRM_BUTTON") or "").strip().lower()
    if len(confirm_button) != 1:
        raise ValueError("CONFIRM_BUTTON must be exactly one character.")

    device = (values.get("DEVICE") or "").strip().lower()
    if device != "mnk":
        raise ValueError("DEVICE must be 'mnk'; gamepad support is not available in this version.")

    return Configuration(screen_width, screen_height, confirm_button, device)


def load_configuration(input_func: Callable[[str], str] = input) -> Configuration:
    """Load project-local settings, prompting only for missing values."""
    from dotenv import dotenv_values, set_key  # type: ignore[import-not-found]

    file_values = {key: value for key, value in dotenv_values(CONFIG_PATH).items() if value is not None}
    values = dict(file_values)
    values.update(os.environ)
    values_to_save: dict[str, str] = {}

    if not values.get("WIDTH") or not values.get("HEIGHT"):
        try:
            from win32api import GetSystemMetrics  # type: ignore[import-untyped]
        except ImportError as exc:
            raise RuntimeError("Screen resolution detection requires the project dependencies on Windows.") from exc
        values["WIDTH"] = str(GetSystemMetrics(0))
        values["HEIGHT"] = str(GetSystemMetrics(1))
        values_to_save.update({"WIDTH": values["WIDTH"], "HEIGHT": values["HEIGHT"]})

    if not values.get("CONFIRM_BUTTON"):
        print("Enter your in-game interaction key (for example: F).")
        while True:
            button = input_func("Interaction key: ").strip()
            if len(button) == 1:
                values["CONFIRM_BUTTON"] = button.lower()
                values_to_save["CONFIRM_BUTTON"] = button.lower()
                break
            print("Enter exactly one character.")

    if not values.get("DEVICE"):
        values["DEVICE"] = "mnk"
        values_to_save["DEVICE"] = "mnk"
    configuration = validate_configuration(values)

    for key, value in values_to_save.items():
        set_key(str(CONFIG_PATH), key, value, quote_mode="never")

    return configuration


def random_f_key_interval() -> float:
    """
    Return a random interval between F key presses using original timing.
    Most of the time: 0.12-0.18 seconds
    Sometimes (1 in 6 chance): 0.18-0.2 seconds for variation
    :return: A random interval in seconds (same as original script)
    """
    return uniform(0.18, 0.2) if randint(1, 6) == 6 else uniform(0.12, 0.18)


def should_take_break() -> bool:
    """
    Determine if we should take an occasional break.
    1 in 25 chance (4%) of taking a break.
    :return: True if we should take a break
    """
    return randint(1, 25) == 1


def take_random_break() -> float:
    """
    Take a random break between 3-8 seconds.
    :return: Duration of the break in seconds
    """
    break_duration = uniform(3.0, 8.0)
    print(f"  Taking a {break_duration:.1f}s break...")
    return break_duration


class MainStatus:
    """Class to hold the status of the main loop."""

    def __init__(self) -> None:
        self.status: str = "pause"


main_status = MainStatus()


def on_press(key: object) -> bool | None:
    """
    Start, stop, or exit the program based on the key pressed.
    :param key: The key pressed.
    :return: None
    """
    key_pressed = str(key)

    if key_pressed == "Key.f8":
        main_status.status = "run"
        print("\n" + "=" * 50)
        print("  STATUS: RUNNING")
        print("  Auto-skip is now ACTIVE")
        print("=" * 50 + "\n")
    elif key_pressed == "Key.f9":
        main_status.status = "pause"
        print("\n" + "=" * 50)
        print("  STATUS: PAUSED")
        print("  Auto-skip is now INACTIVE")
        print("=" * 50 + "\n")
    elif key_pressed == "Key.f12":
        main_status.status = "exit"
        print("\n" + "=" * 50)
        print("  Shutting down... Goodbye!")
        print("=" * 50 + "\n")
        return False


def is_dialogue_playing(
    configuration: Configuration, pixel_fn: Callable[[int, int], tuple[int, int, int]]
) -> tuple[bool, bool]:
    """Detect the autoplay indicator using an injected pixel reader."""
    res = (configuration.screen_width, configuration.screen_height)
    try:
        current_pixel = pixel_fn(
            get_pixel(configuration.device, res, "PLAYING_ICON_X"),
            get_pixel(configuration.device, res, "PLAYING_ICON_Y"),
        )
        return current_pixel == (236, 229, 216), False
    except Exception:
        return False, False


def is_dialogue_option_available(
    configuration: Configuration, pixel_fn: Callable[[int, int], tuple[int, int, int]]
) -> tuple[bool, bool]:
    """Detect dialogue choices while ignoring the white loading screen."""
    res = (configuration.screen_width, configuration.screen_height)
    try:
        if pixel_fn(
            get_pixel(configuration.device, res, "LOADING_SCREEN_X"),
            get_pixel(configuration.device, res, "LOADING_SCREEN_Y"),
        ) == (255, 255, 255):
            return False, False

        for icon_y in ("DIALOGUE_ICON_LOWER_Y", "DIALOGUE_ICON_HIGHER_Y"):
            if pixel_fn(
                get_pixel(configuration.device, res, "DIALOGUE_ICON_X"),
                get_pixel(configuration.device, res, icon_y),
            ) == (255, 255, 255):
                return True, True

        return False, False
    except Exception:
        return False, False


def is_genshin_impact_active(active_window_title: Callable[[], str | None]) -> bool:
    """Return whether Genshin Impact is the foreground window."""
    return active_window_title() == "Genshin Impact"


def run_loop(
    configuration: Configuration,
    pixel_fn: Callable[[int, int], tuple[int, int, int]],
    press_fn: Callable[[str], object],
    active_window_title: Callable[[], str | None],
) -> None:
    """
    Automatically press F key when dialogue is detected in Genshin Impact.
    Uses original dialogue detection logic but replaces clicks with F key presses.
    Includes random delays and occasional breaks for natural behavior.
    :return: None
    """

    last_f_press = 0.0
    next_f_interval = random_f_key_interval()

    # Break tracking
    last_break_check = perf_counter()
    break_check_interval = 30.0  # Check for breaks every 30 seconds

    print("\n" + "=" * 60)
    print("  READY TO START")
    print("=" * 60)
    print("  Controls:")
    print("    [F8]  - Start Auto-Skip")
    print("    [F9]  - Pause Auto-Skip")
    print("    [F12] - Exit Program")
    print("=" * 60)
    print("\n  Waiting for input...\n")

    while True:
        current_time = perf_counter()

        # Handle pause state
        while main_status.status == "pause":
            sleep(0.5)
            current_time = perf_counter()  # Update time after pause
            last_f_press = current_time  # Reset timing after pause

        # Handle exit
        if main_status.status == "exit":
            break

        # Only proceed if Genshin Impact is active
        if not is_genshin_impact_active(active_window_title):
            sleep(0.5)
            continue

        # Check if dialogue is active (either playing or options available)
        dialogue_playing = is_dialogue_playing(configuration, pixel_fn)[0]
        options_available = is_dialogue_option_available(configuration, pixel_fn)[1]
        dialogue_active = dialogue_playing or options_available

        if not dialogue_active:
            sleep(0.1)
            continue

        # Check if it's time for an occasional break
        if current_time - last_break_check > break_check_interval:
            last_break_check = current_time
            if should_take_break():
                break_duration = take_random_break()
                sleep(break_duration)
                # Reset timing after break
                last_f_press = perf_counter()
                next_f_interval = random_f_key_interval()
                continue

        # Check if it's time to press F
        if current_time - last_f_press >= next_f_interval:
            try:
                if not options_available:
                    press_fn("f")
                else:
                    press_fn(configuration.confirm_button)
            except Exception:
                print("\n  Unable to send the configured interaction key.")

            # Set up next F press timing
            last_f_press = current_time
            next_f_interval = random_f_key_interval()

        # Small sleep to prevent excessive CPU usage
        sleep(0.05)


def main() -> None:
    """Load settings and start the Windows-only input hooks."""
    try:
        from pyautogui import getActiveWindowTitle, pixel, press  # type: ignore[import-untyped]
        from pynput.keyboard import Listener  # type: ignore[import-untyped]
    except ImportError as exc:
        raise RuntimeError("Project dependencies are missing. Follow the setup steps in README.md.") from exc

    print("\n" + "=" * 60)
    print("  GENSHIN IMPACT - DIALOGUE AUTO-SKIPPER")
    print("=" * 60)
    print("  Version 1.0 | Keyboard & Mouse Edition")
    print("=" * 60 + "\n")

    configuration = load_configuration()
    main_status.status = "pause"
    print("Configuration loaded.")

    worker = Thread(
        target=run_loop,
        args=(configuration, pixel, press, getActiveWindowTitle),
    )
    worker.start()
    with Listener(on_press=on_press) as listener:
        listener.join()
    worker.join()


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, ValueError) as exc:
        raise SystemExit(f"[ERROR] {exc}") from exc
