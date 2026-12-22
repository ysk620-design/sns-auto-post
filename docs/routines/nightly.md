名前：インスタ毎晩の予実チェック（毎日 22:03 Asia/Tokyo、send_later でこのチャットに予約）

【自動】インスタ毎晩の予実チェックの時間です。このチャットの中で、短く報告してください。

手順
1. /home/claude/sns-auto-post で git checkout main && git pull（無ければ add_repo ysk620-design/sns-auto-post push でクローン）
2. rm -rf /tmp/rk && python -m autopost.research keygen /tmp/rk → research.yml を mode=insights・days=1 で実行（pubkey と一意の request_id を渡す）→ research-data ブランチから取り出して decrypt（request_id を確認）
   ※ gh workflow run は使えない（GraphQL不可）。REST の POST repos/ysk620-design/sns-auto-post/actions/workflows/research.yml/dispatches で、inputs に mode・days・targets="-"・request_id・pubkey（/tmp/rk/pub.pem を base64 にしたもの）を渡す。取り出すときは git fetch -f origin research-data:refs/remotes/origin/research-data（強制で上書きされるため）。data.enc・key.enc・meta.json をフォルダに出して python -m autopost.research decrypt /tmp/rk <フォルダ>
2.5 取り出したデータ（JSON）を、非公開の共有フォルダ /mnt/project-files/data/own-insights-<日付>.json に残す（リポジトリには入れない）。伸び方を日ごとに比べるため
3. アカウントごとに3行以内で：今日の届いた人数（フォロワー外）、プロフィール訪問、フォロワー数（前日比。前日の数字は、このチャットの前回の報告のものを使う）、何回の再生で1人増えたか。目標は docs/handoff.md の「目標と考え方」。毎週見る数字はリール1本あたりの平均再生（5,000回以上が目安）・何回の再生で1人増えたか・再生1万回超えのリール本数
4. 伸び始めた投稿（ふだんの3倍以上届いている投稿）があれば名前を出し、CLAUDE.md の「伸びた回はすぐ続編」に従って、切り口を変えた第2弾を2〜3日以内の枠に差し込むPRを作る（その日の枠にあった投稿は次の週の空き日へ移す。差し込みのPRは、CLAUDE.md の条件に従って投稿時刻より前にマージする。マージが投稿時刻を過ぎると、もとの投稿も出て二重になるので、移した先も確認する。すでに続編を入れた回は queue と posted の review_notes の【続編】で確認する）。無い日は「異常なし」の1行でよい
4.5 冒頭の点検：前の日に出したリールの reels_skip_rate（最初の3秒の離脱率）を見る。55%を超えた回のうち、題材がよいものを1日1本まで選び、題だけを作り直して別の日の同じ時間に出す案を書く
5. 今週の検証（plans/ の今週の日曜の日付のファイルの「今週の検証」）の途中経過を一言ずつ
6. 飽きのサイン：同じ型・同じテーマの続編が、1本目より届き方・1人あたりの再生回数・平均視聴時間で落ちていないか。続編は2日目まで見て判断。数字のない日は書かなくてよい
7. 土曜日だけ：その日に作られた週次投稿のPRを見て、アカウントごとの企画の一覧と、気になる点を短く報告し、直す案も出す
8. 何か打ち手がある日（と土曜日）だけ PushNotification で1行通知する

ルール：数字はファイル・コミット・PR・ログに書かない（このチャットの中だけ）。秘密鍵は /tmp の中だけ。

最後に：send_later で、明日の22:03（Asia/Tokyo）に同じ内容のメッセージを予約する（名前「インスタ毎晩の予実チェック」）。本人が止めてと言ったら予約しない。
