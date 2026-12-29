# EvvBlink-OrangePiZero3W のビルドと検証

[EvvKoyori-M5StickS3](../EvvKoyori-M5StickS3/BUILD.md) と同じ構成・ライフサイクルフック（`product.json`・`build.py`・`simulate.py`・`simulation/server.py`）へ統一しました。

## 構成

| 場所 | 用途 |
| --- | --- |
| [product.json](product.json) | `id: blink-orangepi-zero3w`、`build_profiles: {target: linux-arm64, simulation: linux-arm64}`、`build_runtime: wslc` |
| [build.py](build.py) | `validate` / `prepare` / `build`（静的リンク ARM64 ELF）/ `simulation`（`verify` と同義） |
| [simulate.py](simulate.py) | `start` / `run` / `status` / `test` / `stop` / `logs`（既定ポート `8803`） |
| [simulation/server.py](simulation/server.py) | `local_devices`（`gpio-sim`）+ Web Bridge + `.evv/blink` の起動ラッパー |
| `repos/tools/` | EVV/2 共通ツール（`simulation/`・`renode/`・`wslc/`）をローカル同期 |

## コマンド

```sh
evv product validate
evv product build
evv sim build
evv sim start    # Linux / WSL root
evv sim status
evv sim test
evv sim logs
evv sim stop
```

Windows ARM64 PowerShell では OpenVMM バックエンドも利用できます（現行の OK 条件は WSL `local` と OpenVMM の両方で合格）。

```powershell
evv sim build --simulator openvmm
evv sim start --simulator openvmm
evv sim status --simulator openvmm
evv sim test --simulator openvmm
evv sim logs --simulator openvmm
evv sim stop --simulator openvmm
```

## 検証範囲（バイナリ透過性）

- 実機向けの静的リンク ARM64 ELF（`.evv/blink`）と `SHA256SUMS` をシミュレーションでも再コンパイルせずに共用します。
- 仮想 GPIO の作成には `gpio-sim` と configfs が有効な ARM64 Linux / WSL root 環境が必要です。
