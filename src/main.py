"""電腦端主程式：接收 ESP32 資料、記錄、統計。"""
import getpass
import random
from datetime import datetime
from pathlib import Path

import storage
from analysis import collect_records, parse_payload, summarize

BROKER = "mqtt.clearsky.idv.tw"
PORT = 1883
CLIENT_ID = "D1546836-pc"
TOPIC_DATA = "D1546836/aita/esp32/mold/dht"
DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def ask_number(prompt: str, low: int, high: int, default: int) -> int:
    """讀取範圍內的整數，直接按 Enter 使用預設值。"""
    while True:
        text = input(f"{prompt}（{low}-{high}，預設 {default}）：").strip()
        if not text:
            return default
        if text.isdecimal() and low <= int(text) <= high:
            return int(text)
        print("輸入錯誤，請重新輸入整數。")


def handle_reading(reading: dict, limit: int, history: dict, prefix: str) -> dict:
    """判斷門檻、寫入 CSV 與 JSON，回傳完整紀錄。"""
    now = datetime.now()
    record = {
        "time": now.isoformat(timespec="seconds"),
        **reading,
        "alarm": reading["humidity"] > limit,
    }
    day = history.setdefault(now.strftime("%Y-%m-%d"), {})
    day.setdefault(now.strftime("%H"), []).append(record)
    storage.append_csv(DATA_DIR / f"{prefix}readings.csv", record)
    storage.save_history(DATA_DIR / f"{prefix}history.json", history)
    status = "濕度過高" if record["alarm"] else "正常"
    print(f"{record['time']}  溫度 {record['temperature']:.1f}°C  "
          f"濕度 {record['humidity']:.1f}%  {status}")
    return record


def run_simulation(count: int, limit: int, history: dict) -> None:
    """不需硬體，用隨機資料測試流程（存成 sim_ 開頭的檔案）。"""
    for _ in range(count):
        reading = {"temperature": random.uniform(22, 30),
                   "humidity": random.uniform(55, 85)}
        handle_reading(reading, limit, history, "sim_")


def run_mqtt(count: int, limit: int, history: dict) -> None:
    """訂閱 Broker，收滿指定筆數後結束。"""
    import paho.mqtt.client as mqtt

    received = []

    def on_connect(client, userdata, flags, reason_code, properties):
        if reason_code.is_failure:
            print(f"連線被拒絕：{reason_code}")
        else:
            client.subscribe(TOPIC_DATA)
            print("已連線，等待 ESP32 資料（Ctrl+C 結束）")

    def on_message(client, userdata, message):
        reading = parse_payload(message.payload)
        if reading is None:
            print("收到格式錯誤的資料，略過")
            return
        received.append(handle_reading(reading, limit, history, ""))
        if len(received) >= count:
            client.disconnect()

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=CLIENT_ID)
    client.username_pw_set(input("MQTT 帳號：").strip(),
                           getpass.getpass("MQTT 密碼："))
    client.on_connect = on_connect
    client.on_message = on_message
    try:
        client.connect(BROKER, PORT, keepalive=60)
        client.loop_forever()
    except OSError as e:
        print(f"無法連上 Broker：{e}")


def main() -> None:
    """取得使用者設定、收資料、顯示統計。"""
    print("=== 宿舍防霉濕度紀錄系統 ===")
    limit = ask_number("濕度警戒值 %", 30, 95, 70)
    count = ask_number("要收幾筆資料", 1, 1000, 10)
    simulate = input("使用模擬資料？(y/N)：").strip().lower() == "y"
    prefix = "sim_" if simulate else ""
    history = storage.load_history(DATA_DIR / f"{prefix}history.json")
    try:
        if simulate:
            run_simulation(count, limit, history)
        else:
            run_mqtt(count, limit, history)
    except KeyboardInterrupt:
        print("\n使用者停止")
    stats = summarize(collect_records(history))
    if stats is None:
        print("沒有資料可統計")
        return
    print(f"累計 {stats['count']} 筆｜平均 {stats['average']:.1f}%｜"
          f"最高 {stats['max']:.1f}%｜最低 {stats['min']:.1f}%｜"
          f"超標 {stats['alarms']} 次")


if __name__ == "__main__":
    main()
