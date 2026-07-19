# 🎬 Cinema Stub

映画の思い出を、レビューではなく「半券」として集めるモバイルファーストのWebアプリです。

映画館へ行った日の記憶を、ポスター・鑑賞日・評価・短いMemoryと一緒に、1枚ずつコレクションできます。

## 🌐 Live Demo

[Cinema Stubを開く](https://cinema-stub-rebuild.onrender.com/)

> スマートフォン表示を優先して制作しています。  
> PC表示は今後改善予定です。

## 🎞 制作背景

映画を観る機会が増え、鑑賞記録を自分の好きな形で残したいと思ったことから制作を始めました。

長いレビューを書くアプリではなく、映画館でもらう半券を集めるように、その日の感情や思い出を短い言葉で残せる体験を目指しています。

就職活動の課題として作り始めたものではなく、趣味の個人制作として始め、機能やデザインを少しずつ作り込んできた作品です。

## ✨ Features

- 🎟 **Issue Ticket**  
  映画タイトル・鑑賞日・星評価・Memoryを入力して半券を発行

- 🔍 **TMDB Movie Search**  
  TMDB APIから映画候補・ポスター・公開日を取得

- 🎬 **My Collection**  
  発行した半券を横スワイプで閲覧

- ⭐ **Favorite**  
  お気に入りの半券をマークし、専用フィルターで表示

- 📝 **Edit Ticket**  
  鑑賞日・評価・Memoryなどをあとから更新

- 🍿 **Watch List**  
  これから観たい映画を登録し、鑑賞後はCollectionへ発券

- 🔎 **Search & Filter**  
  Collection内のタイトル検索・評価フィルター

- 🎉 **UI Effects**  
  発券状態の変化、Favorite演出、ポップコーン演出、通知表示

## 🎨 Design

映画館の半券や紙の質感をモチーフに、カートゥーンとリアルの中間を意識してデザインしています。

特に次の点を大切にしました。

- 映画レビューではなく「半券コレクション」として見せる
- ポスター・バーコード・切り取り線などで映画館らしさを表現
- 情報量を増やしすぎず、映画の思い出を主役にする
- CollectionとWatch Listで共通の世界観を保つ
- スマートフォンで1画面のまとまりを感じられる余白と配置
- 機能追加後も、実際の画面を確認しながら細かく改善する

## 🧰 Tech Stack

| Category | Technology |
|---|---|
| Backend | Python / Flask |
| Database | SQLite |
| Frontend | HTML / CSS / JavaScript |
| Movie Data | TMDB API |
| Production Server | Gunicorn |
| Deployment | Render |
| Version Control | Git / GitHub |

## 🧪 Demoについて

公開版は、誰でも操作を試せるポートフォリオ用デモです。

- CollectionとWatch Listには初期デモデータが入っています
- 登録・編集・削除などの操作を試せます
- 公開版のデータはほかの閲覧者と共有されます
- Renderの再起動・再デプロイなどで初期状態へ戻る場合があります
- 個人情報や公開したくない内容は入力しないでください

ローカル環境のデータと公開版のデータは分かれています。

## 🚀 Local Setup

### 1. リポジトリを取得

```powershell
git clone <repository-url>
cd cinema-stub-rebuild
```

### 2. 仮想環境を作成・有効化

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. 必要なライブラリをインストール

```powershell
pip install -r requirements.txt
```

### 4. `.env` を作成

プロジェクト直下に `.env` を作成し、次の環境変数を設定します。

```env
TMDB_TOKEN=your_tmdb_token
SECRET_KEY=your_secret_key
```

`SECRET_KEY` は次のコマンドで生成できます。

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

`.env` はGitの管理対象外です。トークンや秘密鍵をGitHubへpushしないでください。

### 5. アプリを起動

```powershell
python -m flask --app app run --debug --port 5001
```

ブラウザで次のURLを開きます。

```text
http://127.0.0.1:5001
```

## 🗺 Future Improvements

- PC表示のレスポンシブ改善
- PostgreSQLなど永続データベースへの移行
- ユーザーごとにCollectionを管理するログイン機能
- 鑑賞本数や評価の統計表示
- 映画詳細ページ
- 検索精度と候補表示の改善
- アクセシビリティの改善

## 🎥 TMDB Attribution

This product uses the TMDB API but is not endorsed or certified by TMDB.

映画情報・ポスター画像の取得に[The Movie Database (TMDB)](https://www.themoviedb.org/)を使用しています。

## License

This repository does not provide an open-source license.  
All rights reserved.