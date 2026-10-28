# 原本からローカル生成する適用ツール

配布するのは自作ソース・設定・この説明のみです。原本、音源、変換済み楽譜・音色、ゲーム実行ファイル、BIOSは含みません。バイナリ差分を結合する方式ではなく、利用者が所有するPS/SS両原本から必要部分を生成する方式です。元ファイルは変更しません。

## 現時点の対応範囲

`profiles/local-build.json` はPS版F（SLPS-01727）とSS版F Rev B (21M)の一致確認済みrevision用です。32番という表示番号ではなく、聴取確認済みSS archive record31「正調 ミオのじょんがら節」を、試験対象PS cue14へ適用します。v007の同値ADSR再書込抑制を含み、v006を上書きしません。生成物の実機相当試験は別の確認です。

最終目標である全楽曲へ向けて、同じ原本入力・抽出・変換・ドライバ生成・媒体適用の入口を再利用します。ただし現バックエンドはこの代表曲用の容量・テーブル・同定制約があります。設定の曲番号だけを書換えて全曲へ適用することはできません。追加曲は同定、制御命令、音色容量、同時発音、曲遷移を検証したプロファイルとバックエンド更新で追加します。未対応profileは停止します。

## 準備

- Linux相当環境、Python 3.11以降、NumPy、Zig **0.16.0**、GNU `nm`。
- CHDを入力または出力する場合は利用者が導入済みの`chdman`。
- 自動ダウンロード・インストール・ネットワークアクセスは行いません。
- 約4GB以上の空き作業領域を推奨（入力原本の保管分は別）。既存フォルダを作業先に指定すると停止します。
- 入力：`Super Robot Taisen F (JP).chd` と `Super Robot Taisen F (Japan) (Rev B) (21M).chd`、またはそれぞれの単一raw2352 BIN。ファイル名ではなくSHA256と抽出ファイルのSHA256で照合します。別revisionは非対応です。

## 実行例

ZIPを展開し、そのディレクトリで実行します。パスは実際の場所へ置換してください。

```bash
python tools/apply_local_music.py \
  --ps '/path/to/PS-F.chd' --ss '/path/to/SS-F.chd' \
  --zig '/path/to/zig' --chdman '/path/to/chdman' \
  --work '/path/to/NEW-srwf-build' --check-only

python tools/apply_local_music.py \
  --ps '/path/to/PS-F.chd' --ss '/path/to/SS-F.chd' \
  --zig '/path/to/zig' --chdman '/path/to/chdman' \
  --work '/path/to/NEW-srwf-build' --chd
```

BIN入力でBIN/CUE出力なら`--chdman`と`--chd`は不要です。出力は作業先の`srwf-work/private/output/`です。`SRW_F_LOCAL.bin/.cue`、指定時は`.chd`、照合結果`receipt.json`を生成します。最終raw媒体全体の期待SHA256が一致しなければ成功扱いしません。途中で止まった作業先へ再実行せず、原因確認後に別の新規作業先を使用してください。原本を上書きするオプションはありません。

## Android / Colab

Android上でコンパイラを直接動かす必要はありません。既存のColab運用へ上記コマンドを置き、本人のDriveをマウントした後、原本パスと新規作業先を指定する構成が可能です。ただしこの配布物はColabを起動・認証せず、コンパイラ等を勝手に導入しません。Colabの環境準備と認証は別工程であり、`notebooks/SRWF_local_build.ipynb` はコードを内包した単独ノートブックです。AndroidからColabへアップロードし、Drive接続後、確認済みのProjects/romhack-srwf-rebuild/game-images内原本を直接指定して生成します（選択UIなし）。ローカルでは原本CHD2本からCHD出力まで再生成・検証済みですが、ユーザーがAndroid Colabでの出力成功を報告しました（Slack1793189977.153839）。本人の生成媒体は独立再取得しておらず、v007音質・戦闘再確認はまだ未実施です。必要なプログラムが揃っていなければ書込み前に停止します。

## 起動・制約

DuckStationのゲーム個別設定で8MiB RAMを有効にし、生成媒体をコールドブートしてください。識別子はSRWFMODEXE。旧ステートのロードでは古いコードが復元されるため生成版の検証になりません。ネイティブSPUの容量は増えません。残響はPS側既存設定への送りであり、SS DSPの完全再現ではありません。原本や生成媒体をこのソースZIP・repoへ追加しないでください。

