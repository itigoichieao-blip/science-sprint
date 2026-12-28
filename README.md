# Science Sprint — Web v1.0

iPad / iPhone / Mac Safari 向けの静的PWA。Xcode、サーバー、APIキー、7日ごとの署名は不要です。

## GitHub Pagesで公開する
1. ZIPを解凍。GitHubで新規リポジトリ science-sprint を作成（GitHub Freeの場合は原則Public）。
2. Add file → Upload files で、解凍フォルダ**の中身**をすべてアップロード（index.html と sw.js がリポジトリの最上位になるようにする）。Commit changes。
3. Settings → Pages → Build and deployment → Source: Deploy from a branch → main / (root) → Save。
4. Pages画面に表示されるHTTPSのURLを開く。
5. iPadのSafariで同URLを開き、オフライン準備完了の表示を待つ。共有 → ホーム画面に追加（Webアプリとして開く選択があれば有効）。
6. ホーム画面のアイコンから起動し、オンラインで初回キャッシュを確認。その後機内モードで起動、回答、完全終了・再開、履歴確認をテスト。

公式: https://docs.github.com/en/pages/getting-started-with-github-pages/creating-a-github-pages-site
https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site

## 機能
60問（旧Swift版から移行、内部DB ID/個別優先フラグ除外）、4択・カード、自信度、誤答再出題、初回と再挑戦区別、1/3/7/14日復習間隔（暫定）、弱点、タイムチャレンジ、XP、レベル、連続学習、分野別正答率、入試日、端末内自動保存、途中再開、JSONバックアップ/復元、追加問題パック、元画像を利用した疑似3Dロゴ回転、ダークモード、モーション軽減設定。
Swift版の学習履歴は移行していません。
学習データはlocalStorage。端末・Safariプロファイル・サイトURLごとに独立し、サイトデータ削除、容量不足、OSによる削除等による消失があり得ます。定期的にJSONバックアップを保管してください。別端末へは手動で移行できます。複数タブで同時に学習しないでください。

## 更新・教材追加
設定 → 問題パックJSONを追加。cards.jsonと同じ配列形式で、既存IDと重複しない新規カードのみ追加できます。各カードは id, category（物理/化学/生物/地学）, topic, prompt, answer, explanation, options（正解1つの4択）を持ちます。正答・解説の講師レビューをしてから取り込むこと。
公開教材を更新する場合は cards.json を更新し、sw.js の CACHE 名を新しいバージョンに変更して一緒にコミット。旧タブをすべて閉じて開き直すことで更新が反映されます。アプリのサイトを削除しないでください。

## 公開時の注意
GitHub Pages は公開サイトです。個人の学習ログ・バックアップ、塾の原本、正式DBのID、トークン、APIキーをアップロードしないでください。一般知識カードの独立講師レビューは未実施です。
DE-FORCE自動同期、Google認証、サーバーへの学習記録送信は実装していません。オンライン時の再接続では公開アプリ更新を確認するだけです。Apple純正ウィジェット、Dynamic Island、Handoff、Siriネイティブ連携などはPWAでは同等の実装ができないため未実装。音声/手書き/AR/実験シミュレーションも未実装。ネイティブ版の採用要件は維持。
