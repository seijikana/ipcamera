# Tailscale サブネットルーター移行記録(2026-07-14)

## 目的
turtlewater(ESP32)への外出先アクセス用Tailscaleサブネットルーターを、常時稼働のデスクトップPC(desktop-a2ii0o2, 4930K)からraspizero2(IPカメラ兼用、Raspberry Pi Zero 2 W)へ移行し、電気代を節約する。

## 移行前の構成
- desktop-a2ii0o2 が `192.168.1.0/24` を広告するサブネットルーターとして稼働
- ESP32 ローカルIP: `192.168.1.5`

## 実施内容

### 1. raspizero2側の設定(SSH: `pi@100.126.231.82`)
- IPフォワーディング有効化(即時 + `/etc/sysctl.conf` に永続化)
  ```bash
  sudo sysctl -w net.ipv4.ip_forward=1 net.ipv6.conf.all.forwarding=1
  # /etc/sysctl.conf に追記:
  # net.ipv4.ip_forward = 1
  # net.ipv6.conf.all.forwarding = 1
  ```
- サブネット広告開始
  ```bash
  sudo tailscale up --advertise-routes=192.168.1.0/24 --accept-routes
  ```

### 2. Tailscale管理コンソールでの手動操作(ユーザー実施)
- https://login.tailscale.com/admin/machines
- `rasberrypizero2whlite` の `192.168.1.0/24` ルートを承認
- `desktop-a2ii0o2` の旧ルート承認を解除(二重広告回避)

### 3. 動作確認
- raspizero2から `curl http://192.168.1.5/` → HTTP 200(ESP32到達確認)
- iPhone(Tailscaleアプリ)→ raspizero2経由 → ESP32 Web UI アクセス成功

### 4. トラブルシューティング: desktop-a2ii0o2のインターネット接続断
**症状**: 移行後、desktop-a2ii0o2から `login.tailscale.com` を含む一般インターネットに一切アクセスできなくなった。

**原因**: desktop-a2ii0o2に旧設定の `--accept-routes` が有効なまま残っていた。raspizero2が広告する `192.168.1.0/24` ルートをdesktop-a2ii0o2自身が受け入れてしまい、Tailscale経由のルート(metric 5)がローカルLANルート(metric 281)より優先され、ローカルゲートウェイ`192.168.1.1`宛の通信までTailscale経由に誤ってルーティングされていた。

**対応**:
```powershell
tailscale set --accept-routes=false
```
実行後、`192.168.1.0/24`宛のルートはローカルLAN経由のみに復元され、インターネット接続・Tailscale管理コンソールへのアクセスとも復旧。

## 移行後の構成
- **サブネットルーター**: raspizero2(rasberrypizero2whlite) — `192.168.1.0/24` を広告
- **desktop-a2ii0o2**: `--accept-routes=false`。サブネットルーター役から退役、シャットダウン可能
- 詳細な現状構成は [SETUP.md](SETUP.md)(raspizero2)、[../turtlewater/CLAUDE.md](../turtlewater/CLAUDE.md)(turtlewater側アクセス情報)を参照
