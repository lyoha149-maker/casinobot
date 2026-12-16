import asyncio
import html
import random
import time
from supabase import create_client, Client
from config import (
    SUPABASE_URL, SUPABASE_KEY, ADMIN_ID, TESTER_ID, TESTER_IDS, RONALDO_ID,
    RELEASE_V2_DEFAULT, MAX_SAFE_INT, SHOP_STATUSES, CASES, EVENT_CASES,
    FAME_TIERS, ACHIEVEMENTS, BUSINESSES
)



supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

user_cache: dict[str, dict] = {}
dirty_users: set[str] = set()
market_listings: list[dict] = []
release_v2_flag: bool = RELEASE_V2_DEFAULT
event_end_ts: int = 0

top_cache = {"time": 0, "bal_list": [], "fame_list": [], "duel_list": []}
SUFFIXES = ["", "K", "M", "B", "T", "Qa", "Qi", "Sx", "Sp", "Oc"]

def clamp_int(val: int) -> int:
    if val < 0:
        return 0
    return MAX_SAFE_INT if val > MAX_SAFE_INT else int(val)

def short_num(n) -> str:
    n = int(n)
    if n < 0:
        return "-" + short_num(-n)
    if n < 1_000:
        return str(n)
    idx = 0
    val = float(n)
    while val >= 1000.0 and idx < len(SUFFIXES) - 1:
        val /= 1000.0
        idx += 1
    s = f"{val:.1f}" if val >= 100 else f"{val:.2f}"
    return f"{s.rstrip('0').rstrip('.')}{SUFFIXES[idx]}"

def fmt_num(n) -> str:
    return f"{int(n):,}".replace(",", " ")

def fmt_smart(n) -> str:
    n = int(n)
    return f"{fmt_num(n)} ({short_num(n)})" if n >= 1_000_000 else fmt_num(n)

def esc(text: str) -> str:
    return html.escape(str(text))

def is_v2_user(uid: int | str) -> bool:
    return release_v2_flag or (int(uid) in TESTER_IDS)
def is_event_active() -> bool:
    return time.time() < event_end_ts

def event_time_left() -> str:
    rem = int(event_end_ts - time.time())
    if rem <= 0:
        return ""
    return f"{rem // 86400}д {(rem % 86400) // 3600}ч {(rem % 3600) // 60}м"

def get_active_cases() -> dict:
    d = dict(CASES)
    if is_event_active():
        d.update(EVENT_CASES)
    return d

def get_all_cases() -> dict:
    d = dict(CASES)
    d.update(EVENT_CASES)
    return d

def find_case_by_name(name: str) -> dict | None:
    return next((c for c in get_all_cases().values() if c["name"] == name), None)

def get_item_base_price(kind: str, name: str) -> int:
    if kind == "case":
        c = find_case_by_name(name)
        return c["price"] if c else 500
    if kind == "status":
        for s in SHOP_STATUSES:
            if s["name"] == name:
                return s["price"]
        for c in get_all_cases().values():
            total_w = sum(float(x["weight"]) for x in c["rewards"])
            for r in c["rewards"]:
                if r["type"] == "status" and r["value"] == name:
                    prob = max(0.01, float(r["weight"])) / total_w
                    return max(1_000, int(c["price"] / prob * 0.4))
        return 50_000
    return 0

def is_no_fee_status(st_name: str) -> bool:
    return st_name in NO_FEE_STATUSES

def get_fame_level(u: dict) -> int:
    return int(u.get("owned_cases", {}).get("__prestige__", 0))

def get_fame_info(lvl: int) -> dict:
    if lvl <= 0:
        return {"lvl": 0, "name": "Без Лиги", "icon": "🔰", "click_pct": 0, "biz_pct": 0, "bank_pct": 0, "cost": FAME_TIERS[0]["cost"]}
    return FAME_TIERS[min(lvl, len(FAME_TIERS)) - 1]

def get_next_fame_info(lvl: int) -> dict | None:
    return None if lvl >= len(FAME_TIERS) else FAME_TIERS[lvl]

def get_bonus_click(u: dict) -> int:
    return int(u.get("owned_cases", {}).get("__bonus_click__", 0))

def add_bonus_click(u: dict, val: int):
    u["owned_cases"]["__bonus_click__"] = clamp_int(get_bonus_click(u) + int(val))

