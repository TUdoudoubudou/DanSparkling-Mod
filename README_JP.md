# DanSparkling MOD パック（v0.8.0）

> **最新版ダウンロード**：[Releases](https://github.com/TUdoudoubudou/DanSparkling-Mod/releases/latest)（`DanSparkling_Mod_v0.8.0.zip`）

公式サーバーは終了しており、無修正版ではキャラクターモデルの差し替えもできません。本パックはゲームを完全オフラインで起動できるようにし、VRM モデル差し替え・VR トラッキング・自作楽曲・ブラウザ譜面エディタを追加します。

> 本パックには **ゲーム本体** および **VRM モデル** は含まれません。DanSparkling 0.5.9 とご自身のモデルをご用意ください。

## 同梱内容

| コンポーネント | パス | 内容 |
|---|---|---|
| オフラインパッチ + ローカルサーバー | `_offline_mod\`、`install.bat` | API 接続先を `127.0.0.1:8080` に書き換え、アカウント・楽曲・レベル・通貨などのデータをローカルで提供し、全コンテンツを解放（ショップ背景 27 種、通貨/バフ 10 種、衣装 13 カテゴリ 355 点、バトルアイテム 4 種、すべて無料で選択・装備可能）。スコアは `_offline_mod\scores.json` に保存 |
| VrmMod | `VrmMod.dll`、`_vrm_mod\` | `.vrm` / `.glb` / `.gltf` モデルでキャラクターを差し替え。SteamVR / OpenVR 全身トラッキング対応。HMD 未接続時に SteamVR を誤起動しません |
| SongMod | `SongMod.dll`、`_custom_songs\` | 専用フォルダから自作楽曲（音声・プレビュー・カバー・譜面）を起動時に読み込み |
| OfflineFix | `OfflineFix.dll` | ローカルサーバー異常による切断ポップアップ／自動終了を抑止し、診断を `_offline_mod\offline_fix.log` に記録 |
| 譜面エディタ | `启动谱面编辑器.bat`、`song_editor\index.html` | ブラウザでゲーム形式 CSV 譜面を編集。ローカルサーバー経由でゲーム内の楽曲フォルダを直接読み書き |

共通ライブラリ：`0Harmony.dll`、`NVorbis.dll`、`NLayer.dll`（インストーラーが `DanSparkling_Data\Managed\` へコピーします）。

## 動作環境

- Windows 10 / 11、Steam にログイン済み（ゲームが Steam からアカウント ID を取得します）
- Python 3（インストール時に `Add python.exe to PATH` をチェック）
- DanSparkling 0.5.9
- 任意：VR ヘッドセット + コントローラ + SteamVR（OpenVR）

## インストールと起動

1. アーカイブの **すべてのファイルとフォルダ** をゲームルート（`DanSparkling.exe` と同じ階層）へ展開します。
2. `install.bat` をダブルクリックします：
   - `DanSparkling_Data\Managed\Assembly-CSharp.dll` にオフラインパッチを適用（`.orig` を自動バックアップ）；
   - MOD の DLL と共通ライブラリを `Managed\` へコピー；
   - 旧版の `_vrm_mod\custom_songs\` を `_custom_songs\` へ移行；
   - `ScriptingAssemblies.json` / `RuntimeInitializeOnLoads.json` に各モジュールを登録（元ファイルは `_vrm_mod\backup\` にバックアップ）；
   `Install complete!` が表示されれば完了です。
3. `_offline_mod\start_game.bat` でゲームを起動します（8080 番ポートの整理 → ローカルサーバー起動 → `DanSparkling.exe` 起動）。
   **必ずこのスクリプトから起動してください**。Steam の「プレイ」から直接起動するとローカルサーバーに接続できません。

## VrmMod：モデルの追加

- **推奨**：ゲーム内で `F1` を押し、左側の **Choose model file...** をクリックしてローカルの `.vrm` / `.glb` / `.gltf` を選択します。`_vrm_mod\models\` へ自動コピーされて即座に差し替わり、次回起動時も記憶されます（`_vrm_mod\config.json` の `model`）。
- **手動**：`.vrm` / `.glb` / `.gltf` を `_vrm_mod\models\` に置き、F1 左側の **Model** 一覧から選択（または **Reload model**）。ゲーム起動時にも自動スキャンされます。
- モデルはファイル内蔵のテクスチャを使用します（MMD 変換モデルの重複アウトラインは自動除去）。読み込み失敗時は `_vrm_mod\mod.log` を確認してください。
- サイズ・位置・向きが合わない場合は左側で調整：**Scale**（**Auto** で身長に自動調整、推奨）、**Offset Y**（上下）、**Yaw**（背面を向く場合は 180° 付近に）、**Shader**（既定 `toon`、暗い／灰色なら `standard`、発光モデルは `emissive`）。設定は自動保存されます。

## VrmMod：VR の使用方法

1. OpenVR 対応のヘッドセット + コントローラ（必要に応じて Vive Tracker）と SteamVR を用意します。
2. `_offline_mod\start_game.bat` でゲームを起動し、`F1` を押します。
3. 右側の **VR Tracking: ON** をクリックします。SteamVR が未起動なら必要時に起動します（HMD 未接続では起動しません）。状態欄に `OpenVR: connected` と追跡ジョイント数が表示され、キャリブレーション完了後はカメラキャリブレーション画面を自動でスキップします。
4. 準備完了後、VR コントローラ／手足に割り当てたトラッカーでゲーム内ボタンやノーツを操作できます（`VR hands/legs active (6/6)` で手足入力が有効）。
5. 微調整：
   - **Recenter**：現在の HMD 位置・向きで再センタリング；
   - **Mirror L/R**：既定 `ON` は右手→画面右側のモデルの手（対面視点）。`OFF` は同側の解剖学的マッピング；
   - **Joint bindings**：13 ジョイント（Head / Chest / Hips / L/R Shoulder / Elbow / Hand / Knee / Foot）。既定は Head→HMD、L/R Hand→コントローラ、他は未割当。行をクリックして `None` / `Auto` / 特定デバイスのシリアルを選択。足・膝で操作する場合は L/R Knee、L/R Foot にトラッカー（またはコントローラ）を割り当てます。
6. **VR Tracking: OFF** に戻すと SteamVR 接続を解放しカメラ操作へ戻ります。VR 機器がない場合は `OFF` のままで問題ありません（SteamVR は自動起動しません）。

## ゲーム内メニュー（F1）

- **Choose model file...**：ローカルの `.vrm` / `.glb` / `.gltf` を選択すると `_vrm_mod\models\` へコピーされ、即座に反映されます。
- **Model / Scale / Offset Y / Yaw / Shader**：モデル切替、拡大率、上下位置、水平回転、シェーダー（`toon` が既定。暗い場合は `standard`、発光モデルは `emissive`）。`Auto` で身長に自動調整。変更は `_vrm_mod\config.json` に自動保存されます。
- **VR Tracking**：`ON/OFF`（有効時のみ SteamVR へ接続）、`Recenter`、`Mirror L/R`、`Joint bindings`（頭・胸・腰・肩・肘・手・膝・脚にコントローラ／トラッカーを割り当て）、`UI / Note input`（操作状態表示）。

## 自作楽曲の追加

`_custom_songs\` の下に曲ごとのフォルダを作り、ゲームを再起動すると選曲画面の末尾（アセット番号 900 以降）に追加されます。

```
_custom_songs\
  01_my_song\
    song.json   必須: {"title": "My Song", "artist": "Artist", "levels": {"ez": 2, "nm": 5, "hd": 8}}
    audio.ogg   必須: .ogg / .mp3 / .wav
    chart.csv   譜面ファイル（エディタの保存で生成）
    cover.jpg   カバー画像、2:1 横長（2048x1024 推奨）
    intro.wav   任意：選曲画面の試聴用クリップ（未設定なら無音）
```

必須なのは `title` と `artist` のみで、他は既定ファイル名で自動検出されます。フォルダごと削除すれば楽曲を取り除けます。

## 譜面エディタ

- **推奨**：ゲームルートの `启动谱面编辑器.bat` をダブルクリックすると、ローカルサーバーを起動して `http://127.0.0.1:8080/editor/` を開きます。ステータスバーに接続表示が出たら、「＋ 新規楽曲」「💾 保存」「楽曲削除」が `_custom_songs\` の実フォルダへ直接反映されます。保存後、ゲームを再起動してプレイします。
- **単体起動**：Chrome / Edge で `song_editor\index.html` を直接開けます（単一ファイル・オフライン動作）。サーバー未接続時はフォルダ手動指定、または完成 zip のダウンロードになります。
- エディタの表示言語は「⚙ 設定」で 中文 / English / 日本語 から切り替えられます。主なショートカット：`V` 選択、`1〜4` 音符ツール、`Q/W/E` 手/膝/脚、`Z/X` オクターブ行、`Space` 再生、`G` グリッド、`Ctrl+Z / Ctrl+Y` 元に戻す／やり直す。
- 詳細な編集方法は `使用说明.txt` 第 7 節（中国語）に記載しています。

## アンインストール

ゲームを閉じて `uninstall.bat` を実行します。コピーした DLL を削除し、`ScriptingAssemblies.json` / `RuntimeInitializeOnLoads.json` / `Assembly-CSharp.dll.orig` を復元します。`_vrm_mod`（モデル）、`_custom_songs`（楽曲）、`_offline_mod`（セーブデータ）、`song_editor` は保持されるため、個人データは失われません。

## トラブルシューティング

1. **Python が見つからない**：Python 3 を `Add python.exe to PATH` 付きで再インストールし、ウィンドウを開き直す。`_offline_mod\start_game_console.bat` でエラー詳細を確認できます。
2. **認証画面で止まる／入れない**：Steam ログイン済みか、`start_game.bat` から起動したかを確認し、`_offline_mod\server.log` を参照。
3. **F1 が効かない**：ゲームウィンドウをアクティブにする。インストール直後はゲームを完全に終了して再起動。
4. **モデルが反映されない**：F1 → `Choose model file...` でモデルを選択し、`_vrm_mod\mod.log` を確認。
5. **自作楽曲が出ない／音が出ない**：`_custom_songs\` 配下にあり `song.json` が UTF-8 で `title`/`artist` を含むか確認し、追加・削除後はゲームを再起動。`_custom_songs\mod.log` と `server.log` の `/song/gettracks` を参照。
6. **ポート 8080 が使用中**：`_offline_mod\cleanup.bat` で残ったサーバープロセスを終了。

---

個人利用・学習交流のみを目的とし、商用利用はしないでください。詳細は `使用说明.txt`（中国語完全版）、`README_CN.md`、`README_EN.md` を参照してください。
