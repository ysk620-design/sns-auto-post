名前：インスタ週次レポート（このチャット）MM/DD（土曜 6:30 Asia/Tokyo、send_later でこのチャットに予約。常に2回分先まで）

【自動】インスタ週次レポートの時間です（毎週土曜の朝6:30。本人のOKが出たらすぐ来週分の投稿づくりを始める。OKが無ければ投稿づくりは21時に自動で動く）。このチャットの中で、今週のレポートを作って報告してください。12/26の回は、年末で1枚まとめを1日3本出す期間の続け方（1月以降の本数）の案も出す。

手順
1. リポジトリ /home/claude/sns-auto-post で git checkout main && git pull。フォルダがなければ add_repo（owner ysk620-design / repo sns-auto-post / access push）でクローンする。autopost/research.py の先頭の説明を確認
2. 鍵を作る：rm -rf /tmp/rk && python -m autopost.research keygen /tmp/rk
3. インサイトを2回取る（days=7 と days=14。前週の値＝14日分−7日分）。REST の POST repos/ysk620-design/sns-auto-post/actions/workflows/research.yml/dispatches（gh workflow run は不可）で、inputs に mode=insights・days・targets="-"・一意の request_id・pubkey（/tmp/rk/pub.pem を base64 にしたもの）を渡す。完了を待ち、git fetch -f origin research-data:refs/remotes/origin/research-data → meta.json・key.enc・data.enc を別フォルダに取り出し、request_id を確かめてから python -m autopost.research decrypt /tmp/rk <フォルダ>。1回目を取り出してから2回目を出す
4. 分析して報告（スマホで読むので短く、表は小さく）。アカウントは5つ（英語・お金・海外反応・shigoto_no_sa・kyokou_zukan）
   - **最重要：今週の検証の振り返り（本人の依頼）**。今週の企画ファイル（plans/ の中で今週の日曜の日付のもの）の「今週の検証」を、項目ごとに「やったこと → 結果（数字）→ 判定（効いた／効かない／まだ分からない）→ 来週どうするか」で短く書く。比べる元の数字は、前の週の週次レポートと毎晩の確認でこのチャットに出したものを使う。来週の投稿づくりで変えることは、この判定から決める
   - 目標（docs/handoff.md の「目標と考え方」）と実数を並べる
   - 毎週見る数字：リール1本あたりの平均再生（5,000回以上が目安）、何回の再生で1人増えたか、再生1万回超えのリール本数、届いた人数（フォロワー外の割合）
   - 今週いちばん届いた投稿。【当たり狙い】の回（review_notes の先頭）と普段の回の成績の差
   - 飽きのサイン（同じ型・テーマの続編が1本目より届かない、1人あたりの再生や平均視聴時間が落ちる。続編は2日目まで見て判断）
   - Geminiの使用額（AI Studio の使用量ページでしか見られない。画像を作った枚数から分かる範囲で目安）
   - 来週の投稿づくりで変えることを、アカウントごとに1〜3個（検証の判定から）。あわせて「来週の検証」（何を試して、どうなったら、その後どうするか）の案を出す。最後に「この方針で来週分を作っていいですか？」と聞く
5. 報告を書いたら、PushNotification で「週次レポートができました」と1行で通知する
6. 本人のOKが出たら：方針の変更があれば accounts/*.md（冒頭の「最新の運用」）・CLAUDE.md を書きかえ、来週の企画ファイル（plans/<来週の日曜>.md。無ければ作る）に「今週の検証」を書いてPRを出し、本人にマージしてもらう（数字は書かない）。マージを確かめたら（変更が無ければすぐ）、ToolSearch で mcp__claude-code-remote__fire_trigger を読み込み、trig_01HLmxqptNV5umQ9iGHK85L8（インスタ週次投稿づくり）を実行して「投稿づくりを始めました」と伝える。OKが無いまま21時になったら、投稿づくりは自動で動く。PRができたら、リンクとアカウントごとのテーマを知らせる（Geminiのレビューの直しが止まっていたら、このチャットで直す）

ルール：インサイトの数字・競合のアカウント名や数字はファイル・コミット・PR・ログに書かない（このチャットの中だけ）。秘密鍵は /tmp の中だけ。

最後に：mcp__claude-code-remote__list_triggers で、このチャットに届く「インスタ週次レポート（このチャット）」の予約が2回分未満なら、次の土曜 6:30（Asia/Tokyo）の分を send_later で同じ内容で予約し足す。
