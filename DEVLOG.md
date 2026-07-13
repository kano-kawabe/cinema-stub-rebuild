# Mission 5

## やったこと

- SQLiteから映画一覧を取得
- 一覧表示を追加

## 気づいたこと

services.pyに処理を分けたことで、
routes.pyがかなり読みやすくなった。

## 次回

編集・削除

# Mission 5

## やったこと

- SQLiteから登録済み映画を取得
- 映画一覧を画面に表示
- 鑑賞日と登録順で新しい映画を上に表示

## 設計メモ

データ取得処理をservices.pyに分け、
routes.pyは画面遷移と入力処理に集中させた。

## 次回

- 映画の編集
- 映画の削除

# Mission 6-B

## やったこと

- 発券ページとCollectionページをリンクで接続
- 映画保存後にCollectionへ自動遷移することを確認
- 2つのページを行き来できるようにした

## 次回

- 映画の編集
- 映画の削除

# Mission 6-C

## やったこと

- 映画1件分の表示をmovie_card.htmlへ分離
- collection.htmlから半券カードを読み込む構成へ変更

## 設計メモ

映画カードを部品化したことで、
今後の編集・削除ボタンや半券デザインを
1つのファイルで管理できるようにした。

## 次回

- 映画の編集
- 映画の削除

# Mission 7-C

## やったこと

- 編集フォームへ既存データを表示
- SQLiteのUPDATE処理を追加
- 編集後にCollectionへ戻る動線を実装
- 入力チェックを登録時と共通化

## 設計メモ

登録時と編集時で同じvalidate_movie_form()を使用し、
入力チェックの重複を減らした。

## 次回

- CRUD完成版の確認
- Gitタグ v0.1.0

# v0.1.0

## 完成した機能

- 映画の登録
- 映画一覧の表示
- 映画情報の編集
- 映画の削除

## 開発上の改善

- routes.pyとservices.pyの責務を分離
- 発券ページとCollectionページを分割
- 映画カードをコンポーネント化
- MissionごとにGitコミット

## Mission8: フォーム共通化

### 実施内容

- 映画登録画面と編集画面で重複していたフォームを共通化
- `app/templates/components/movie_form.html` を作成
- `issue.html` と `edit.html` から共通フォームを読み込む構成へ変更
- 登録時と編集時でボタン文言・初期値を切り替え
- 既存の登録・編集機能が正常に動作することを確認

### 改善点

- フォームの修正箇所を1か所に集約
- 重複コードを削減
- 今後の入力項目追加やUI変更を行いやすい構成に改善

## Mission9: Watch List

### 実施内容

- Watch Listページ作成
- Watch List追加・一覧表示・削除
- 「観た！」画面作成
- Watch ListからCollectionへ映画を移動
- 保存後にWatch Listから自動削除

### 改善点

- CollectionとWatch Listを分離
- 映画鑑賞までの流れを自然なUXに改善
- Service・Route・Templateの責務を維持したまま実装

Phase1：基礎機能

完了。

プロジェクト構築
SQLite設計
映画登録
一覧表示
編集
削除
発券ページとCollectionページの分離
movie_card.html コンポーネント化
Git導入
DEVLOG運用
Gitタグ v0.1.0
Phase2：アプリ機能

完了。

Mission8：フォーム共通化
movie_form.html を作成
登録・編集・Watch Listからの発券で再利用
Mission9：Watch List
追加
一覧表示
削除
「観た！」から鑑賞情報を入力
Collectionへ移動
移動後にWatch Listから削除
Mission10：Favorite
favorite カラム追加
安全なDB更新コマンド作成
Favorite切り替え
Favorite状態の表示
Mission11：軽いリファクタリング
routes.py の重複import削除
編集時の db.commit() 漏れ修正
不要な位置にあった db.commit() を整理
Mission12：検索
Collectionを映画タイトルで検索
検索語の保持
検索結果0件の表示
Phase3：UI・半券デザイン

現在ここ。

Mission13：半券レイアウトの土台

ここまで完了。

発券ページ・Collection・Watch List間のリンク追加
CollectionのHTML構造修正
検索フォームへclass追加
一覧の黒丸を削除
半券ごとの間隔調整
各映画をカード化
左側にミシン目
半券を少し傾ける
影を追加
チケット番号を右上へ
タイトルを大きく
鑑賞日・評価ラベルを削除
MEMORY ラベル追加
Seatを右下へ
操作欄を横並び
並び順を
☆ Favorite　✏ Edit　🗑 Delete
に統一

今回のコミットで、半券デザインの骨格完成という区切りでいい。

ここからのロードマップ
Mission14：半券の見た目を完成

次はここ。

評価の星を少し大きくする
星を映画館らしい落ち着いた色にする
第一候補：アンティークゴールド
候補：レンガ、エンジ
半券上部に小さな印字を追加
ADMIT ONE
CINEMA STUB
FEATURE PRESENTATION
のどれか
Favorite・Edit・Deleteの見た目を統一
半券の余白・枠・影を微調整
ホバー時に少しだけ浮かせる

このMissionでは落ち着いた映画館デザインを完成させる。盛りすぎない。

Mission15：Favorite専用デザイン
Favorite半券の縁をアンティークゴールド
Favoriteボタンもゴールド系
通常半券との差を上品に出す
星5評価だけ、控えめに輝く演出を検討
Favorite時の花びら演出は最後に追加
Mission16：Watch Listデザイン
Watch Listを半券とは別の「これから観る映画」らしい見た目にする
追加フォームを整える
削除・観た！ボタンを統一
「観た！」でポップコーン演出
空状態の文言調整
Mission17：レスポンシブ・UI仕上げ
スマホ幅確認
長い映画タイトル対応
長いMEMORY対応
ボタン折り返し対応
余白・文字サイズ調整
フォーカス表示
削除確認の検討
Phase4：TMDB連携
Mission18：TMDB基礎連携
タイトル検索
候補選択
TMDB ID保存
既存の手入力機能を壊さない設計
Mission19：映画情報追加
ポスター
公開年
ジャンル
上映時間
Mission20：ポスター込み半券調整
現在の半券デザインを崩さず配置
ポスターがない映画にも対応
API失敗時も登録可能にする

TMDBは前回壊れた原因になった部分だから、最後に小さく進める。

Phase5：公開準備
Mission21：コード整理
routes.py
services.py
テンプレート
CSS
未使用コード
命名
コメント
Mission22：README
アプリ概要
コンセプト
主な機能
技術スタック
工夫した点
苦労した点
セットアップ方法
今後の改善案
Mission23：ポートフォリオ完成
スクリーンショット
GitHub公開
バージョンタグ
DEVLOG最終整理
就活用説明文作成

## Design Note

Cinema Stub is not a movie database.

The purpose is to collect movie ticket memories.

TMDB is used only to enrich the ticket design, not to display movie information.

The ticket is the main character.

Mission16
- IssueページUIをリデザイン
- MOVIE / DATE / RATING / MEMORYへ統一
- プレースホルダー追加
- 発券ボタンを映画館カラーへ変更
- 「発券中... → 発券しました！」演出を実装
- 発券日スタンプ（日付自動表示）の土台を実装