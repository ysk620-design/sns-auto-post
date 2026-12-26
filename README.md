# sns-auto-post

Instagramの自動投稿の仕組みです。

```
毎週（Claudeのルーティン）
  来週分の投稿データを作って、プルリクエストを出す
        ↓
GitHub Actions「スライド画像を作る」
  スライド画像を自動で作ってプルリクエストに追加
        ↓
本人がスマホで確認して「マージ」  ← ここだけ人の作業
        ↓
GitHub Actions「Instagramに投稿」（毎時チェック）
  各アカウントの投稿時間になったら、その日の分を投稿
  （カルーセル＋同じ画像から作った無音リール。リールはリールタブだけに表示）
```

## 最初にやること：トークンの登録

アカウントごとに、Instagramに投稿するための鍵（アクセストークン）をGitHubに登録します。

1. [Meta for Developers](https://developers.facebook.com/apps/) でアプリ「SNS Auto Post」を開く
2. ユースケース →「Instagramでメッセージとコンテンツを管理」→「カスタマイズ」→「API setup with Unified login」
3. 「2. アクセストークンを生成する」で、アカウントの横の「トークンを生成」を押し、表示されたトークンをコピー
4. このリポジトリの Settings → Secrets and variables → Actions →「New repository secret」
5. Name と Secret を入れて「Add secret」

| アカウント | Name |
|---|---|
| @eigo_1phrase | `IG_TOKEN_EIGO_1PHRASE` |
| @gensen_otoku | `IG_TOKEN_GENSEN_OTOKU` |
| @iikae_ikuji | `IG_TOKEN_IIKAE_IKUJI` |
| @snack_kabuko（準備中） | `IG_TOKEN_SNACK_KABUKO` |
| @risei_test | `IG_TOKEN_RISEI_TEST` |

トークンはパスワードと同じです。ここ以外（チャットやファイル）には貼らないでください。

## 接続の確認

Actions →「接続テスト」→「Run workflow」。投稿はせずに、トークンでつながるか・投稿と分析の権限があるか・過去の投稿一覧を確認します。

## 投稿のテスト

Actions →「Instagramに投稿」→「Run workflow」

- mode `dry-run`：投稿せず、次に投稿される内容をログに表示するだけ
- mode `now`：時間に関係なく、キューの一番古い投稿を今すぐ投稿
- mode `auto`：定時と同じ判定（投稿時間なら投稿）。ふだんは見張りジョブ（下）が使う

## 見張りジョブ（投稿の見張り）

GitHub の定時実行は混んでいると何時間も飛ぶので、「投稿の見張り」（`.github/workflows/watch.yml`）が1つのジョブで5時間半動き続け、15分おきに投稿するものがあるか確かめて「Instagramに投稿」を起動します。終わる前に自分をもう一度起動するので途切れません（止まっても2時間おきの定時実行でまた始まります）。止めたいときは Actions →「投稿の見張り」→「…」→「Disable workflow」。

## 毎週の確認

1. Claudeから「週次投稿」のプルリクエストが届く（スマホのGitHubアプリでOK）
2. 自動で貼られるコメント「📱 投稿プレビュー」で、全投稿のスライド一覧・キャプション・確認してほしい点を見る
3. 直したいところがあれば、プルリクエストにコメントするか、post.json を直接編集する（画像は自動で作り直される）
4. よければ「Merge pull request」を押す。マージした投稿だけが投稿の予定に入ります

## よくある変更

- **投稿時間**：`accounts/<アカウント>.json` の `post_hour_jst`（日本時間の時。7なら7時台に投稿）
- **一時停止**：同じファイルの `enabled` を `false` にする
- **リール**：同じファイルの `reel.enabled`（自動投稿するか）、`reel.subtitle`（上部タイトルの下の一文）、`reel.share_to_feed`（`true` にするとグリッドにも表示）
- **リールの投稿日時**：同じファイルの `reel.delay_days`（カルーセルの何日後か。1なら翌日）と `reel.post_hour_jst`（日本時間の時。12なら12時台）。どちらも消すと、カルーセルのすぐ後に続けて投稿する
- **色**：同じファイルの `theme`
- **投稿方針**：`accounts/<アカウント>.md`
- **アカウントの追加**：`accounts/` に設定ファイルと方針を足し、`.github/workflows/publish.yml` の env にトークンの行を足す

## スライドの種類

| layout | 用途 | 主な項目 |
|---|---|---|
| cover | 表紙 | kicker / top / ng / bottom / big / sub / badge / foot |
| callout | よくある間違い・ポイント | label / title / body / note / style（ng か ok） |
| cards | フレーズや項目のカード（1〜3個） | title / cards / note |
| points | 箇条書き（1〜6個） | title / points / note / numbered |
| table | まとめ早見表（1〜6行） | title / rows |
| quiz | 復習クイズ＋フォローの呼びかけ | question / answer / cta |
| cta | コメント募集などの締め | title / body / cta |

見本：[examples/eigo_1phrase](examples/eigo_1phrase)、[examples/gensen_otoku](examples/gensen_otoku)

## 海外反応アカウント（ストーリー形式）

@kaigai_hokkori は、話のデータ（場面4つ・海外の声・数字）から、アメコミ風のカルーセルと読み上げ付きのリールを作ります（`autopost/story/`）。

- 読み上げは VOICEVOX（声：冥鳴ひまり）。リールの最後の画面とキャプションに、クレジット「VOICEVOX:冥鳴ひまり」が自動で入ります
- プルリクエストのプレビューに「読み上げ付きリールを再生する」のリンクが出るので、読み方を確認できます
- トークンはほかのアカウントと同じもの（`IG_TOKEN_EIGO_1PHRASE`）を使います

立ち上げのときなどに1日2本にしたいときは、`accounts/<アカウント>.json` に `"boost": {"until": "最終日", "post_hours_jst": [7, 20], "reel_hours_jst": [12, 18]}` を書きます。

## 注意

- このリポジトリは公開されています。投稿前の画像や文章も誰でも見られます。トークンは Secrets に保存されるので見えません
- 投稿は1アカウント1日1回まで。投稿済みのものは `posted/` に移り、`published.json` に投稿のURLが残ります

## 手元で動かす（開発用）

```
pip install -r requirements.txt
python -m autopost.validate --examples
python -m autopost.render examples --all
python -m unittest discover -s tests -t .
```