def get_click_power(u: dict) -> int:
    base = int(u.get("a", 1)) + get_bonus_click(u)
    mult = 1.0 + (get_fame_info(get_fame_level(u))["click_pct"] / 100.0)
    return clamp_int(int(base * mult))

def calc_next_upgrade(cur_a: int, cur_cost: int) -> tuple[int, int]:
    if cur_a <= 1:
        new_a = 5
    elif cur_a < 10_000:
        new_a = cur_a + max(5, int(cur_a * 0.40))
    elif cur_a < 10_000_000:
        new_a = cur_a + int(cur_a * 0.25)
    else:
        new_a = cur_a + int(cur_a * 0.15)
    raw_cost = int(cur_cost * 1.55)
    if raw_cost >= 100:
        raw_cost = int(round(raw_cost / 50.0) * 50)
    return clamp_int(new_a), clamp_int(max(cur_cost + 50, raw_cost))

def get_stats(u: dict) -> dict:
    s = u.get("owned_cases", {}).get("__stats__")
    if not isinstance(s, dict):
        s = {}
        u["owned_cases"]["__stats__"] = s
    return s

def add_stat(u: dict, key: str, val: int = 1):
    s = get_stats(u)
    s[key] = int(s.get(key, 0)) + int(val)
    update_quests_progress(u, key, val)

def get_ach_claimed(u: dict) -> list:
    c = u.get("owned_cases", {}).get("__ach_claimed__")
    if not isinstance(c, list):
        c = []
        u["owned_cases"]["__ach_claimed__"] = c
    return c

def get_ever_statuses(u: dict) -> list:
    ev = u.get("owned_cases", {}).get("__ever_st__")
    if not isinstance(ev, list):
        ev = list(u.get("owned_statuses", ["👶 Новичок"]))
        u["owned_cases"]["__ever_st__"] = ev
    for st in u.get("owned_statuses", []):
        if st not in ev:
            ev.append(st)
    return ev

def grant_status(u: dict, st_name: str, equip: bool = True):
    if st_name not in u["owned_statuses"]:
        u["owned_statuses"].append(st_name)
    ev = get_ever_statuses(u)
    if st_name not in ev:
        ev.append(st_name)
    if equip:
        u["status"] = st_name

def get_stat_val(u: dict, stat_key: str) -> int:
    if stat_key == "max_bal":
        return max(int(u["balance"]), int(get_stats(u).get("max_bal", 0)))
    if stat_key == "biz_total":
        return sum(int(v) for v in get_biz_levels(u).values())
    if stat_key == "prestige":
        return get_fame_level(u)
    if stat_key == "statuses":
        return len(get_ever_statuses(u))
    return int(get_stats(u).get(stat_key, 0))

QUEST_TEMPLATES = [
    {"id": "q_clicks", "name": "Сделать 150 кликов", "stat": "clicks", "goal": 150},
    {"id": "q_cases", "name": "Открыть 5 кейсов", "stat": "cases", "goal": 5},
    {"id": "q_casino", "name": "Выиграть 3 раза в казино", "stat": "casino_wins", "goal": 3},
    {"id": "q_duel", "name": "Победить в 1 дуэли", "stat": "duel_wins", "goal": 1},
]

