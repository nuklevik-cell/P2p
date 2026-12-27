import os

BOT_TOKEN = os.getenv("BOT_TOKEN", "9247392499:AAECUxXR_ot5aNtGguMJxUxYapNWIYlf_lU")

_default_superadmins = {7443888174}
_env_super = os.getenv("SUPERADMIN_IDS") or os.getenv("ADMIN_ID", "")
if _env_super:
    try:
        SUPERADMIN_IDS = {int(x.strip()) for x in _env_super.replace(";", ",").split(",") if x.strip()}
    except Exception:
        SUPERADMIN_IDS = _default_superadmins
else:
    SUPERADMIN_IDS = _default_superadmins

DATA_DIR = os.getenv("DATA_DIR", "./data")
BOT_ORDER_INTERVAL_MIN = int(os.getenv("BOT_ORDER_INTERVAL_MIN", "900"))   # 15 мин
BOT_ORDER_INTERVAL_MAX = int(os.getenv("BOT_ORDER_INTERVAL_MAX", "1800"))  # 30 мин
PRICE_TICK_SECONDS = int(os.getenv("PRICE_TICK_SECONDS", "30"))
SANDWICH_CHANCE = float(os.getenv("SANDWICH_CHANCE", "0.015"))  # 1.5%
