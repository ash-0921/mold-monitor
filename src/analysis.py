"""資料解析與統計。"""
import json


def parse_payload(raw: bytes) -> dict | None:
    """把 MQTT 內容轉成讀數 dict；格式錯誤回傳 None。"""
    try:
        data = json.loads(raw.decode("utf-8"))
        return {"temperature": float(data["t"]), "humidity": float(data["h"])}
    except (UnicodeDecodeError, ValueError, KeyError, TypeError):
        return None


def collect_records(node) -> list:
    """遞迴走訪巢狀歷史（日期 → 小時 → 紀錄），收集所有紀錄。

    終止條件：遇到 list（紀錄清單）就直接回傳；
    遇到 dict 才往下一層遞迴；其他型別回傳空清單。
    """
    if isinstance(node, list):
        return list(node)
    if isinstance(node, dict):
        records = []
        for child in node.values():
            records.extend(collect_records(child))
        return records
    return []


def summarize(records: list) -> dict | None:
    """回傳筆數、濕度平均／最大／最小與超標次數；無資料回傳 None。"""
    if not records:
        return None
    values = [r["humidity"] for r in records]
    return {
        "count": len(values),
        "average": sum(values) / len(values),
        "max": max(values),
        "min": min(values),
        "alarms": sum(1 for r in records if r["alarm"]),
    }