def get_daily_quests(u: dict) -> dict:
    today_day = int(time.time() // 86400)
    dq = u.get("owned_cases", {}).get("__quests__")
    if not isinstance(dq, dict) or dq.get("day") != today_day:
        chosen = random.sample(QUEST_TEMPLATES, 3)
        dq = {
            "day": today_day,
            "claimed_chest": False,
            "tasks": [{"id": t["id"], "name": t["name"], "stat": t["stat"], "goal": t["goal"], "prog": 0} for t in chosen],
        }
        u["owned_cases"]["__quests__"] = dq
    return dq

def update_quests_progress(u: dict, stat_key: str, val: int):
    dq = get_daily_quests(u)
    for t in dq["tasks"]:
        if t["stat"] == stat_key and t["prog"] < t["goal"]:
            t["prog"] = min(t["goal"], t["prog"] + int(val))
def get_biz_levels(u: dict) -> dict:
    b = u.get("owned_cases", {}).get("__biz__")
    if not isinstance(b, dict):
        b = {}
        u["owned_cases"]["__biz__"] = b
    return b

def get_biz_meta(u: dict) -> dict:
    m = u.get("owned_cases", {}).get("__biz_meta__")
    if not isinstance(m, dict):
        m = {}
        u["owned_cases"]["__biz_meta__"] = m
    return m

def get_biz_single_hourly(u: dict, biz: dict) -> int:
    lvl = int(get_biz_levels(u).get(biz["id"], 0))
    if lvl <= 0:
        return 0
    meta = get_biz_meta(u).get(biz["id"], {})
    mgr = int(meta.get("mgr", 0))
    mkt = int(meta.get("mkt", 0))
    fame_pct = get_fame_info(get_fame_level(u))["biz_pct"]
    mult = (1.0 + mgr * 0.10) * (1.0 + mkt * 0.25) * (1.0 + fame_pct / 100.0)
    return clamp_int(int(biz["base_inc"] * lvl * mult))

def calc_biz_hourly(u: dict) -> int:
    tot = 0
    for b in BUSINESSES:
        tot = clamp_int(tot + get_biz_single_hourly(u, b))
    return tot

def get_biz_max_hours(u: dict) -> int:
    meta = get_biz_meta(u)
    max_mgr = max([int(v.get("mgr", 0)) for v in meta.values()], default=0)
    return 24 + max_mgr * 12

def get_biz_pending(u: dict) -> tuple[int, int]:
    hourly = calc_biz_hourly(u)
    if hourly <= 0:
        return 0, 0
    ts = int(u.get("owned_cases", {}).get("__biz_ts__", 0))
    if not ts:
        u["owned_cases"]["__biz_ts__"] = int(time.time())
        return 0, 0
    max_sec = get_biz_max_hours(u) * 3600
    elapsed = min(max_sec, max(0, int(time.time()) - ts))
    return clamp_int(int((hourly / 3600.0) * elapsed)), elapsed

def get_bank_dep(u: dict) -> dict | None:
    d = u.get("owned_cases", {}).get("__bank__")
    return d if isinstance(d, dict) and d.get("amount", 0) > 0 else None

def get_bank_max_deposit(u: dict) -> int:
    return clamp_int(50_000_000 * (3 ** min(get_fame_level(u), 18)))

def add_recent_partner(u: dict, partner_uid: str):
    rec = u.get("owned_cases", {}).get("__recent__")
    if not isinstance(rec, list):
        rec = []
    partner_uid = str(partner_uid)
    if partner_uid in rec:
        rec.remove(partner_uid)
    rec.insert(0, partner_uid)
    u["owned_cases"]["__recent__"] = rec[:5]

def get_recent_partners(u: dict) -> list[str]:
    rec = u.get("owned_cases", {}).get("__recent__")
    return rec if isinstance(rec, list) else []

def normalize_user(uid: str, u: dict) -> bool:
    changed = False
    if not isinstance(u.get("owned_cases"), dict):
        u["owned_cases"] = {}
        changed = True
    if not u.get("owned_statuses"):
        u["owned_statuses"] = ["👶 Новичок"]
        changed = True
    if u.get("status") not in u["owned_statuses"]:
        u["owned_statuses"].append(u["status"])
        changed = True

    oc = u["owned_cases"]
    now = int(time.time())
    if now - int(oc.get("__last_seen__", 0)) > 300:
        oc["__last_seen__"] = now
        changed = True

    int_uid = int(uid)
    if int_uid == ADMIN_ID and "🎩 Директор Казино" not in u["owned_statuses"]:
        grant_status(u, "🎩 Директор Казино", equip=True)
        changed = True
    if int_uid == TESTER_ID and "🛠️ Тестировщик" not in u["owned_statuses"]:
        grant_status(u, "🛠️ Тестировщик", equip=True)
        changed = True
    if int_uid == RONALDO_ID and "🐐 Роналду" not in u["owned_statuses"]:
        grant_status(u, "🐐 Роналду", equip=True)
        changed = True

    if not oc.get("__v2_migrated__"):
        oc["__v2_migrated__"] = True
        raw_bal = int(u.get("balance", 100))
        raw_a = int(u.get("a", 1))
        if raw_bal > 1_000_000_000:
            u["balance"] = 1_000_000_000
            oc["💎 Бриллиантовый кейс"] = int(oc.get("💎 Бриллиантовый кейс", 0)) + (3 if raw_bal >= 100_000_000_000 else 2)
            oc["👑 Кейс Статусов"] = int(oc.get("👑 Кейс Статусов", 0)) + 1
            if raw_bal >= 100_000_000_000:
                grant_status(u, "🏛️ Легенда Эпохи v1.0", equip=True)
            else:
                grant_status(u, "🎖️ Ветеран v1.0", equip=True)
        if raw_a > 2_500:
            u["a"] = 2_500
            u["cost"] = 50_000
        changed = True

    for k, lo in (("balance", 0), ("a", 1), ("cost", 100)):
        val = int(u.get(k, lo))
        if val > MAX_SAFE_INT or val < lo:
            u[k] = max(lo, clamp_int(val))
            changed = True

    get_ever_statuses(u)
    return changed
def get_user(uid_or_obj) -> dict:
    if hasattr(uid_or_obj, "id"):
        uid = str(uid_or_obj.id)
        uname = uid_or_obj.username.lower() if uid_or_obj.username else ""
    else:
        uid = str(uid_or_obj)
        uname = None

    if uid in user_cache:
        u = user_cache[uid]
    else:
        res = supabase.table("users").select("*").eq("user_id", uid).execute()
        if not res.data:
            u = {
                "user_id": uid, "balance": 100, "a": 1, "cost": 100, "last_bonus": 0,
                "status": "👶 Новичок", "owned_statuses": ["👶 Новичок"],
                "owned_cases": {"__v2_migrated__": True, "__last_seen__": int(time.time())},
                "username": uname or "",
            }
            normalize_user(uid, u)
            supabase.table("users").insert(u).execute()
            user_cache[uid] = u
            return u
        u = res.data[0]
        user_cache[uid] = u

    dirty = normalize_user(uid, u)
    if uname is not None and u.get("username") != uname:
        u["username"] = uname
        dirty = True
    if dirty:
        mark_dirty(uid, u)
    return u

def mark_dirty(uid: str | int, u: dict | None = None):
    suid = str(uid)
    if u is not None:
        u["balance"] = clamp_int(u["balance"])
        u["a"] = max(1, clamp_int(u["a"]))
        u["cost"] = max(100, clamp_int(u["cost"]))
        s = get_stats(u)
        if u["balance"] > int(s.get("max_bal", 0)):
            s["max_bal"] = u["balance"]
        user_cache[suid] = u
    dirty_users.add(suid)

def user_tag(uid: str | int) -> str:
    uname = get_user(uid).get("username", "")
    return f"@{esc(uname)}" if uname else f"Игрок #{uid}"

def find_target_id(query: str) -> str | None:
    q = query.strip().lstrip("@").lower()
    if not q:
        return None
    if q.isdigit():
        if q in user_cache:
            return q
        res = supabase.table("users").select("user_id").eq("user_id", q).execute()
        return str(res.data[0]["user_id"]) if res.data else None
    for uid, u in list(user_cache.items()):
        if u.get("username") == q:
            return uid
    res = supabase.table("users").select("user_id").eq("username", q).execute()
    return str(res.data[0]["user_id"]) if res.data else None

def load_system_state():
    global event_end_ts, release_v2_flag, market_listings
    try:
        res = supabase.table("promos").select("*").in_("code", ["__EVENT_END__", "__RELEASE_V2__"]).execute()
        for row in res.data:
            if row["code"] == "__EVENT_END__":
                event_end_ts = int(row.get("reward", 0))
            elif row["code"] == "__RELEASE_V2__":
                release_v2_flag = bool(row.get("reward", 0))
        mkt_res = supabase.table("promos").select("*").like("code", "__MKT__|%").execute()
        loaded = []
        for r in mkt_res.data:
            parts = r["code"].split("|")
            if len(parts) == 6 and int(r.get("uses_left", 0)) > 0:
                loaded.append({
                    "id": parts[1], "seller_id": parts[2], "kind": parts[3],
                    "qty": int(parts[4]), "name": parts[5], "price": int(r["reward"]),
                })
        market_listings = loaded
    except Exception as e:
        print("Load system state error:", e)

def save_market_listing(item: dict):
    code = f"__MKT__|{item['id']}|{item['seller_id']}|{item['kind']}|{item['qty']}|{item['name']}"
    supabase.table("promos").upsert({"code": code, "reward": item["price"], "uses_left": 1}).execute()

def delete_market_listing(item: dict):
    code = f"__MKT__|{item['id']}|{item['seller_id']}|{item['kind']}|{item['qty']}|{item['name']}"
    supabase.table("promos").delete().eq("code", code).execute()

def refresh_top_if_needed():
    now = time.time()
    if now - top_cache["time"] < 15 and top_cache["bal_list"]:
        return
    try:
        res = supabase.table("users").select("user_id, balance, status, username, owned_cases").execute()
        active_rows = []
        cutoff = now - 172_800
        for row in res.data:
            uid = str(row["user_id"])
            if int(uid) in TESTER_IDS:
                continue
            src = user_cache.get(uid, row)
            oc = src.get("owned_cases") if isinstance(src.get("owned_cases"), dict) else {}
            if int(oc.get("__last_seen__", now)) < cutoff:
                continue
            stats = oc.get("__stats__") if isinstance(oc.get("__stats__"), dict) else {}
            active_rows.append({
                "uid": uid, "username": src.get("username", ""),
                "status": src.get("status", "👶 Новичок"),
                "balance": clamp_int(int(src.get("balance", 0))),
                "fame": int(oc.get("__prestige__", 0)),
                "duels": int(stats.get("duel_wins", 0)),
            })
        top_cache["bal_list"] = sorted(active_rows, key=lambda x: x["balance"], reverse=True)
        top_cache["fame_list"] = sorted(active_rows, key=lambda x: (x["fame"], x["balance"]), reverse=True)
        top_cache["duel_list"] = sorted(active_rows, key=lambda x: (x["duels"], x["balance"]), reverse=True)
        top_cache["time"] = now
    except Exception as e:
        print("Top refresh error:", e)
def get_top_board(category: str, viewer_uid: str) -> str:
    refresh_top_if_needed()
    if category == "fame":
        rows = top_cache["fame_list"]
        title = "🌌 <b>ТОП-10 ПО ЛИГАМ СЛАВЫ</b>"
    elif category == "duel":
        rows = top_cache["duel_list"]
        title = "⚔️ <b>ТОП-10 ДУЭЛЯНТОВ</b>"
    else:
        rows = top_cache["bal_list"]
        title = "💰 <b>ТОП-10 БОГАЧЕЙ КАЗИНО</b>"

    if not rows:
        return f"{title}\n━━━━━━━━━━━━━━\nПока нет активных игроков за 48 ч."

    medals = ["🥇", "🥈", "🥉"]
    lines = [title, "━━━━━━━━━━━━━━"]
    for i, r in enumerate(rows[:10]):
        place = medals[i] if i < 3 else f"<b>{i + 1}.</b>"
        uname = f"@{esc(r['username'])}" if r["username"] else "Без ника"
        f_icon = get_fame_info(r["fame"])["icon"] if r["fame"] > 0 else ""
        if category == "fame":
            val_txt = f"<b>{esc(get_fame_info(r['fame'])['name'])}</b>"
        elif category == "duel":
            val_txt = f"<b>{r['duels']}</b> побед"
        else:
            val_txt = f"<b>{short_num(r['balance'])}</b> 💰"
        lines.append(f"{place} {f_icon}{esc(r['status'])} ({uname}) — {val_txt}")

    lines.append("━━━━━━━━━━━━━━")
    if int(viewer_uid) in TESTER_IDS:
        lines.append("📍 Ваше ММР: <i>вне рейтинга (режим команды)</i>")
    else:
        pos = next((idx + 1 for idx, r in enumerate(rows) if r["uid"] == str(viewer_uid)), None)
        lines.append(f"📍 Ваше ММР: <b>#{pos}</b> из {len(rows)} активных" if pos else "📍 Ваше ММР: <i>сделайте действие, чтобы войти в рейтинг</i>")
    return "\n".join(lines)

def flush_dirty_sync():
    if not dirty_users:
        return
    batch = list(dirty_users)
    dirty_users.clear()
    for uid in batch:
        u = user_cache.get(uid)
        if not u:
            continue
        data = {
            "balance": clamp_int(u["balance"]),
            "a": max(1, clamp_int(u["a"])),
            "cost": max(100, clamp_int(u["cost"])),
            "last_bonus": int(u.get("last_bonus", 0)),
            "status": u.get("status", "👶 Новичок"),
            "owned_statuses": u.get("owned_statuses", ["👶 Новичок"]),
            "owned_cases": u.get("owned_cases", {}),
            "username": u.get("username", ""),
        }
        try:
            supabase.table("users").update(data).eq("user_id", uid).execute()
        except Exception as e:
            print(f"DB flush error for {uid}:", e)
            dirty_users.add(uid)

async def db_flush_worker():
    while True:
        await asyncio.sleep(3)
        if dirty_users:
            await asyncio.to_thread(flush_dirty_sync)
