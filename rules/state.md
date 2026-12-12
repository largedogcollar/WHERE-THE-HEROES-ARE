# 2. 状態ファイルとエンジン

## 2-1. 保存場所

`$GAME_DIR` の決め方は `AGENTS.md`「ゲームの場所」にあります。

- 状態ファイル: `$GAME_DIR/saves/state-ch1.json`
- 1つ前の状態の控え: `$GAME_DIR/saves/state-ch1.prev.json`
- エンジン(計算と検証): `$GAME_DIR/engine/engine.py`(2-4)
- 状態ファイルのひな形: `$GAME_DIR/templates/state-ch1.json`
- `saves/` はリポジトリに含めません(`.gitignore`)。長期メモリや SOUL.md は保存先に使いません。

## 2-2. ひな形

`templates/state-ch1.json` と同じ中身です。

```json
{
  "chapter": 1,
  "timezone": "Asia/Tokyo",
  "operator_name": null,
  "accepted_at": null,
  "regulus": {
    "belief": 60,
    "stamina": 100,
    "latex_stage": 0,
    "abilities": { "power": 4, "speed": 3, "sense": 2, "grit": 4 }
  },
  "hayate_stage": 1,
  "missions": { "1": "pending", "2": "pending", "3": "pending", "4": "pending" },
  "clues": { "1": false, "2": false, "3": false, "4": false, "5": false },
  "rests_taken": 0,
  "resting_until": null,
  "off_duty_since": null,
  "off_duty_total_hours": 0,
  "final_words_tone": null,
  "belief_orders": [],
  "after_pending": false,
  "minase_pending": false,
  "minase": { "伝える": 0, "伏せる": 0, "問う": 0 },
  "called": [],
  "last_mission": null,
  "risky_sends": 0,
  "current_dispatch": null,
  "log": [],
  "ending": null
}
```

派遣中の `current_dispatch` は次の形にします。

```json
{
  "mission": 2,
  "guideline": "慎重",
  "route": "通常",
  "rate": 65,
  "breakdown": ["基準60", "得意分野+10", "指針が合っている+5", "疲れ-10"],
  "rolls": { "check": 41, "event_a": 3, "event_b": 6, "clue_pick": 1 },
  "events": [3, 6],
  "grade": "成功",
  "departed_at": "2026-12-12T21:10:00+09:00",
  "return_at": "2026-12-13T05:10:00+09:00",
  "radio_used": 0,
  "radio_limit": 3,
  "photo_offered": false,
  "trigger_id": null,
  "report_status": "none",
  "report_started_at": null,
  "note": null,
  "applied": false
}
```

### 項目の意味

- **operator_name:** レグルスがプレイヤーを呼ぶ名前。予約実行の回は個人設定を見られないことがあるので、ここに書いておきます。
- **missions:** `pending`(未着手)、`success`、`failed`、`partial`(任務1で手がかりを片方だけ得た)、`skipped`(任務3を別の経路で飛ばした)のどれか。
- **route:** 第1章「別の経路」の表で決まった経路。当てはまらなければ「通常」。出発時に決めて変えません。
- **grade:** `大成功` `成功` `失敗` `大失敗` のどれか。
- **events:** 出来事表(1-5)の目。1つ目が前半の出来事A、2つ目が後半の出来事B。`depart` が書きます。
- **photo_offered:** その任務で写真を送るか聞いたら true。1回の任務で1回まで(1-15)。
- **resting_until:** 休息中なら終わる時刻。過ぎたら null に戻し、休息の効果を反映します。
- **off_duty_since / off_duty_total_hours:** 非番の開始時刻と、章全体の非番の合計時間(1-16)。
- **final_words_tone:** 結末Aの最後の無線で選んだ言葉の向き(1-17)。
- **belief_orders:** 信念を下げた指示の記録。1件を `{"mission": 2, "words": "プレイヤーの言葉(40字以内)", "delta": -5, "quoted": false}` の形で足します。引用したら `quoted` を true にします(1-12)。
- **after_pending / minase_pending:** 帰還後の行動と依頼人への返事を、まだ受け付けているか。
- **minase:** 依頼人への返し方ごとの回数。
- **called:** 名前を呼び返した記録(`名前:任務番号`)。
- **last_mission:** 最後に報告を終えた任務。
- **risky_sends:** 成功率50%未満で送り出した回数。
- **note:** 出発時のプレイヤーの作戦(80字以内)。
- **report_status / report_started_at / applied:** 帰還報告の処理の進み具合(1-7「処理の順番」)。`report_status` は `none` `writing` `posting` `done` のどれか。
- **summary:** `apply` が書く、帰還報告の根拠のまとめ。
- **log:** 終わった派遣と、帰還後の行動・休息・無線での信念の増減を1行ずつ足します。

