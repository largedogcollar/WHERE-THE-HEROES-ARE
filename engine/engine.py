# ヒーロー派遣ゲーム 第1章 エンジン(計算・状態遷移・検証)
# 使い方: python3 engine.py <状態ファイル> <コマンド> [引数]
# コマンドの一覧と意味は rules/state.md の 2-4。数値を変えたら test_engine.py を通す。
import json, sys, os, shutil, secrets
from datetime import datetime, timedelta, timezone
try:
    from zoneinfo import ZoneInfo
    TZ = ZoneInfo("Asia/Tokyo")
except Exception:
    TZ = timezone(timedelta(hours=9))
BASE = {1: 70, 2: 60, 3: 55, 4: 45}
KEY = {1: "sense", 2: "grit", 3: "speed", 4: "power"}
FIT = {1: "調査重視", 2: "慎重", 3: "慎重", 4: "正面突破"}
HOURS = {1: 6, 2: 8, 3: 8, 4: 12}
GUIDES = ("正面突破", "慎重", "調査重視")
CAP, FLOOR = 90, 5

def now():
    v = os.environ.get("ENGINE_NOW")
    return datetime.fromisoformat(v) if v else datetime.now(TZ)

def iso(d): return d.isoformat(timespec="seconds")
def out(x, code=0):
    print(json.dumps(x, ensure_ascii=False)); sys.exit(code)

AFTER = {"市民": ("belief", 5), "報告書": (None, 0), "追跡": ("stamina", -15), "尋問": ("belief", -5),
         "敵の話": ("belief", -8), "手柄": (None, 0), "見送り": (None, 0)}
STANCES = ("伝える", "伏せる", "問う")

def extras():
    return {"after_pending": False, "minase_pending": False, "minase": {k: 0 for k in STANCES},
            "called": [], "last_mission": None, "risky_sends": 0}

def load(p):
    try:
        with open(p, encoding="utf-8") as f:
            s = json.load(f)
        for k, v in extras().items():
            s.setdefault(k, v)
        return s
    except Exception as e:
        out({"result": "STOP", "reason": "状態ファイルを読めない(" + type(e).__name__ + ")"}, 2)

def save(p, s, extra):
    prev = os.path.join(os.path.dirname(os.path.abspath(p)), "state-ch1.prev.json")
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    if os.path.exists(p):
        shutil.copyfile(p, prev)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(s, f, ensure_ascii=False, indent=2)
    r = check(load(p), p)
    extra["check"] = r
    out(extra, 0 if r["result"] != "STOP" else 2)

def hours_since(a, b): return (b - a).total_seconds() / 3600

def off_hours(s, t):
    h = s.get("off_duty_total_hours", 0)
    if s.get("off_duty_since"):
        h += hours_since(datetime.fromisoformat(s["off_duty_since"]), t)
    return h

