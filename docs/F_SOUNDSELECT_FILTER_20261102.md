# MUSIC56_TRIAL02：変換済み曲のみをサウンドテストに表示

[Drive配布フォルダー](https://drive.google.com/drive/folders/1ZA8z9tUVSR6cqyhgji82cVMo7lc3ONMT)／[識別情報](../manifests/music56-trial02-drive.json)。4分割ZIPを同じ場所へ保存し、.001から展開する。通常DuckStation、8MiB RAM、CPU100%。旧ステートを使わず通常起動する。

本人の指示により、未変換曲はサウンドテストへ表示しない。MUSIC56_TRIAL01を基に、元の53項目と追加No.54・55を維持し、旧No.59（武器演出用SS61）を新No.56へ移した。新No.56の曲名欄は従来どおり067。旧No.56〜58・60は一覧から外す。No.60のSS側音源は引き続き調査対象で、変換できた後に追加する。

これはサウンドテストの選択表の変更であり、ゲーム本編が必要とする元のBGM経路、原版音源、効果音やボイスの処理を削除する変更ではない。全曲置換による再生処理の軽量化を測定したものではない。

変更はresident内の選択表4 byteだけ。loaderのCRC契約と起動用プログラムを再生成し、ディスクの3セクタに反映する。基準媒体・曲素材・配置・hookの照合、全セクタの再読出しとCDセクタ検証を行う。入力CHDから原版の生成rawを復元して再現可能。

通常起動後、No.56「067」を再生してSS record61、fault0、演奏待ち0、native hook58とcode範囲の一致を確認した。次送りでNo.56のままになり、No.57以降へ進まない。前送りではNo.55「044」へ戻ることを画面で確認した。[有限検証記録](../manifests/music56-trial02-runtime.json)。CHD内部検証、展開rawのSHA256一致、4分割ZIPからのCHD展開一致を確認。全場面・Androidでの受入を示すものではない。

```sh
python tools/filter_f_soundselect_music56.py --workspace "$RESTORED" \
  --baseline "$MUSIC56_PRIVATE_MEDIA" \
  --music-build "$RESTORED/srwf-recovery/private/rebuild-stage24-core01/build.json" \
  --out "$FRESH_PRIVATE/media"
```

`MUSIC56_PRIVATE_MEDIA`には、元MUSIC56_TRIAL01のCHDから抽出したbin/cueと、同じ版のFCORE.bound.BIN・build.jsonを配置する。元raw SHA256は `d791a3c194ffde788a860f91b081ec3ff351f45064c6f84a12d40f8f7723f485`。生成媒体・原本・ステートは非公開。
