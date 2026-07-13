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