## 2-3. 読み書きの手順

- **毎回の返答:** 1-0 の順番(読む→計算する→書き戻す→確かめる→書く)に従います。
- **書き方:** ふだんはエンジンのコマンドで書きます(控えと検証もエンジンが行います)。手で直すときは、先に `state-ch1.prev.json` へ写し、直したあと `check` を実行します。
- **見せない:** 状態ファイルの中身は、プレイヤーに頼まれたとき以外は会話に貼りません。
- **やり直し:** プレイヤーが「最初からやり直す」と言ったら、ひな形で作り直します。

## 2-4. エンジン(計算・状態遷移・検証)

数値の計算と状態の書き換えを、AIではなくコードが行います。AIはエンジンの出力を読んで、物語と台詞にします。コードは `engine/engine.py` にあります。`python3 $GAME_DIR/engine/engine.py $GAME_DIR/saves/state-ch1.json コマンド` の形で使います。出力は1行のJSONです。

| コマンド | すること |
| --- | --- |
| `init 呼び名` | 状態ファイルを作り、依頼を受けた時刻を記録する |
| `status` | 今の様子(ハヤテの段階、信念の帯、派遣の前半・後半、無線の残り、検証)を出す。派遣中でなく、ハヤテが段階4に届いていたら結末Bを確定して `ENDING_B` を返す |
| `rate 任務 指針` | 成功率と内訳を出す。変えない |
| `depart 任務 指針 [--note "作戦"]` | 乱数を振り、判定・経路・帰還時刻を決めて派遣を始める |
| `after 行動` | 帰還後の行動を1回だけ反映する(1-8)。`[--order "言葉"]` で指示を記録する |
| `minase 返し方` | 依頼人への返事を1回記録する(伝える/伏せる/問う) |
| `callname 名前` | 名前を呼び返す(ハヤテ/目録)。信念+3、1人につき1任務1回 |
| `report begin` / `report posting` / `report finish` | 帰還報告の着手・投稿直前・完了を記録する(1-7)。`posting` は `apply` のあと、`finish` は `posting` のあとでないと `STOP` |
| `radio` | 派遣中の無線を1回数える。3回を超える、派遣中でない、帰還時刻を過ぎたときは `BLOCKED` |
| `apply` | 帰還報告の数値(手がかり、信念、体力、任務の状態、ハヤテの段階、結末)を1回だけ反映する |
| `adjust belief 増減 理由 [--order "言葉"]`(体力は `adjust stamina`) | 帰還後の行動や無線の指示による増減を反映する |
| `rest start` / `rest end` | 休息を始める/終わりを過ぎてから効果を反映する |
| `offduty start` / `offduty end` | 非番を始める/終える |
| `check` | 検証だけを行う |

- 書き換えるコマンドは、書く前に `state-ch1.prev.json` へ控えを写し、書いたあとに検証します。検証は、値の範囲(自動で直す)、項目の有無と形(任務1〜4、手がかり1〜5、能力、日時、派遣中の判定と経路)、任務の順番、手がかりと任務の対応、結末と任務4、報告の状態の組み合わせ、派遣・休息・非番の重なり、時刻の前後を見ます。直せない矛盾は `STOP` です。
- 数値(基準成功率、補正、増減、帰還までの時間)はテスト用の仮の値です。変えるときは、エンジンの冒頭の表と、`rules/gm.md` と `chapters/ch1/scenario.md` の表を両方直し、`engine/test_engine.py` を通します。

コード実行が使えない環境では、同じ表を使って手で計算し、検証の項目を目で確かめます。矛盾があれば物語を書かずに案内の段落でプレイヤーに伝えます。
