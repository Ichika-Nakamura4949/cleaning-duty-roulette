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
│   │   ├── history.py       # 履歴API
│   │   └── settings.py      # 設定API
│   ├── services/
│   │   └── roulette.py      # ルーレットロジック（割り当てアルゴリズム）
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
│           └── members.js   # メンバー管理UI
└── tests/
    ├── test_roulette.py     # ルーレットロジックのテスト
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

#### tasks（係）
| カラム | 型 | 制約 | 説明 |
|--------|------|------|------|
| id | INTEGER | PRIMARY KEY AUTOINCREMENT | |
| name | TEXT | NOT NULL UNIQUE | 係の名前 |
| headcount | INTEGER | NOT NULL DEFAULT 2 | 必要人数 |
| max_headcount | INTEGER | | 最大人数（NULLの場合headcountと同じ） |
| priority | INTEGER | NOT NULL DEFAULT 10 | 優先度（小=高優先） |
| is_overflow | INTEGER | NOT NULL DEFAULT 0 | 余り全員割り当てフラグ（サポート係用） |
| description | TEXT | NOT NULL DEFAULT '' | 係の説明 |
| rain_description | TEXT | | 雨の日の説明（NULLなら変更なし） |
| upgrade_priority | INTEGER | | 人数増員の優先度（NULLは増員なし） |
| is_active | INTEGER | NOT NULL DEFAULT 1 | 有効フラグ |
| created_at | TEXT | NOT NULL DEFAULT CURRENT_TIMESTAMP | |

#### assignments（割り当て実行記録）
| カラム | 型 | 制約 | 説明 |
|--------|------|------|------|
| id | INTEGER | PRIMARY KEY AUTOINCREMENT | |
| date | TEXT | NOT NULL | 実行日（YYYY-MM-DD） |
| is_rainy | INTEGER | NOT NULL DEFAULT 0 | 雨の日フラグ |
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
| DELETE | `/api/members/{id}` | メンバー削除（論理削除） |

### 4.3 タスクAPI

| メソッド | パス | 説明 |
|---------|------|------|
| GET | `/api/tasks` | 係一覧取得 |
| POST | `/api/tasks` | 係追加 |
| PUT | `/api/tasks/{id}` | 係編集 |
| DELETE | `/api/tasks/{id}` | 係削除（論理削除） |

### 4.4 ルーレットAPI

| メソッド | パス | 説明 |
|---------|------|------|
| POST | `/api/roulette` | ルーレット実行 |

リクエスト:
```json
{
  "member_ids": [1, 2, 3, 5, 8, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19],
  "task_ids": [1, 2, 3, 4, 5, 6, 7, 8, 9],
  "is_rainy": false
}
```

レスポンス:
```json
{
  "assignment_id": 42,
  "date": "2026-03-09",
  "is_rainy": false,
  "results": [
    {
      "task": {"id": 1, "name": "掃除機係", "headcount": 1, ...},
      "members": [{"id": 1, "name": "田中"}]
    },
    {
      "task": {"id": 2, "name": "加湿器係", "headcount": 2, ...},
      "members": [{"id": 2, "name": "佐藤"}, {"id": 3, "name": "鈴木"}]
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

### 5.1 割り当てロジック（優先度ベース）

```
入力: member_ids（参加者リスト）, tasks（係リスト）

1. 各メンバーについて、各係の「重み」を計算する
   - 基本重み = 1.0
   - 直近5回の履歴を参照し、担当回数×0.15を減算（最低0.1）

2. 係を優先度順にソートする（掃除機→加湿器→...→執務室）
   サポート係（is_overflow=1）は別扱い

3. 1パス目: 各係にheadcount人を割り当てる
   - 優先度順に処理
   - 未割り当てのメンバーから重みに基づきランダム選択

4. 2パス目: max_headcount > headcountの係に追加
   - 会議室係: 2人→3人（余裕があれば）

5. 3パス目: サポート係に残り全員を割り当て

例: 15人 → 全係headcount通り(15人)、サポート0人
例: 16人 → 会議室3人に増員(16人)、サポート0人
例: 20人 → 会議室3人(16人) + サポート4人
例: 10人 → 優先度順に埋まり、下位の係は人不足
```

---

## 6. 画面設計

### 6.1 メイン画面（`/`）

```
┌───────────────────────────────────────┐
│  掃除当番ルーレット      [履歴] [設定] │
├───────────────────────────────────────┤
│                                       │
│  ■ 参加者を選択                        │
│  ☑ 田中  ☑ 佐藤  ☑ 鈴木             │
│  ☑ 高橋  ☐ 渡辺  ☑ 伊藤             │
│  [全選択] [全解除]                     │
│                                       │
│  ■ 天気                               │
│  ☐ 雨の日（加湿器はクエン酸掃除）       │
│                                       │
│  ■ 本日の係                            │
│  掃除機係 (1人) - 掃除機がけ            │
│  加湿器係 (2人) - 加湿器の水入れ        │
│  ゴミ捨て係 (2人) - ゴミ捨て            │
│  会議室係 (2〜3人) - 机拭き等           │
│  ...                                  │
│  サポート係 (余った人) - サポート        │
│                                       │
│         [ ルーレット開始 ]              │
│                                       │
│  ■ 結果                               │
│  ┌──────────┬──────────────────┐      │
│  │ 掃除機係  │ 田中             │      │
│  │ 加湿器係  │ 佐藤・鈴木       │      │
│  │ ゴミ捨て係│ 高橋・伊藤       │      │
│  │ ...      │ ...              │      │
│  │ サポート係│ 山田・中村        │      │
│  └──────────┴──────────────────┘      │
│  ※各自のデスクはお掃除タイム終了後に    │
│   自分で片付けましょう                  │
└───────────────────────────────────────┘
```

---

## 7. 初期データ

アプリ初回起動時に以下を自動挿入する。

### 係
| name | headcount | max_headcount | priority | is_overflow | description |
|------|-----------|---------------|----------|-------------|-------------|
| 掃除機係 | 1 | - | 1 | 0 | 掃除機がけ |
| 加湿器係 | 2 | - | 2 | 0 | 加湿器の水入れ（雨の日: クエン酸掃除） |
| ゴミ捨て係 | 2 | - | 3 | 0 | ゴミ捨て |
| 会議室係 | 2 | 3 | 4 | 0 | 机拭き、ホワイトボード拭き、窓際拭き |
| 飲食係 | 2 | - | 5 | 0 | 冷蔵庫の飲み物補充、冷蔵庫拭き、ウォーターサーバー拭き |
| 本棚係 | 2 | - | 6 | 0 | 本の整理や本棚拭き |
| 受付係 | 2 | - | 7 | 0 | 受付室の台座拭き、ドア拭き、傘の整理など |
| 執務室係 | 2 | - | 8 | 0 | 窓際やホワイトボード等の拭き掃除やスプレー散布 |
| サポート係 | 0 | - | 9 | 1 | 人手が足りなそうな所をサポート |
