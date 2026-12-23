import network
import time
import dht
import ujson

from machine import Pin, PWM
from umqtt.simple import MQTTClient
from wifi_config import WIFI_SSID, WIFI_PASSWORD, MQTT_USER, MQTT_PASSWORD


MQTT_SERVER = "mqtt.clearsky.idv.tw"
MQTT_PORT = 1883

# 課堂 Broker 規定：只能發布到「自己的 client ID/aita/esp32/...」
# 不符合時資料會被丟掉，而且不會有錯誤訊息
CLIENT_ID = "D1546836"

TOPIC_DATA = "D1546836/aita/esp32/mold/dht"
TOPIC_CMD = "D1546836-nr/aita/esp32/mold/cmd"   # Node-RED 的 client ID 用 D1546836-nr


# ==========================================
# 3. 硬體設定
# ==========================================

# DHT11 溫濕度感測器
sensor = dht.DHT11(Pin(4))

# 被動式蜂鳴器 GPIO25
buzzer = PWM(Pin(25))
buzzer.freq(2000)
buzzer.duty(0)

# 濕度警戒值
HUMIDITY_LIMIT = 70

# 每10秒上傳一次
UPLOAD_INTERVAL = 10000

# 蜂鳴器模式
buzzer_mode = "auto"

# MQTT 客戶端
client = None

# Wi-Fi 物件
wlan = network.WLAN(network.STA_IF)


# ==========================================
# 4. Wi-Fi 連線
# ==========================================

def connect_wifi():
    """初始化並連接 iPhone 個人熱點。"""

    global wlan, client

    print("正在初始化 Wi-Fi...")

    try:
        # 斷開舊 MQTT 連線，避免殘留
        if client is not None:
            try:
                client.disconnect()
            except Exception:
                pass
            client = None

        # 關閉 Wi-Fi，清除舊狀態
        try:
            wlan.active(False)
            time.sleep(2)
        except Exception as e:
            print("Wi-Fi 關閉提示:", type(e).__name__, e)

        # 重新開啟 Wi-Fi
        wlan.active(True)
        time.sleep(3)

        if wlan.isconnected():
            print("Wi-Fi 已連線")
            print("IP:", wlan.ifconfig())
            return True

        print("正在連接 Wi-Fi:", WIFI_SSID)

        wlan.connect(WIFI_SSID, WIFI_PASSWORD)

        # 最多等待20秒
        for i in range(20):
            if wlan.isconnected():
                print("Wi-Fi 連線成功！")
                print("IP:", wlan.ifconfig())
                return True

            print("等待 Wi-Fi:", i + 1, "/20")
            time.sleep(1)

        print("Wi-Fi 連線逾時")
        return False

    except Exception as e:
        print("Wi-Fi 連線錯誤:", type(e).__name__, e)

        try:
            wlan.disconnect()
            wlan.active(False)
        except Exception:
            pass

        return False


# ==========================================
# 5. 蜂鳴器控制
# ==========================================

def buzzer_on():
    """開啟被動式蜂鳴器。"""

    buzzer.freq(2000)
    buzzer.duty(512)


def buzzer_off():
    """關閉蜂鳴器。"""

    buzzer.duty(0)


def check_humidity(humidity):
    """依照濕度與遠端模式控制蜂鳴器。"""

    if buzzer_mode == "on":
        buzzer_on()
    elif buzzer_mode == "off":
        buzzer_off()
    elif humidity > HUMIDITY_LIMIT:
        buzzer_on()
        print("警告！濕度過高！蜂鳴器響起！")
    else:
        buzzer_off()


# ==========================================
# 6. MQTT 接收指令
# ==========================================

def mqtt_callback(topic, msg):
    """接收 Node-RED 傳來的控制指令。"""

    global buzzer_mode

    try:
        # 收到自己剛上傳的資料，代表 Broker 真的有收下
        if topic.decode() == TOPIC_DATA:
            print("Broker 確認收到資料")
            return

        command = msg.decode().strip()

        print("收到 MQTT 指令:", topic, command)

        if command == "buzzer_on":
            buzzer_mode = "on"
            buzzer_on()
            print("遠端強制開啟蜂鳴器")

        elif command == "buzzer_off":
            buzzer_mode = "off"
            buzzer_off()
            print("遠端關閉蜂鳴器")

        elif command == "auto":
            buzzer_mode = "auto"
            print("恢復自動濕度警報模式")

    except Exception as e:
        print("MQTT 指令錯誤:", type(e).__name__, e)


# ==========================================
# 7. MQTT 連線
# ==========================================

