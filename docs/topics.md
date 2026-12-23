# MQTT Topic 規劃表

| Topic | 方向 | Payload 範例 | QoS | Retain |
|---|---|---|---|---|
| D1546836/aita/esp32/mold/dht | ESP32 → Broker → Node-RED／電腦 | {"t":26,"h":64,"alarm":false} | 0 | 否 |
| D1546836-nr/aita/esp32/mold/cmd | Node-RED → ESP32 | buzzer_on／buzzer_off／auto | 0 | 否 |

課堂 Broker 只接受發布到「自己的 client ID/aita/esp32/...」，不符合的訊息會被丟棄且沒有錯誤訊息。
Client ID：ESP32 = D1546836、Node-RED = D1546836-nr、電腦端 = D1546836-pc。

- QoS 0：每 10 秒更新，偶爾遺失一筆可接受。
- 不保留：避免顯示過期讀數或重播舊指令。
- Wi-Fi／Broker 斷線：約每 15 秒重試。感測失敗：略過本輪。
