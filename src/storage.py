"""感測資料的檔案存取：CSV 紀錄與 JSON 歷史。"""
import csv
import json
from pathlib import Path

FIELDS = ["time", "temperature", "humidity", "alarm"]


def append_csv(path: Path, record: dict) -> bool:
    """把一筆讀數加到 CSV；成功回傳 True。"""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        is_new = not path.exists()
        with open(path, "a", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=FIELDS)
            if is_new:
                writer.writeheader()
            writer.writerow(record)
        return True
    except OSError as e:
        print(f"CSV 寫入失敗：{e}")
        return False


def load_history(path: Path) -> dict:
    """讀取 {日期: {小時: [紀錄]}}；檔案不存在或損壞時回傳空 dict。"""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as e:
        print(f"歷史檔讀取失敗：{e}")
        return {}


def save_history(path: Path, history: dict) -> bool:
    """儲存巢狀歷史資料；成功回傳 True。"""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(history, f, ensure_ascii=False, indent=2)
        return True
    except OSError as e:
        print(f"歷史檔寫入失敗：{e}")
        return False
