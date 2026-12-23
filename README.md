# 宿舍防霉濕度警報系統
用 ESP32 量測宿舍濕度，超過 70% 時蜂鳴器警報，並在 Node-RED Dashboard 顯示。

## 解決的情境
身為住宿生，我希望房間濕度超過 70% 時收到警報，因為我的衣物和書本會發霉。

## 硬體清單與接線表
| 元件 | 元件腳位 | ESP32 腳位 | 電壓 |
|---|---|---|---|
| DHT11 | DATA | GPIO4 | 3.3V |
| 被動式蜂鳴器 | I/O | GPIO25 | 3.3V |
| DHT11／蜂鳴器 | VCC、GND | 3V3、GND | 3.3V |

另需 ESP32 開發板、麵包板、杜邦線、USB 電源。

## 系統架構圖與裝置爆炸圖
![架構圖](docs/architecture.png)
![爆炸圖](docs/exploded_view.png)

## MQTT Topic
見 [docs/topics.md](docs/topics.md)。

## 安裝與執行
1. ESP32：在 Thonny 安裝 `umqtt.simple`；將 `esp32/wifi_config.example.py` 複製成 `wifi_config.py` 並填寫，和 `main.py` 一起上傳到板子。
2. 電腦端：`cd src`、`uv sync`、`uv run main.py`（沒有硬體時輸入 y 用模擬資料）。
3. Node-RED：安裝 `node-red-dashboard`，匯入 `node-red/flow.json`，在 Broker 設定的「安全」分頁填帳密，Deploy。
4. 開啟 http://localhost:1880/ui

## 已知問題與未來工作
- 未實作斷線離線提示（LWT）與手機通知。
- 警戒值：ESP32 與 Dashboard 固定 70%，電腦端的設定只影響電腦紀錄。

## 參考資料與 AI 使用聲明
MicroPython、umqtt.simple、paho-mqtt、Node-RED 官方文件。
使用 Claude 協助：ESP32 除錯、電腦端程式、Node-RED flow 與文件草稿。
我自己的修改與驗證：（請填寫）
