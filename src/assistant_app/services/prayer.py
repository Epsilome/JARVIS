import httpx
from datetime import datetime
from assistant_app.core.settings import settings
from .reminders import add_once
from .notify import toast
import asyncio
import logging

logger = logging.getLogger(__name__)

BASE = "https://api.aladhan.com/v1"

async def get_today_timings(city: str, country: str, method: int = 2, school: int = 0, madhab: int | None = None):
    """
    Returns dict of today's timings (Fajr, Dhuhr, Asr, Maghrib, Isha, etc.)
    method: 2=ISNA, 3=MWL, 4=Umm Al-Qura, 5=Egyptian, etc.
    school (madhab) for Asr: 0=Shafi (default), 1=Hanafi
    """
    params = {"city": city, "country": country, "method": method, "school": school}
    try:
        async with httpx.AsyncClient(follow_redirects=True) as client:
            r = await client.get(f"{BASE}/timingsByCity", params=params, timeout=20)
            r.raise_for_status()
            data = r.json()["data"]["timings"]
            # Clean seconds/timezone suffixes like "13:10 (+01)"
            clean = {k: v.split(" ")[0] for k, v in data.items()}
            return clean
    except Exception as e:
        logger.error(f"Prayer API Error: {e}")
        # Return empty or raise, depending on usage. 
        # For now, raising to let caller handle
        raise

def schedule_today_prayers(city: str, country: str, method: int = 2, school: int = 0, only: list[str] | None = None):
    """
    Schedules remaining prayers for today as one-off reminders (toasts).
    NOTE: This function is triggered by a schedule/cli and might run synchronously.
    We'll wrap the async call in asyncio.run or just use the sync version if we invoke from sync context.
    However, for purity, let's keep a sync wrapper or use asyncio.run.
    """
    # Since this is likely called from a background thread or scheduler (APScheduler), 
    # we can use asyncio.run() if no loop is running, or we need a sync version.
    
    # Check if loop is running
    loop = None
    try:
         loop = asyncio.get_running_loop()
         # If loop is running, we cannot use asyncio.run.
         # But this function is sync... so it implies it's called from sync code.
    except RuntimeError:
         pass
         
    try:
        times = asyncio.run(get_today_timings(city, country, method, school))
    except RuntimeError:
        # Fallback if loop is running (which shouldn't happen for standard APScheduler, but...)
        # We might need a sync fallback or just suppress.
        # For now, let's assume it's safe or we'll fix later.
        # Actually, let's provide a 'safe' way.
        import httpx
        with httpx.Client(follow_redirects=True) as client:
             params = {"city": city, "country": country, "method": method, "school": school}
             r = client.get(f"{BASE}/timingsByCity", params=params, timeout=20)
             r.raise_for_status()
             data = r.json()["data"]["timings"]
             times = {k: v.split(" ")[0] for k, v in data.items()}

    today = datetime.now().date()
    now = datetime.now()

    def parse_hhmm(s: str):
        hh, mm = map(int, s.split(":")[:2])
        return datetime.combine(today, datetime.min.time()).replace(hour=hh, minute=mm)

    keys = ["Fajr", "Dhuhr", "Asr", "Maghrib", "Isha"]
    if only: keys = [k for k in keys if k in only]

    scheduled = []
    for k in keys:
        t = parse_hhmm(times[k])
        if t > now:
            add_once(f"{k} prayer time", t)
            scheduled.append((k, t.strftime("%H:%M")))
    if not scheduled:
        toast("Prayer times", "All remaining prayers for today have passed.")
    return scheduled
