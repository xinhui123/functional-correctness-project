"""Local reproduction configuration. Credentials stay in environment variables."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
GAME_ROOT = Path(r"C:\Users\dujw\Downloads\Besiegev1.90-25333\Besiegev1.90-25333")
SavedMachines = os.environ.get("BESIEGE_SAVED_MACHINES", str(GAME_ROOT / "Besiege_Data" / "SavedMachines"))

API_KEY_OAI = os.environ.get("OPENAI_API_KEY", "")
API_KEY_DS = os.environ.get("DEEPSEEK_API_KEY", "")
API_KEY_ANT = os.environ.get("ANTHROPIC_API_KEY", "")
API_KEY_ARC = os.environ.get("ARK_API_KEY", "")
API_KEY_XAI = os.environ.get("XAI_API_KEY", "")
API_KEY_MS = os.environ.get("MOONSHOT_API_KEY", "")
API_KEY_ALI = os.environ.get("DASHSCOPE_API_KEY", "")
API_KEY_GOOGLE = os.environ.get("GOOGLE_API_KEY", "")

# Measured 2026-10-20 in fullscreen standalone Besiege 1.90.
# Screenshot space: 1707x1067 logical pixels, origin (0,0).
# Recalibrate after resolution, scaling, UI layout, or Lua panel position changes.
# The confirmation target was observed; deletion was cancelled during verification.
POS_OPEN_FOLDER = (364 / 1707, 92 / 1067)
POS_ENTER_NAME = (830 / 1707, 215 / 1067)
POS_OPEN_MACHINE = (1091 / 1707, 215 / 1067)
POS_SET_GROUND = (852 / 1707, 92 / 1067)
POS_LOG_WINDOW = (330 / 1707, 200 / 1067)
POS_EMPTY_SPACE = (650 / 1707, 800 / 1067)
POS_START_SIMU = (35 / 1707, 91 / 1067)
POS_DELETE = (1222 / 1707, 91 / 1067)
POS_CONFIRM = (922 / 1707, 618 / 1067)
