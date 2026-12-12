# WHERE THE HEROES ARE(AIエージェント版)

ヒーロー協会のオペレーターになって、獅子の獣人ヒーロー・レグルスを任務に送り出すゲームです。AIとのチャットだけで遊びます。任務には現実の時間がかかり、帰還報告は帰還時刻に届きます。

itch.io で公開している同名のゲーム([WHERE THE HEROES ARE (preview)](https://largedogcollar.itch.io/where-the-heroes-are-preview)、成人向け)を元にした、チャット版です。

[English](#english) / [繁體中文](#繁體中文)

## 内容について

- 第1章では、レグルスが行方不明になったジムトレーナーの捜索を引き受けます。
- 登場人物は全員成人です。
- 性的な描写はありません。

## 必要なもの

自律式のAIエージェント(ファイルの読み書き、コード実行、予約実行ができるもの)で遊ぶことをおすすめします。それ以外のAIチャットでも遊べるように代わりの方法を用意していますが、動作は保証できません。

次の3つが使えると、すべての機能で遊べます。

| 機能 | 使い道 | ないとき |
| --- | --- | --- |
| コード実行(Python 3.9以上) | 成功率、乱数、時刻の計算 | プレイヤーがサイコロを振る |
| ファイルの保存(会話をまたいで残る場所) | セーブ | 毎回の返答の最後に状態が表示される |
| 予約実行 | 帰還報告を時刻どおりに届ける | 帰還時刻を過ぎたら「報告は?」と聞く |

## 始め方

1. このリポジトリをクローンするか、ZIPでダウンロードします。
2. AIにリポジトリを読める状態にして、新しいチャットで次のように送ります。

> AGENTS.md に従ってゲームマスターをしてください。プレイヤーは私です。

日本語以外の言語で送れば、物語もその言語で書かれます。ただし、ルールとシナリオは日本語で書いてあるため、訳の質はAIによって変わります。

ほかの作業をしているチャットではなく、このゲーム専用の新しいチャット(サイドチャット)で遊んでください。ほかの話題や個人設定が物語に混ざりにくくなります。

## 遊び方

- あなたはヒーロー協会の、レグルス担当のオペレーターです。レグルスと相談して任務に送り出し、派遣中は無線で話し、帰還報告を待ちます。
- レグルスはあなたを、AIに設定している呼び名で呼びます。設定がない環境では、最初に呼び名を聞かれます。
- 帰還報告は帰還時刻に自動で届く予定です。届かないときは「もう帰ってきた?」のように聞けば、その場で書かれます。
- 決まったコマンドも選択肢もありません。任務の進め方、帰ってきたあとの過ごし方、依頼人への返事を、自分の言葉で伝えてください。
- 依頼人に何を話し、何を伏せるかは、物語の結末に残ります。
- 任務の合間には、任務と関係のない雑談もできます。
- 画像を作れるAI(ChatGPT、dots、museなど)では、レグルスが「現場の写真を送るか?」と聞くことがあります。送ってほしいときだけ答えてください。
- 物語の文とゲームマスターの案内は書き分けます。行頭が「――」の斜体の段落は、ゲームマスターからの案内です。
- 第1章は任務4回、ゲーム内の時間で約4日分の長さです。時間が経つほど、行方不明の友人の状態が進みます。非番を宣言している間は、この時計が止まります。
- 現実の都合で離れるときは「しばらく非番にする」のように伝えると、友人の状態が進む時計を止められます。派遣中と休息中は使えません。何か話しかけると非番は終わります。

## AIの記録について

このゲームは、AIの長期メモリや SOUL.md など、会話をまたいでAIに残る記録へ何も書き込まない決まりです。セーブはゲーム専用の場所(`saves/`)にだけ書きます。

アプリが会話から自動で記憶する機能は、この決まりでは止められません。気になる場合は、アプリの設定でオフにしてください。

## ネタバレについて

`chapters/` にはシナリオの真相が書いてあります。遊び終わるまで開かないでください。`rules/` と `characters/` は読んでもかまいませんが、手がかりの扱いが分かってしまいます。

## テスト版です

第1章だけを遊べます。数値(成功率の補正、帰還までの時間、友人の状態が進む間隔)はすべて仮の値です。

## 要望とバグ報告

受け付けていません。Issues も閉じています。

## 権利について

ライセンスは付けていません。著作権は作者が持っています。自分で遊ぶための複製と手元での改変はかまいませんが、再配布や改変版の公開はしないでください。

## ファイル構成

```
AGENTS.md              AIが最初に読む入口
CLAUDE.md              AGENTS.md への案内
rules/gm.md            ゲームマスターのルール
rules/state.md         セーブの形式とエンジンのコマンド
characters/regulus.md  レグルスのキャラシート
characters/(ほか3人)  仲間のヒーロー(第1章には登場しない)
chapters/ch1/          第1章のシナリオ(ネタバレ)
engine/engine.py       計算・状態の書き換え・検証
engine/test_engine.py  エンジンの動作確認
templates/             セーブのひな形
saves/                 遊んでいる間のセーブ(リポジトリには含めない)
```

---

## English

WHERE THE HEROES ARE (AI agent edition) is a chat game. You play an operator at the Hero Association and send Regulus, a lion-beast hero, out on missions. Missions take real time, and his report arrives when he returns.

It is based on the game of the same name on itch.io: [WHERE THE HEROES ARE (preview)](https://largedogcollar.itch.io/where-the-heroes-are-preview) (for adults; non-Japanese languages are in preview).

### Content notes

- In Chapter 1, Regulus takes on the search for a missing gym trainer.
- All characters are adults.
- There is no sexual content.

### Recommended environment

This game is meant for autonomous AI agents that can read and write files, run code (Python 3.9+), and run scheduled tasks. Other AI chats may work through fallback rules, but they are not supported.

### How to start

1. Clone this repository or download it as a ZIP.
2. Let your AI agent read the repository, open a new chat used only for this game, and send:

> Act as the game master by following AGENTS.md. I am the player. Please write in English.

The rules and scenario are written in Japanese. The AI writes the story in your language, so translation quality depends on the AI.

### Please note

- Do not open `chapters/` before you finish playing. It contains spoilers.
- The game does not write anything to the AI's long-term memory. Turn off your app's automatic memory if you are concerned.
- This is a test version with Chapter 1 only.
- Requests and bug reports are not accepted.
- No license is granted. All rights reserved. You may copy and modify it for your own play, but please do not redistribute it or publish modified versions.

---

## 繁體中文

WHERE THE HEROES ARE（AI 代理版）是一款在聊天中遊玩的遊戲。你扮演英雄協會的接線員，派遣獅子獸人英雄雷古勒斯（Regulus）出任務。任務會花費現實時間，他回來時會送來回報。

本作改編自 itch.io 上的同名遊戲：[WHERE THE HEROES ARE (preview)](https://largedogcollar.itch.io/where-the-heroes-are-preview)（成人向；日文以外的語言為預覽版）。

### 內容說明

- 第 1 章中，雷古勒斯接下了尋找一位失蹤健身教練的委託。
- 所有角色皆為成年人。
- 沒有性描寫。

### 建議環境

本遊戲以自主式 AI 代理為前提，需能讀寫檔案、執行程式（Python 3.9 以上）與排程執行。其他 AI 聊天服務雖有替代規則，但不保證能正常運作。

### 開始方式

1. 複製（clone）本儲存庫，或下載 ZIP。
2. 讓 AI 代理讀取儲存庫，開一個只用來玩這個遊戲的新對話，傳送：

> 請依照 AGENTS.md 擔任遊戲主持人。玩家是我。請用繁體中文書寫。

規則與劇本以日文撰寫。AI 會用你的語言書寫故事，翻譯品質取決於所使用的 AI。

### 注意事項

- 玩完之前請不要打開 `chapters/`，裡面有劇透。
- 本遊戲不會在 AI 的長期記憶中寫入任何內容。若有疑慮，請關閉應用程式的自動記憶功能。
- 這是只有第 1 章的測試版。
- 不接受功能要求與錯誤回報。
- 未授予任何授權，保留所有權利。可為自己遊玩而複製、修改，但請勿再散布或公開修改版本。
