# 掃除当番ルーレットアプリ 設計書

## 1. システム構成

```
ブラウザ (Jinja2 + Tailwind CSS + vanilla JS)
    ↕ HTTP
FastAPI (Python)
    ↕
SQLite (data/cleaning.db)
```

シンプルなモノリス構成。FastAPIがHTMLテンプレート配信とAPIの両方を担う。

---

## 2. ディレクトリ構成

```
├── CLAUDE.md
├── pyproject.toml
├── data/
│   └── cleaning.db          # SQLiteデータベース（自動生成）
├── docs/
│   ├── requirements.md
│   └── architecture.md
├── src/
│   ├── main.py              # FastAPIアプリ、起動・ミドルウェア設定
│   ├── db.py                # DB接続管理、テーブル初期化
│   ├── models.py            # Pydanticモデル（リクエスト/レスポンス）
│   ├── routers/
│   │   ├── pages.py         # HTMLページ配信（GET /、GET /members 等）
│   │   ├── members.py       # メンバーCRUD API
│   │   ├── tasks.py         # タスクCRUD API
│   │   ├── roulette.py      # ルーレット実行API
│   │   └── history.py       # 履歴API
│   ├── services/
│   │   ├── roulette.py      # ルーレットロジック（割り当てアルゴリズム）
│   │   └── scheduler.py     # 2週間タスクの該当日判定
│   ├── templates/
│   │   ├── base.html        # 共通レイアウト
│   │   ├── index.html       # メイン画面（ルーレット）
│   │   ├── members.html     # メンバー管理画面
│   │   ├── history.html     # 履歴画面
│   │   └── settings.html    # 設定画面
│   └── static/
│       ├── css/
│       │   └── style.css    # カスタムスタイル
│       └── js/
│           ├── roulette.js  # ルーレットアニメーション
│           └── members.js   # メンバー選択UI
└── tests/
    ├── test_roulette.py     # ルーレットロジックのテスト
    ├── test_scheduler.py    # スケジューラのテスト
    └── test_api.py          # APIエンドポイントのテスト
```

---

## 3. データベース設計

### 3.1 ER図

```
members ─────┐
             ├──< assignment_details
tasks ───────┘
             │
assignments ─┘

settings（独立テーブル）
```

### 3.2 テーブル定義

#### members（メンバー）
| カラム | 型 | 制約 | 説明 |
|--------|------|------|------|
| id | INTEGER | PRIMARY KEY AUTOINCREMENT | |
| name | TEXT | NOT NULL UNIQUE | メンバー名 |
| is_active | INTEGER | NOT NULL DEFAULT 1 | 有効フラグ（1=有効, 0=無効） |
| created_at | TEXT | NOT NULL DEFAULT CURRENT_TIMESTAMP | |

#### tasks（掃除タスク）
| カラム | 型 | 制約 | 説明 |
|--------|------|------|------|
| id | INTEGER | PRIMARY KEY AUTOINCREMENT | |
| name | TEXT | NOT NULL UNIQUE | タスク名 |
| frequency | TEXT | NOT NULL | "daily" または "biweekly" |
| headcount | INTEGER | NOT NULL DEFAULT 2 | 必要人数 |
| priority | INTEGER | NOT NULL DEFAULT 10 | 優先度（小=高優先、2週間日の割り当て順） |
| skip_on_biweekly | INTEGER | NOT NULL DEFAULT 0 | 2週間日にスキップするか |
| is_active | INTEGER | NOT NULL DEFAULT 1 | 有効フラグ |
| created_at | TEXT | NOT NULL DEFAULT CURRENT_TIMESTAMP | |

#### assignments（割り当て実行記録）
| カラム | 型 | 制約 | 説明 |
|--------|------|------|------|
| id | INTEGER | PRIMARY KEY AUTOINCREMENT | |
| date | TEXT | NOT NULL | 実行日（YYYY-MM-DD） |
| created_at | TEXT | NOT NULL DEFAULT CURRENT_TIMESTAMP | |