def connect_mqtt():
    """連接 MQTT 並訂閱控制指令。"""

    global client

    try:
        print("正在連接 MQTT...", MQTT_SERVER, MQTT_PORT, CLIENT_ID)

        mqtt_client = MQTTClient(
            CLIENT_ID,
            MQTT_SERVER,
            port=MQTT_PORT,
            user=MQTT_USER,
            password=MQTT_PASSWORD,
            keepalive=60
        )
        mqtt_client.set_callback(mqtt_callback)
        mqtt_client.connect()
        mqtt_client.subscribe(TOPIC_CMD, qos=0)
        mqtt_client.subscribe(TOPIC_DATA, qos=0)   # 收回自己的資料，確認有上傳成功

        client = mqtt_client

        print("MQTT 連線成功！")
        print("訂閱 Topic:", TOPIC_CMD)

        return True

    except Exception as e:
        print("MQTT 連線失敗:", type(e).__name__, e)

        try:
            mqtt_client.disconnect()
        except Exception:
            pass

        client = None
        return False


# ==========================================
# 8. DHT11 感測器讀取
# ==========================================

def read_sensor():
    """讀取 DHT11 溫度與濕度。"""

    try:
        sensor.measure()

        temperature = sensor.temperature()
        humidity = sensor.humidity()

        if temperature is None or humidity is None:
            raise ValueError("感測器沒有資料")

        return {
            "temperature": temperature,
            "humidity": humidity
        }

    except Exception as e:
        print("DHT11 讀取失敗:", type(e).__name__, e)
        return None


# ==========================================
# 9. MQTT 發布資料
# ==========================================

def publish_data(data):
    """發布溫濕度資料至 MQTT。"""

    global client

    if client is None:
        return False

    try:
        payload = {
            "t": data["temperature"],
            "h": data["humidity"],
            "alarm": data["humidity"] > HUMIDITY_LIMIT
        }

        message = ujson.dumps(payload)

        client.publish(
            TOPIC_DATA,
            message,
            qos=0,
            retain=False
        )

        print("MQTT 發布成功:", message)
        return True

    except Exception as e:
        print("MQTT 發布失敗:", type(e).__name__, e)

        try:
            client.disconnect()
        except Exception:
            pass

        client = None
        return False


# ==========================================
# 10. 主程式
# ==========================================

def main():
    """執行 ESP32 溫濕度監測系統。"""

    global client

    print("==============================")
    print(" ESP32 溫濕度監測系統")
    print("==============================")

    wifi_ok = connect_wifi()

    if wifi_ok:
        connect_mqtt()

    last_upload = time.ticks_ms()
    last_wifi_retry = time.ticks_ms()
    last_mqtt_retry = time.ticks_ms()

    while True:
        try:
            current_time = time.ticks_ms()

            # ------------------------------
            # A. Wi-Fi 斷線檢查
            # ------------------------------
            if not wlan.isconnected():
                if time.ticks_diff(current_time, last_wifi_retry) >= 15000:
                    print("Wi-Fi 斷線，準備重新連線")
                    last_wifi_retry = current_time
                    connect_wifi()

            # ------------------------------
            # B. MQTT 重新連線
            # ------------------------------
            if wlan.isconnected() and client is None:
                if time.ticks_diff(current_time, last_mqtt_retry) >= 15000:
                    last_mqtt_retry = current_time
                    connect_mqtt()

            # ------------------------------
            # C. 接收 MQTT 指令
            # ------------------------------
            if client is not None and wlan.isconnected():
                try:
                    client.check_msg()
                except Exception as e:
                    print("MQTT 接收錯誤:", type(e).__name__, e)
                    try:
                        client.disconnect()
                    except Exception:
                        pass
                    client = None

            # ------------------------------
            # D. 每10秒讀取感測器
            # ------------------------------
            current_time = time.ticks_ms()

            if time.ticks_diff(current_time, last_upload) >= UPLOAD_INTERVAL:
                last_upload = current_time

                data = read_sensor()

                if data is not None:
                    temperature = data["temperature"]
                    humidity = data["humidity"]

                    print("")
                    print("==============================")
                    print("溫度:", temperature, "°C")
                    print("濕度:", humidity, "%")
                    print("==============================")

                    check_humidity(humidity)

                    if humidity > HUMIDITY_LIMIT:
                        print("狀態：濕度過高")
                    else:
                        print("狀態：正常")

                    if client is not None and wlan.isconnected():
                        publish_data(data)
                else:
                    print("本次感測失敗，等待下次讀取")

            time.sleep(0.2)

        except Exception as e:
            print("主程式錯誤:", type(e).__name__, e)
            time.sleep(2)


# ==========================================
# 11. 程式進入點
# ==========================================

try:
    main()

except KeyboardInterrupt:
    print("使用者停止程式")

finally:
    buzzer_off()

    try:
        if client is not None:
            client.disconnect()
    except Exception:
        pass

    try:
        buzzer.deinit()
    except Exception:
        pass

    print("ESP32 系統已停止")