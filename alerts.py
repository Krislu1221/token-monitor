#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""额度阈值提醒：扫描面板数据，超过阈值时弹 macOS 通知。

被 poller.py 在每次刷新后调用（check_alerts(data)），也支持手动跑：
    .venv/bin/python alerts.py

规则（写在 RULES 里，改阈值只改这里）：
  · 百分比类：>= 阈值（默认 90%）→ 提醒；每周只提醒一次
  · 余额类：低于阈值（如 ¥10 / $5）或为负 → 提醒；每天只提醒一次

提醒状态保存在 .creds/alert_state.json（600），记录每条规则上次提醒时间。
"""
from __future__ import annotations

import json
import os
import subprocess
import time

BASE = os.path.dirname(os.path.abspath(__file__))
STATE_FILE = os.path.join(BASE, ".creds", "alert_state.json")
STATUS_FILE = os.path.join(BASE, "status.json")

# (规则 id, 平台, 显示名, 取值, 阈值, 类型 pct|bal, 提醒周期秒)
RULES = [
    # 火山 AP：5h / 周 / 月
    ("volc_ap_5h", "volc", "火山 AP 5h", "pct:5h", 90, "pct", 86400),
    ("volc_ap_weekly", "volc", "火山 AP 周", "pct:weekly", 90, "pct", 604800),
    ("volc_ap_monthly", "volc", "火山 AP 月", "pct:monthly", 90, "pct", 604800),
    # MiniMax M Plan
    ("minimax_5h", "minimax", "MiniMax M 5h", "plan:5h", 90, "pct", 86400),
    ("minimax_week", "minimax", "MiniMax M 周", "plan:weekly", 90, "pct", 604800),
    # 小米 MiMo
    ("mimo_tp", "mimo", "MiMo TP", "mimo:plan", 90, "pct", 604800),
    # 腾讯 Token Plan
    ("tencent_tp", "tencent", "腾讯 TP", "pct:额度", 90, "pct", 604800),
    ("tencent_hy", "tencent", "腾讯 Hy TP", "hy:额度", 90, "pct", 604800),
    # 余额类（低于阈值或为负）
    ("deepseek_bal", "deepseek", "DeepSeek 余额", "bal", 10, "bal", 86400),
    ("qwen_bal", "qwen", "千问余额", "bal", 10, "bal", 86400),
    ("tencent_bal", "tencent", "腾讯余额", "bal", 10, "bal", 86400),
    ("openrouter_bal", "openrouter", "OpenRouter 余额", "bal", 5, "bal", 86400),
    ("nous_bal", "nous", "Nous 余额", "bal", 5, "bal", 86400),
    ("liangjiang_bal", "liangjiang", "两江余额", "bal", 0, "bal", 86400),
]


def _load_state():
    try:
        with open(STATE_FILE, encoding="utf-8") as f:
            return json.load(f) or {}
    except Exception:
        return {}


def _save_state(st):
    try:
        os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
        with open(STATE_FILE, "w", encoding="utf-8") as f:
            json.dump(st, f)
        os.chmod(STATE_FILE, 0o600)
    except Exception:
        pass


def _notify(title, message):
    """常驻告警对话框：必须手动点「好」才关，不会闪过就没。

    用 display alert 而非 display notification；按钮设为「知道了 / 稍后处理」。
    超时给 120s（对话框不阻塞 poller 太久），失败静默不影响监控主流程。
    """
    try:
        t = str(title).replace('"', "'").replace('\\', '')[:80]
        m = str(message).replace('"', "'").replace('\\', '')[:200]
        script = (
            'display alert "%s" message "%s" '
            'buttons {"知道了", "稍后处理"} default button "知道了"'
        ) % (t, m)
        # 用 Popen 不等待：弹窗常驻但绝不阻塞 poller 的 HTTP 服务
        subprocess.Popen(["/usr/bin/osascript", "-e", script],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass


def _extract(data, pid, field):
    """从 provider 的 auto 数据里取值。"""
    prov = next((p for p in data.get("providers") or [] if p.get("id") == pid), None)
    if not prov:
        return None
    a = prov.get("auto") or {}

    if field == "bal":
        # DeepSeek/智谱: balance_infos[0].total 才是余额（available 是布尔"是否可用"）
        infos = a.get("balance_infos") or []
        if infos and isinstance(infos[0], dict) and infos[0].get("total") is not None:
            try:
                return float(infos[0]["total"])
            except Exception:
                pass
        if a.get("available") is not None and isinstance(a.get("available"), (int, float, str)):
            try:
                return float(a["available"])
            except Exception:
                return None
        # OpenRouter / Nous：auto.balance 直接就是数字（USD），不是 dict
        if isinstance(a.get("balance"), (int, float)):
            try:
                return float(a["balance"])
            except Exception:
                return None
        if isinstance(a.get("balance"), dict) and a["balance"].get("available") is not None:
            try:
                return float(a["balance"]["available"])
            except Exception:
                return None
        return None

    if field.startswith("pct:"):
        label = field.split(":", 1)[1]
        for x in a.get("periods") or []:
            if x.get("label") == label and x.get("pct") is not None:
                return float(x["pct"])
        return None

    if field.startswith("plan:"):
        label = field.split(":", 1)[1]
        plan = a.get("plan") or {}
        for x in plan.get("periods") or []:
            if x.get("label") == label and x.get("pct") is not None:
                return float(x["pct"])
        return None

    if field.startswith("hy:"):
        label = field.split(":", 1)[1]
        hy = a.get("hy") or {}
        for x in hy.get("periods") or []:
            if x.get("label") == label and x.get("pct") is not None:
                return float(x["pct"])
        return None

    if field.startswith("mimo:"):
        label = field.split(":", 1)[1]
        for x in a.get("periods") or []:
            if x.get("label") == label and x.get("pct") is not None:
                return float(x["pct"])
        return None
    return None


def check_alerts(data=None):
    if data is None:
        try:
            with open(STATUS_FILE, encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            return []

    st = _load_state()
    now = time.time()
    fired = []

    for rid, pid, name, field, threshold, kind, cooldown in RULES:
        val = _extract(data, pid, field)
        if val is None:
            continue
        # 判断
        if kind == "pct":
            hit = val >= threshold
            detail = "已用 %.1f%%（阈值 %.0f%%）" % (val, threshold)
        else:
            hit = val < threshold or val < 0
            detail = "余额 %.2f（阈值 %.0f）" % (val, threshold)
        if not hit:
            continue
        # 限频
        last = float(st.get(rid) or 0)
        if now - last < cooldown:
            continue
        st[rid] = now
        fired.append({"rule": rid, "name": name, "value": val, "detail": detail})

    if fired:
        _save_state(st)
        # 合并成一个常驻对话框，不再一次弹 N 个
        lines = ["%s：%s" % (x["name"], x["detail"]) for x in fired]
        summary = "\n".join(lines[:8])
        if len(lines) > 8:
            summary += "\n…以及另外 %d 项" % (len(lines) - 8)
        _notify("Token Monitor · %d 项额度提醒" % len(fired), summary)
    return fired


if __name__ == "__main__":
    out = check_alerts()
    if out:
        for x in out:
            print("已提醒:", x["name"], x["detail"])
    else:
        print("无需提醒")
