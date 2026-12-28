"""Detects the OS light/dark theme preference. Used only to pick this app's
default theme on first run, before the user has ever set one explicitly.
"""
import sys


def detect_system_theme() -> str:
    if sys.platform != "win32":
        return "dark"
    try:
        import winreg

        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",
        )
        value, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
        return "light" if value else "dark"
    except OSError:
        return "dark"
