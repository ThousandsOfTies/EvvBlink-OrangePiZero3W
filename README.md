# EvvBlink-OrangePiZero3W

Orange Pi Zero 3W で外付け LED を500 msごとに反転します。ボタンを押すたびに125 msと500 msを切り替え、押し続けても切り替えは1回です。
[EvvKoyori-M5StickS3](../EvvKoyori-M5StickS3/README.md) 準拠の統一構成（`build.py`・`simulate.py`・`simulation/server.py`・`start`/`status`/`logs`/`stop` フック）へ移行済みです。詳細は [BUILD.md](BUILD.md) を参照してください。

共通アプリ [evv-app-blink](https://github.com/ThousandsOfTies/evv-app-blink)、基板 [evv-board-orangepi-zero3w](https://github.com/ThousandsOfTies/evv-board-orangepi-zero3w)、Web Bridge [evv-tools](https://github.com/ThousandsOfTies/evv-tools) をそれぞれ `repos/app`、`repos/board`、`repos/tools` に固定しています。[EvvBlink-RPI5](https://github.com/ThousandsOfTies/EvvBlink-RPI5) と同じ Linux GPIO v2 の構成です。

## ビルド

Linux または WSL で Python 3.11 以上、[EmbeddedWorkbench](https://github.com/ThousandsOfTies/EmbeddedWorkbench)、aarch64-linux-gnu-g++ と静的リンク用ライブラリを用意します。

```sh
git clone --recurse-submodules https://github.com/ThousandsOfTies/EvvBlink-OrangePiZero3W.git
cd EvvBlink-OrangePiZero3W
evv product validate
evv sim list
evv product build
evv sim build
(cd .evv && sha256sum -c SHA256SUMS)
```

`evv product build` で静的リンクした ARM64 ELF `.evv/blink` を生成します。`evv sim build` はその ELF の形式と SHA-256 を照合します。実機用の成果物を再コンパイルせずに使います。

## 仮想GPIO

ARM64 Linux の専用環境で aiohttp、gpio-sim、マウント済みの configfs を用意し、仮想GPIOを作成できる権限で実行します。他のEVV仮想デバイスとの同時起動はできません。

```sh
evv sim start
evv sim status
evv sim test
evv sim logs
evv sim stop
```

起動中は [WebPanel](http://127.0.0.1:8803/) のボタンで操作できます。テストはLED反転回数と長押し動作を調べます。

## 実機での確認（未検証）

電源を切り、40ピンヘッダーの**物理番号**で接続します。ボタンは29番とGNDの間、LEDは31番から330 Ωの抵抗を経てアノードへ、カソードはGNDへ接続します。GNDには30番を使えます。ボタンは内部プルアップを使います。配線表は `hardware/connections.csv` です。

Allwinner A733 搭載機用です。Zero 3（H618）用ではありません。既定は `/dev/gpiochip0`。ボタンはPE12、LEDはPE13。資料上の140・141は仮想GPIOの番号です。実機ではLinuxのライン名からオフセットを解決し、両方が一意に見つからなければ出力を開始しません。

`gpiodetect` と `gpioinfo` で対象端子が空いていることとチップを確認します。Linux GPIO v2、内部プルアップ対応とデバイスへのアクセス権が必要です。`.evv/blink` と `.evv/SHA256SUMS` を同じディレクトリへ転送し、そこで `sha256sum -c SHA256SUMS` 後に `./blink` を実行します。チップ番号が異なる場合は `./blink --gpiochip /dev/gpiochipN` の N を置き換えます。