#### assignment_details（割り当て明細）
| カラム | 型 | 制約 | 説明 |
|--------|------|------|------|
| id | INTEGER | PRIMARY KEY AUTOINCREMENT | |
| assignment_id | INTEGER | NOT NULL REFERENCES assignments(id) | |
| member_id | INTEGER | NOT NULL REFERENCES members(id) | |
| task_id | INTEGER | NOT NULL REFERENCES tasks(id) | |

#### settings（設定）
| カラム | 型 | 制約 | 説明 |
|--------|------|------|------|
| key | TEXT | PRIMARY KEY | 設定キー |
| value | TEXT | NOT NULL | 設定値 |

settings の初期データ:
| key | value | 説明 |
|-----|-------|------|
| biweekly_base_date | "2026-02-24" | 2週間タスクの基準日 |

---

## 4. API設計

### 4.1 ページ配信（HTMLを返す）

| メソッド | パス | 説明 |
|---------|------|------|
| GET | `/` | メイン画面（ルーレット） |
| GET | `/members` | メンバー管理画面 |
| GET | `/history` | 履歴画面 |
| GET | `/settings` | 設定画面 |

### 4.2 メンバーAPI

| メソッド | パス | 説明 |
|---------|------|------|
| GET | `/api/members` | メンバー一覧取得 |
| POST | `/api/members` | メンバー追加 |
| PUT | `/api/members/{id}` | メンバー編集 |
| DELETE | `/api/members/{id}` | メンバー削除（論理削除: is_active=0） |

### 4.3 タスクAPI

| メソッド | パス | 説明 |
|---------|------|------|
| GET | `/api/tasks` | タスク一覧取得 |
| GET | `/api/tasks/today` | 本日のタスク一覧（2週間タスク該当判定込み） |
| POST | `/api/tasks` | タスク追加 |
| PUT | `/api/tasks/{id}` | タスク編集 |
| DELETE | `/api/tasks/{id}` | タスク削除（論理削除） |

### 4.4 ルーレットAPI

| メソッド | パス | 説明 |
|---------|------|------|
| POST | `/api/roulette` | ルーレット実行 |

リクエスト:
```json
{
  "member_ids": [1, 2, 3, 5, 8],
  "task_ids": [1, 2, 3, 4, 5]
}
```

レスポンス:
```json
{
  "assignment_id": 42,
  "date": "2026-02-24",
  "results": [
    {
      "task": {"id": 1, "name": "掃除機"},
      "members": [
        {"id": 1, "name": "田中"},
        {"id": 2, "name": "佐藤"}
      ]
    },
    {
      "task": {"id": 2, "name": "ゴミ捨て"},
      "members": [
        {"id": 3, "name": "鈴木"},
        {"id": 5, "name": "高橋"}
      ]
    },
    {
      "task": {"id": 3, "name": "机ふき"},
      "members": [
        {"id": 8, "name": "伊藤"},
        {"id": 9, "name": "山田"}
      ]
    }
  ]
}
```

### 4.5 履歴API

| メソッド | パス | 説明 |
|---------|------|------|
| GET | `/api/history` | 履歴一覧（クエリ: `?from=2026-02-01&to=2026-02-28`） |
| GET | `/api/history/{id}` | 特定の割り当て詳細 |

### 4.6 設定API

| メソッド | パス | 説明 |
|---------|------|------|
| GET | `/api/settings` | 設定一覧取得 |
| PUT | `/api/settings/{key}` | 設定更新 |

---

## 5. ルーレットアルゴリズム

### 5.1 割り当てロジック

