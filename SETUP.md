# Raspberry Pi Zero 2 W — IPカメラ構築メモ

## デバイス情報
- 機体: Raspberry Pi Zero 2 W
- OS: Debian GNU/Linux 13 (trixie)
- Tailscale IP: `100.126.231.82`
- SSH: `ssh pi@100.126.231.82`
- カメラ: ov5647 (Camera Module v1、CSI接続)
- sudo パスワード: 各自管理（NOPASSWDは旧cariot限定のため都度必要）

## サービス構成
| サービス | ポート | 状態 | 備考 |
|---|---|---|---|
| `camstream.service` | 8081 | 有効・稼働中 | MJPEGストリーミング本体 |
| `cariot.service` | 5000 | 停止中(無効化せず) | 旧車載監視システム、削除なし |
| `motion.service` | 8080/8081 | 無効化済み | legacy V4L2非対応のため断念 |

## 視聴URL
- **WebUI**: `http://100.126.231.82:8081/`（iPhoneはTailscaleアプリ起動後にSafariで開く）
- **直接ストリーム**: `http://100.126.231.82:8081/stream.mjpg`

## Tailscale サブネットルーター(2026-07-14〜)
raspizero2 が turtlewater(ESP32)用の Tailscale サブネットルーターを兼任。旧デスクトップPC (desktop-a2ii0o2) は電気代節約のため役目を終え、常時稼働不要になった。

- 広告サブネット: `192.168.1.0/24`
- IPフォワーディング: `/etc/sysctl.conf` に `net.ipv4.ip_forward=1` / `net.ipv6.conf.all.forwarding=1` を追記済み(永続化・有効化済み)
- 起動コマンド: `sudo tailscale up --advertise-routes=192.168.1.0/24 --accept-routes`
- 管理コンソール(https://login.tailscale.com/admin/machines)で `rasberrypizero2whlite` の `192.168.1.0/24` ルートを承認済み、desktop-a2ii0o2側の旧ルートは承認解除済み
- ESP32(turtlewater, `192.168.1.5`)への到達確認済み(`curl http://192.168.1.5/` → HTTP 200)

## スクリプト配置
- `/home/pi/camstream/stream.py` — MJPEGストリーミングサーバー本体

## stream.py 仕様
- `rpicam-vid`(libcamera)をサブプロセスで起動
- stdout から JPEG フレームを分割（`\xff\xd8`〜`\xff\xd9`）
- Python `ThreadingHTTPServer` で `multipart/x-mixed-replace` 配信
- 解像度: **1280x720** / フレームレート: **15fps** / 回転: **180度**
- `/` でWebUI HTML、`/stream.mjpg` でMJPEGストリーム

## 技術的ポイント・ハマりどころ
- **legacy V4L2は機能しない**: Debian trixie上の`bcm2835_unicam_legacy`は`VIDIOC_STREAMON`がInvalid argumentになる。`motion`パッケージはlegacy V4L2前提のため使用不可
- **libcamerify未同梱**: `rpicam-apps`をインストールしてもtrixieでは`libcamerify`バイナリが存在しない（apparmor profileのみ）
- **rpicam-still/rpicam-vidは正常動作**: libcameraネイティブパスのみが機能する
- **`ustreamer`もlegacy V4L2のみ**: libcamera入力プラグインなし(v5.4)
- **解決策**: `rpicam-vid -o - --codec mjpeg`をPythonサブプロセスで起動し、フレームパースして自前HTTPサーバー配信

## カスタマイズ箇所
stream.py 冒頭の変数で調整:
```python
WIDTH, HEIGHT, FRAMERATE = 1280, 720, 15
```
回転変更は `'--rotation', '180'` の値を `0` / `90` / `270` / `180` に変更。

## 再起動・管理コマンド
```bash
sudo systemctl restart camstream    # 設定変更後に再起動
sudo systemctl status camstream     # 状態確認
sudo journalctl -u camstream -f     # ログ確認
sudo systemctl start cariot         # 旧cariotを再開する場合
```