def stage(s, t):
    if not s.get("accepted_at"): return s.get("hayate_stage", 1)
    h = hours_since(datetime.fromisoformat(s["accepted_at"]), t) - off_hours(s, t)
    return min(4, 1 + int(max(0, h) // 30))

def rate(s, m, g):
    r = s["regulus"]; parts = [f"基準{BASE[m]}"]; v = BASE[m]
    a = r["abilities"][KEY[m]]
    if a >= 4: v += 10; parts.append("得意分野+10")
    elif a <= 2: v -= 10; parts.append("不得手-10")
    if g == FIT[m]: v += 5; parts.append("指針が合っている+5")
    else: v -= 5; parts.append("指針が合わない-5")
    if m == 4 and s["clues"].get("4"): v += 20; parts.append("画廊の通用口を知っている+20")
    if r["belief"] < 40: v -= 10; parts.append("レグルスの迷い-10")
    if r["stamina"] < 50: v -= 10; parts.append("疲れ-10")
    if r["latex_stage"] == 1: v -= 5; parts.append("手の先の黒い膜-5")
    c = max(FLOOR, min(CAP, v))
    if c != v: parts.append(f"上限・下限で{c}")
    return c, parts

def route(m, g, grade, has_clue1=False):
    if m == 1 and g == "正面突破" and not has_clue1: return "短縮"
    if m == 2 and g == "調査重視" and grade == "大成功": return "名刺"
    if m == 2 and g == "慎重" and grade == "失敗": return "引き返す"
    if m == 3 and g == "慎重" and grade == "失敗": return "身を隠す"
    return "通常"

def can_depart(s, m):
    ms = s["missions"]
    if s.get("ending"): return "章は終わっている"
    if s.get("current_dispatch"): return "派遣中"
    if s.get("resting_until"): return "休息中"
    if s.get("off_duty_since"): return "非番中(先に非番を終える)"
    if s["regulus"]["stamina"] < 20: return "体力が足りない(休息が必要)"
    st = ms[str(m)]
    if st in ("success", "skipped"): return "その任務は終わっている"
    if m == 4 and st == "failed": return "任務4は再派遣できない"
    if m == 2 and ms["1"] == "pending": return "任務1が先"
    if m == 3 and ms["2"] == "pending": return "任務2が先"
    if m == 4 and ms["2"] == "pending": return "任務2が先"
    return None

def cmd_init(p, args):
    if os.path.exists(p): out({"result": "STOP", "reason": "状態ファイルがもうある。やり直すなら先に消す"}, 2)
    s = {"chapter": 1, "timezone": "Asia/Tokyo", "operator_name": args[0] if args else "オペレーター",
         "accepted_at": iso(now()),
         "regulus": {"belief": 60, "stamina": 100, "latex_stage": 0,
                     "abilities": {"power": 4, "speed": 3, "sense": 2, "grit": 4}},
         "hayate_stage": 1, "missions": {"1": "pending", "2": "pending", "3": "pending", "4": "pending"},
         "clues": {str(i): False for i in range(1, 6)}, "rests_taken": 0, "resting_until": None,
         "off_duty_since": None, "off_duty_total_hours": 0, "final_words_tone": None,
         "belief_orders": [], "current_dispatch": None, "log": [], "ending": None}
    s.update(extras())
    save(p, s, {"result": "OK", "accepted_at": s["accepted_at"]})

def mission_arg(args):
    try:
        m = int(args[0]); g = args[1]
    except Exception:
        out({"result": "STOP", "reason": "任務番号と指針を指定する(例: 1 調査重視)"}, 2)
    if m not in (1, 2, 3, 4): out({"result": "STOP", "reason": "任務番号は1〜4"}, 2)
    return m, g

def history(s):
    return {"minase": s["minase"], "called": s["called"], "risky_sends": s["risky_sends"],
            "orders": len(s["belief_orders"])}

def deadline(p, s, t):
    """派遣中でなく、章が終わっておらず、ハヤテが段階4に届いていたら結末Bを確定する。派遣中は帰還報告まで待つ。"""
    if s.get("ending") or s.get("current_dispatch"): return
    if stage(s, t) >= 4:
        s["hayate_stage"] = 4; s["ending"] = "B"
        s["resting_until"] = None
        if s.get("off_duty_since"):
            s["off_duty_total_hours"] = round(s.get("off_duty_total_hours", 0) + hours_since(datetime.fromisoformat(s["off_duty_since"]), t), 2)
            s["off_duty_since"] = None
        s["log"].append(f"{iso(t)} ハヤテが段階4に届き、結末B")
        s["after_pending"] = False; s["minase_pending"] = False
        save(p, s, {"result": "ENDING_B", "reason": "ハヤテが段階4に届いた", "b_type": "時間切れ",
                    "clues_123": all(s["clues"][c] for c in ("1", "2", "3")), **history(s)})

def cmd_rate(p, args):
    s = load(p); m, g = mission_arg(args)
    if g not in GUIDES: out({"result": "STOP", "reason": "指針は 正面突破/慎重/調査重視"}, 2)
    v, parts = rate(s, m, g)
    out({"result": "OK", "mission": m, "guideline": g, "rate": v, "breakdown": parts,
         "route_if_departing": "短縮(4時間、手がかり1だけ)" if route(m, g, "成功", s["clues"]["1"]) == "短縮" else None,
         "blocked": can_depart(s, m)})

def cmd_depart(p, args):
    s = load(p); m, g = mission_arg(args)
    if g not in GUIDES: out({"result": "STOP", "reason": "指針は 正面突破/慎重/調査重視"}, 2)
    b = can_depart(s, m)
    deadline(p, s, now())
    if b: out({"result": "BLOCKED", "reason": b}, 1)
    note = args[3][:80] if len(args) > 3 and args[2] == "--note" else None
    v, parts = rate(s, m, g)
    if v < 50: s["risky_sends"] += 1
    s["after_pending"] = False; s["minase_pending"] = False
    roll = {"check": secrets.randbelow(100) + 1, "event_a": secrets.randbelow(6) + 1,
            "event_b": secrets.randbelow(6) + 1, "clue_pick": secrets.randbelow(2) + 1}
    c = roll["check"]
    grade = "大成功" if c <= v // 4 else "成功" if c <= v else "失敗" if c < 96 else "大失敗"
    rt = route(m, g, grade, s["clues"]["1"])
    hrs = 4 if rt == "短縮" else HOURS[m]
    t = now()
    s["hayate_stage"] = stage(s, t)
    s["current_dispatch"] = {"mission": m, "guideline": g, "route": rt, "rate": v, "breakdown": parts,
        "rolls": roll, "events": [roll["event_a"], roll["event_b"]], "grade": grade, "departed_at": iso(t), "return_at": iso(t + timedelta(hours=hrs)),
        "radio_used": 0, "radio_limit": 3, "photo_offered": False, "trigger_id": None,
        "report_status": "none", "report_started_at": None, "note": note, "applied": False}
    save(p, s, {"result": "OK", "rate": v, "breakdown": parts, "grade": grade, "route": rt,
                "events": [roll["event_a"], roll["event_b"]], "return_at": iso(t + timedelta(hours=hrs))})

def cmd_report(p, args):
    s = load(p); cd = s.get("current_dispatch"); step = args[0]; t = now()
    if not cd: out({"result": "NONE", "reason": "派遣中の任務がない"}, 1)
    st = cd["report_status"]
    if step == "begin":
        if t < datetime.fromisoformat(cd["return_at"]):
            out({"result": "NOT_YET", "return_at": cd["return_at"]}, 1)
        manual = len(args) > 1 and args[1] == "--resend"
        if st == "done": out({"result": "DONE"}, 1)
        if st == "posting" and not manual: out({"result": "POSTING", "reason": "投稿済みの可能性。届いていないとプレイヤーが言ったときだけ --resend"}, 1)
        if st == "writing" and cd.get("report_started_at") and hours_since(datetime.fromisoformat(cd["report_started_at"]), t) < 0.25:
            out({"result": "BUSY"}, 1)
        cd["report_status"] = "writing"; cd["report_started_at"] = iso(t)
        save(p, s, {"result": "OK", "applied": cd["applied"]})
    if step == "posting":
        if st == "posting": out({"result": "ALREADY"}, 1)
        if st != "writing" or not cd.get("applied") or not cd.get("summary"):
            out({"result": "STOP", "reason": "report begin と apply が先(報告の状態: " + st + ")"}, 2)
        cd["report_status"] = "posting"; save(p, s, {"result": "OK"})
    if step == "finish":
        if st != "posting" or not cd.get("applied") or not cd.get("summary"):
            out({"result": "STOP", "reason": "report posting が先。数値の反映と投稿の前に終えない(報告の状態: " + st + ")"}, 2)
        cd["report_status"] = "done"
        s["log"].append(cd); s["current_dispatch"] = None
        s["last_mission"] = cd["mission"]
        open_talk = cd["mission"] != 4 and not s.get("ending")
        s["after_pending"] = open_talk; s["minase_pending"] = open_talk
        save(p, s, {"result": "OK"})
    out({"result": "STOP", "reason": "begin/posting/finish のどれか"}, 2)

def cmd_apply(p, args):
    s = load(p); cd = s.get("current_dispatch"); t = now()
    if not cd or cd["report_status"] != "writing": out({"result": "STOP", "reason": "report begin が先"}, 2)
    if cd["applied"]: out({"result": "ALREADY", "summary": cd.get("summary")}, 1)
    m, grade, rt = cd["mission"], cd["grade"], cd["route"]
    ok = grade in ("大成功", "成功"); r = s["regulus"]; cl = s["clues"]; ms = s["missions"]
    before = {k: v for k, v in cl.items()}
    gained = []
    if m == 1:
        if rt == "短縮": cand = ["1"] if ok else []
        elif ok: cand = ["1", "2"]
        elif ms["1"] == "pending": cand = [str(cd["rolls"]["clue_pick"])]
        else: cand = []
    elif m == 2: cand = (["3", "4"] if rt == "名刺" else ["3"]) if ok else []
    elif m == 3: cand = ["4"] if ok else []
    else: cand = ["5"] if ok else []
    for c in cand:
        if not cl[c]: cl[c] = True; gained.append(c)
    bel, sta = [], []
    bel.append(("任務に成功する", 3) if ok else ("任務に失敗する", -5))
    if m == 2 and not ok and rt != "引き返す": bel.append(("勧誘を受ける", -8))
    latex = (m == 3 and grade == "大失敗") or (m == 4 and not ok)
    if latex: bel.append(("下塗りを受ける", -15)); r["latex_stage"] = 1
    if "5" in gained: bel.append(("利用されたと知る", -5))
    sta.append(("帰還", {"大成功": -15, "成功": -15, "失敗": -25, "大失敗": -35}[grade]))
    if m == 3 and not ok and rt != "身を隠す": sta.append(("〈門番〉に見つかる", -10))
    r["belief"] = max(0, min(100, r["belief"] + sum(d for _, d in bel)))
    r["stamina"] = max(0, min(100, r["stamina"] + sum(d for _, d in sta)))
    if m == 1: ms["1"] = "success" if (cl["1"] and cl["2"]) else "partial" if (cl["1"] or cl["2"]) else "failed"
    else: ms[str(m)] = "success" if ok else "failed"
    if rt == "名刺" and ms["3"] in ("pending", "failed"): ms["3"] = "skipped"
    hs = stage(s, t); s["hayate_stage"] = hs
    ending = None; extra = {}
    if m == 4:
        if r["belief"] <= 19: ending = "C"; extra["hayate"] = "救出" if (ok and hs < 4) else "失われる"
        elif ok and hs < 4:
            ending = "A"; extra["confront"] = all(cl[c] for c in ("1", "2", "3", "5"))
            extra["kansyu"] = "取り押さえる" if grade == "大成功" else "取り逃がす"
            extra["hayate_recovery"] = {1: "元に戻る", 2: "戻るが名前を呼ばれると一瞬ためらう", 3: "戻るが名前への反応が遅れる"}[hs]
        else: ending = "B"
        extra["clues_123"] = all(cl[c] for c in ("1", "2", "3"))
    elif hs >= 4: ending = "B"; extra["clues_123"] = all(cl[c] for c in ("1", "2", "3"))
    s["ending"] = ending
    if ending == "B": extra["b_type"] = "突入失敗" if (m == 4 and not ok) else "時間切れ"
    if ending: extra.update(history(s))
    cd["applied"] = True
    summary = {"grade": grade, "route": rt, "new_clues": gained, "belief": bel, "stamina": sta,
               "belief_band": band(r["belief"]), "stamina_now": r["stamina"], "hayate_stage": hs,
               "ending": ending, **extra}
    cd["summary"] = summary
    save(p, s, {"result": "OK", "summary": summary})

def band(b): return "80以上" if b >= 80 else "60〜79" if b >= 60 else "40〜59" if b >= 40 else "20〜39" if b >= 20 else "0〜19"

def cmd_adjust(p, args):
    s = load(p); kind, d, reason = args[0], int(args[1]), args[2]; r = s["regulus"]
    words = args[4] if len(args) > 4 and args[3] == "--order" else None
    key = {"belief": "belief", "stamina": "stamina"}[kind]
    r[key] = max(0, min(100, r[key] + d))
    s["log"].append(f"{iso(now())} {kind} {d:+d} {reason}")
    if words and kind == "belief" and d < 0:
        m = (s.get("current_dispatch") or {}).get("mission")
        s["belief_orders"].append({"mission": m, "words": words[:40], "delta": d, "quoted": False})
    save(p, s, {"result": "OK", kind: r[key], "belief_band": band(r["belief"])})

def cmd_after(p, args):
    s = load(p); action = args[0] if args else ""
    if action not in AFTER: out({"result": "STOP", "reason": "行動は " + "/".join(AFTER)}, 2)
    deadline(p, s, now())
    if s.get("current_dispatch") or not s["after_pending"]:
        out({"result": "BLOCKED", "reason": "帰還後の行動は、帰還報告のあとに1回だけ"}, 1)
    key, d = AFTER[action]; r = s["regulus"]
    if key: r[key] = max(0, min(100, r[key] + d))
    words = args[2] if len(args) > 2 and args[1] == "--order" else None
    if words and key == "belief" and d < 0:
        s["belief_orders"].append({"mission": s["last_mission"], "words": words[:40], "delta": d, "quoted": False})
    s["after_pending"] = False
    s["log"].append(f"{iso(now())} 帰還後 {action}")
    save(p, s, {"result": "OK", "action": action, "belief_band": band(r["belief"]), "stamina": r["stamina"]})

def cmd_minase(p, args):
    s = load(p); stance = args[0] if args else ""
    if stance not in STANCES: out({"result": "STOP", "reason": "返し方は " + "/".join(STANCES)}, 2)
    deadline(p, s, now())
    if s.get("current_dispatch") or not s["minase_pending"]:
        out({"result": "BLOCKED", "reason": "返事は、帰還報告のあとに1回だけ"}, 1)
    s["minase"][stance] += 1; s["minase_pending"] = False
    save(p, s, {"result": "OK", "minase": s["minase"]})

def cmd_callname(p, args):
    s = load(p); name = args[0] if args else ""
    if name not in ("ハヤテ", "目録"): out({"result": "STOP", "reason": "名前は ハヤテ/目録"}, 2)
    deadline(p, s, now())
    if s.get("ending"): out({"result": "BLOCKED", "reason": "章は終わっている"}, 1)
    cd = s.get("current_dispatch")
    ctx = cd["mission"] if cd else s["last_mission"]
    if name == "ハヤテ" and not (cd and cd["mission"] == 4):
        out({"result": "BLOCKED", "reason": "ハヤテを呼び返せるのは任務4の派遣中だけ"}, 1)
    if name == "目録" and s["missions"]["2"] != "success":
        out({"result": "BLOCKED", "reason": "〈目録〉の名前をまだ知らない"}, 1)
    key = f"{name}:{ctx}"
    if key in s["called"]: out({"result": "ALREADY"}, 1)
    s["called"].append(key)
    r = s["regulus"]; r["belief"] = min(100, r["belief"] + 3)
    save(p, s, {"result": "OK", "belief_band": band(r["belief"])})

def cmd_rest(p, args):
    s = load(p); t = now(); r = s["regulus"]
    if args[0] in ("start", "end") and not s.get("current_dispatch"): deadline(p, s, t)
    if args[0] == "start":
        if s.get("current_dispatch") or s.get("resting_until") or s.get("ending"):
            out({"result": "BLOCKED", "reason": "派遣中・休息中・章の終了後は休めない"}, 1)
        if s.get("off_duty_since"): out({"result": "BLOCKED", "reason": "非番を先に終える"}, 1)
        s["resting_until"] = iso(t + timedelta(hours=6))
        s["after_pending"] = False; s["minase_pending"] = False
        save(p, s, {"result": "OK", "resting_until": s["resting_until"]})
    if args[0] == "end":
        if not s.get("resting_until"): out({"result": "NONE"}, 1)
        if t < datetime.fromisoformat(s["resting_until"]): out({"result": "NOT_YET", "resting_until": s["resting_until"]}, 1)
        if r["belief"] < 65: r["belief"] = min(65, r["belief"] + 5)
        r["stamina"] = min(100, r["stamina"] + 40); r["latex_stage"] = 0
        s["rests_taken"] += 1; s["resting_until"] = None
        s["log"].append(f"{iso(t)} 休息を終える")
        save(p, s, {"result": "OK", "belief_band": band(r["belief"]), "stamina": r["stamina"]})
    out({"result": "STOP", "reason": "start か end"}, 2)

def cmd_offduty(p, args):
    s = load(p); t = now()
    if args[0] == "start":
        if s.get("current_dispatch") or s.get("resting_until"):
            out({"result": "BLOCKED", "reason": "派遣中・休息中は非番にできない"}, 1)
        if s.get("off_duty_since"): out({"result": "ALREADY"}, 1)
        s["off_duty_since"] = iso(t); save(p, s, {"result": "OK"})
    if args[0] == "end":
        if not s.get("off_duty_since"): out({"result": "NONE"}, 1)
        h = hours_since(datetime.fromisoformat(s["off_duty_since"]), t)
        s["off_duty_total_hours"] = round(s.get("off_duty_total_hours", 0) + h, 2)
        s["off_duty_since"] = None; s["hayate_stage"] = stage(s, t)
        deadline(p, s, t)
        save(p, s, {"result": "OK", "off_duty_hours": round(h, 2), "hayate_stage": s["hayate_stage"]})
    out({"result": "STOP", "reason": "start か end"}, 2)

def cmd_radio(p, args):
    s = load(p); t = now(); cd = s.get("current_dispatch")
    if not cd: out({"result": "BLOCKED", "reason": "派遣中でない(無線は派遣中だけ)"}, 1)
    if t >= datetime.fromisoformat(cd["return_at"]): out({"result": "BLOCKED", "reason": "もう帰還している。帰還報告が先"}, 1)
    if cd["radio_used"] >= cd["radio_limit"]: out({"result": "BLOCKED", "reason": "混線(この任務の無線は使い切った)", "radio_left": 0}, 1)
    cd["radio_used"] += 1
    dep, ret = datetime.fromisoformat(cd["departed_at"]), datetime.fromisoformat(cd["return_at"])
    save(p, s, {"result": "OK", "radio_left": cd["radio_limit"] - cd["radio_used"],
                "half": "前半" if t < dep + (ret - dep) / 2 else "後半"})

def cmd_status(p, args):
    s = load(p); t = now(); cd = s.get("current_dispatch")
    deadline(p, s, t)
    info = {"now": iso(t), "hayate_stage": stage(s, t), "belief_band": band(s["regulus"]["belief"]),
            "stamina": s["regulus"]["stamina"], "missions": s["missions"],
            "clues": [k for k, v in s["clues"].items() if v], "ending": s.get("ending"),
            "resting_until": s.get("resting_until"), "off_duty": bool(s.get("off_duty_since"))}
    if cd:
        dep, ret = datetime.fromisoformat(cd["departed_at"]), datetime.fromisoformat(cd["return_at"])
        info["dispatch"] = {"mission": cd["mission"], "half": "前半" if t < dep + (ret - dep) / 2 else "後半",
                            "returned": t >= ret, "radio_left": cd["radio_limit"] - cd["radio_used"],
                            "report_status": cd["report_status"]}
    info["check"] = check(s, p)
    out(info)

def check(s, p=None):
    need = ["regulus", "missions", "clues", "hayate_stage", "off_duty_total_hours", "current_dispatch", "log", "belief_orders"]
    need += ["operator_name", "accepted_at", "resting_until", "off_duty_since", "ending"]
    miss = [k for k in need if k not in s]
    if miss: return {"result": "STOP", "reason": "項目がない " + ",".join(miss)}
    fixed, stop = [], []
    if not isinstance(s["regulus"], dict) or not isinstance(s["regulus"].get("abilities"), dict):
        return {"result": "STOP", "reason": "レグルスの項目が壊れている"}
    ab = s["regulus"]["abilities"]
    for k in ("power", "speed", "sense", "grit"):
        if not isinstance(ab.get(k), int) or not 1 <= ab[k] <= 5: stop.append(f"能力{k}が1〜5の整数でない")
    if not isinstance(s["missions"], dict) or sorted(s["missions"]) != ["1", "2", "3", "4"]: return {"result": "STOP", "reason": "任務の項目は1〜4"}
    if not isinstance(s["clues"], dict) or sorted(s["clues"]) != ["1", "2", "3", "4", "5"]: return {"result": "STOP", "reason": "手がかりの項目は1〜5"}
    for c, v in s["clues"].items():
        if not isinstance(v, bool): stop.append(f"手がかり{c}が true/false でない")
    for k in ("accepted_at", "resting_until", "off_duty_since"):
        if s[k] is not None:
            try: datetime.fromisoformat(s[k])
            except Exception: stop.append(f"{k}の日時が読めない")
    if not isinstance(s["belief_orders"], list) or not isinstance(s["log"], list): stop.append("belief_orders か log が一覧でない")
    def clamp(d, k, lo, hi, name):
        v = d.get(k)
        if not isinstance(v, (int, float)): stop.append(name + "が数でない"); return
        c = min(hi, max(lo, v))
        if c != v: d[k] = c; fixed.append(f"{name} {v}→{c}")
    r = s["regulus"]
    clamp(r, "belief", 0, 100, "信念"); clamp(r, "stamina", 0, 100, "体力")
    clamp(r, "latex_stage", 0, 1, "下塗り"); clamp(s, "hayate_stage", 1, 4, "ハヤテの段階")
    clamp(s, "off_duty_total_hours", 0, 10**6, "非番の合計")
    ms = s["missions"]
    for m, v in ms.items():
        if v not in {"pending", "success", "failed", "partial", "skipped"}: stop.append(f"任務{m}の状態が不明({v})")
    src = {"1": ["1"], "2": ["1"], "3": ["2"], "4": ["2", "3"], "5": ["4"]}
    for c, got in s["clues"].items():
        if got and all(ms.get(m) == "pending" for m in src.get(c, [])): stop.append(f"手がかり{c}があるのに入手できる任務が未着手")
    if ms.get("2") != "pending" and ms.get("1") == "pending": stop.append("任務1より先に任務2が進んでいる")
    if ms.get("3") not in ("pending",) and ms.get("2") == "pending": stop.append("任務2より先に任務3が進んでいる")
    if ms.get("4") != "pending" and ms.get("2") == "pending": stop.append("任務2より先に任務4が進んでいる")
    if ms.get("3") == "skipped" and not s["clues"].get("4"): stop.append("任務3を飛ばしたのに手がかり4がない")
    e = s.get("ending")
    if e not in (None, "A", "B", "C"): stop.append("結末の値が不明")
    if e in ("A", "C") and ms.get("4") == "pending": stop.append("任務4の前に結末AかCが出ている")
    cd = s["current_dispatch"]
    if cd is not None:
        if not isinstance(cd, dict) or cd.get("mission") not in (1, 2, 3, 4): stop.append("派遣中の任務番号が不明")
        else:
            for k in ("guideline", "route", "grade", "rolls", "events", "departed_at", "return_at", "radio_used", "radio_limit", "report_status", "applied"):
                if k not in cd: stop.append(f"派遣中の{k}がない")
            if cd.get("grade") not in ("大成功", "成功", "失敗", "大失敗"): stop.append("派遣中の判定が不明")
            if cd.get("route") not in ("通常", "短縮", "名刺", "引き返す", "身を隠す"): stop.append("派遣中の経路が不明")
            if s["missions"].get(str(cd.get("mission"))) in ("success", "skipped") and not cd.get("applied"): stop.append("終わった任務に派遣している")
            clamp(cd, "radio_used", 0, cd.get("radio_limit", 3), "無線の回数")
            st = cd.get("report_status")
            if st not in ("none", "writing", "posting", "done"): stop.append("報告の状態が不明")
            if st == "none" and cd.get("applied"): stop.append("報告に着手していないのに数値が反映済み")
            if st in ("posting", "done") and not cd.get("applied"): stop.append("数値を反映せずに報告が進んでいる")
            if st == "done": stop.append("報告が終わったのに派遣が残っている")
            if s.get("resting_until"): stop.append("派遣中なのに休息中になっている")
            if s.get("off_duty_since"): stop.append("派遣中なのに非番になっている")
            try:
                if datetime.fromisoformat(cd["departed_at"]) >= datetime.fromisoformat(cd["return_at"]): stop.append("帰還時刻が出発より前")
            except Exception: stop.append("出発・帰還の時刻が読めない")
            if e and not cd.get("applied"): stop.append("結末が出たのに数値が未反映")
    if s.get("resting_until") and s.get("off_duty_since"): stop.append("休息中なのに非番になっている")
    if stop: return {"result": "STOP", "reason": " / ".join(stop)}
    if fixed:
        s["log"].append("自動修正: " + " / ".join(fixed))
        if p:
            with open(p, "w", encoding="utf-8") as f:
                json.dump(s, f, ensure_ascii=False, indent=2)
        return {"result": "FIXED", "fixed": fixed}
    return {"result": "OK"}

if __name__ == "__main__":
    p, c, a = sys.argv[1], sys.argv[2], sys.argv[3:]
    if c == "check":
        r = check(load(p), p); out(r, {"OK": 0, "FIXED": 1, "STOP": 2}[r["result"]])
    f = {"init": cmd_init, "rate": cmd_rate, "depart": cmd_depart, "report": cmd_report, "apply": cmd_apply,
         "adjust": cmd_adjust, "after": cmd_after, "minase": cmd_minase, "callname": cmd_callname, "rest": cmd_rest, "radio": cmd_radio, "offduty": cmd_offduty, "status": cmd_status}.get(c)
    if not f: out({"result": "STOP", "reason": "不明なコマンド"}, 2)
    f(p, a)