```
入力: member_ids（参加者リスト）, tasks（本日のタスクリスト、各タスクにfrequency付き）

1. 各メンバーについて、各タスクの「重み」を計算する
   - 基本重み = 1.0
   - 直近でそのタスクを担当した回数に応じて重みを下げる
   - 直近5回の履歴を参照し、1回あたり -0.15 する（最低0.1）

2. タスクの必要人数を決定する
   - 毎日タスク（daily）: 2人
   - 2週間タスク（biweekly）: 1人

3. タスクごとに必要人数を割り当てる
   - 未割り当てのメンバーの中から、重みに基づいてランダムに選ぶ
   - 残りメンバーが必要人数に満たない場合は残り全員で担当する
   - 残りメンバーが0人ならそのタスクは割り当てなし

4. 余ったメンバーはタスクなし（掃除免除）

例: 参加者10人、毎日5つ → 各2人で全員に割り当て
例: 参加者10人、毎日5つ+2週間3つ → 毎日5×2=10人で2週間タスクに回す人がいない
    → 毎日タスクを先に割り当てるのではなく、全タスクを均等に扱う
例: 参加者13人、毎日5つ+2週間3つ → 毎日5×2+2週間3×1=13人ぴったり
```

### 5.2 2週間タスク判定ロジック

```
入力: 基準日（settings.biweekly_base_date）, 今日の日付

1. 基準日から今日までの経過日数を計算
2. 経過日数 ÷ 14 の余りが 0 なら該当日
3. 該当日の場合、2週間タスク（frequency="biweekly"）を本日のタスクに含める
```

---

## 6. 画面設計

### 6.1 メイン画面（`/`）

```
┌─────────────────────────────────────┐
│  掃除当番ルーレット        [履歴] [設定] │
├─────────────────────────────────────┤
│                                     │
│  ■ 参加者を選択                       │
│  ☑ 田中  ☑ 佐藤  ☑ 鈴木            │
│  ☑ 高橋  ☐ 渡辺  ☑ 伊藤            │
│  [全選択] [全解除]                    │
│                                     │
│  ■ 本日のタスク                       │
│  ・掃除機  ・ゴミ捨て  ・机ふき         │
│  ・加湿器の水の入れ替え  ・会議室の掃除   │
│  （※今日は2週間タスクの該当日です）      │
│  ・ダニシュッシュ ・窓際  ・本棚         │
│                                     │
│        [ ルーレット開始 ]              │
│                                     │
│  ■ 結果                              │
│  ┌──────────────┬────────────────┐  │
│  │ 掃除機        │ 田中・佐藤     │  │
│  │ ゴミ捨て      │ 鈴木・高橋     │  │
│  │ 机ふき        │ 伊藤・山田     │  │
│  │ 加湿器        │ 中村・小林     │  │
│  │ 会議室の掃除   │ 松本          │  │
│  └──────────────┴────────────────┘  │
└─────────────────────────────────────┘
```

### 6.2 操作フロー（3クリック目標）

```
1. 参加者を選択（前回の選択を記憶、差分だけ変更）
2. [ルーレット開始] をクリック
3. 結果を確認
```

---

## 7. 初期データ

アプリ初回起動時に以下を自動挿入する。

### タスク
| name | frequency | headcount | priority | skip_on_biweekly | 備考 |
|------|-----------|-----------|----------|-----------------|------|
| 掃除機 | daily | 2 | 2 | 0 | |
| ゴミ捨て | daily | 2 | 3 | 0 | |
| 机ふき | daily | 2 | 5 | 0 | |
| 加湿器の水の入れ替え | daily | 2 | 99 | 1 | 2週間日は加湿器の掃除に置き換え |
| 会議室の掃除 | daily | 2 | 4 | 0 | |
| 加湿器の掃除 | biweekly | 2 | 1 | 0 | 最優先、2人必要 |
| ダニシュッシュ | biweekly | 1 | 6 | 0 | |
| 窓際の拭き掃除 | biweekly | 1 | 7 | 0 | |
| 本棚清掃 | biweekly | 1 | 8 | 0 | |
