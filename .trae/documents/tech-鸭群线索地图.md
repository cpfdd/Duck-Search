## 1. 架构设计
```mermaid
flowchart LR
    A["公开前端地图"] --> B["FastAPI 业务接口"]
    C["运营审核后台"] --> B
    B --> D["事件与线索服务层"]
    D --> E["本地 JSON 数据存储"]
    D --> F["外部公开来源接入"]
    F --> G["新闻录入 / 目击线索 / 遥感判断 / 商业影像备注"]
```

## 2. 技术说明
- 前端：React 18 + TypeScript + Vite + 现有 Leaflet 地图实现
- 后端：FastAPI + Pydantic
- 数据存储：沿用本地 JSON 持久化，后续再迁移 PostgreSQL/PostGIS
- 初始化基础：复用当前仓库，不新起项目
- 外部服务：首版不强依赖 LLM，不强依赖数据库，不强依赖第三方登录

## 3. 路由定义
| 路由 | 用途 |
|------|------|
| / | 公开鸭群线索地图主页 |
| /submit | 公众提交线索页面或提交流程入口 |
| /dashboard | 运营审核后台 |

## 4. API 定义
### 4.1 公开事件与地图
```ts
type ClueMapItem = {
  id: string;
  title: string;
  clueType: "origin" | "sighting" | "suspected_area" | "verified" | "public_report";
  status: "unverified" | "reviewing" | "high_priority" | "verified" | "closed";
  summary: string;
  locationText: string;
  eventTime: string;
  confidence: number;
  latitude: number;
  longitude: number;
  sourceType: "news_report" | "citizen_report" | "remote_sensing" | "manual_verification" | "commercial_imagery";
  sourceName?: string;
  sourceUrl?: string;
  actionHint?: string;
};
```

| 方法 | 路径 | 用途 |
|------|------|------|
| GET | /v1/events | 获取公开地图线索列表 |
| GET | /v1/events.geojson | 获取地图 GeoJSON |
| GET | /v1/events/{event_id} | 获取单条线索详情 |

### 4.2 候选线索与审核
```ts
type ClueSubmission = {
  title?: string;
  description: string;
  locationText: string;
  foundAt: string;
  imageUrl?: string;
  contact?: string;
};

type CandidateDecisionRequest = {
  status: "accepted" | "rejected" | "pending";
  reason?: string;
};
```

| 方法 | 路径 | 用途 |
|------|------|------|
| GET | /v1/sources/candidates/queue | 获取候选线索队列 |
| POST | /v1/sources/candidates/{raw_id}/decision | 审核候选线索 |
| POST | /v1/sources/submit | 新增公众线索提交 |

## 5. 服务端架构图
```mermaid
flowchart TD
    A["Router"] --> B["Clue Service"]
    B --> C["Source Store"]
    B --> D["Event Store"]
    C --> E["raw_sources.json"]
    D --> F["sample_events.json / candidate_decisions.json"]
```

## 6. 数据模型
### 6.1 数据模型定义
```mermaid
erDiagram
    RAW_SOURCE ||--o| EXTRACTED_CANDIDATE : "produces"
    EXTRACTED_CANDIDATE ||--o| GEO_EVENT : "promotes_to"
    GEO_EVENT {
        string event_id
        string title
        string clue_type
        string status
        string location_text
        string event_time
        float confidence
    }
    RAW_SOURCE {
        string raw_id
        string source_name
        string source_type
        string title
        string url
        string published_at
    }
    EXTRACTED_CANDIDATE {
        string raw_id
        string status
        string reason
        string decided_at
    }
```

### 6.2 数据定义策略
- 继续沿用当前 `raw_sources.json`、`candidate_decisions.json`、`sample_events.json` 作为首版存储。
- 新增公众提交来源时，写入新的 raw source 类型，例如 `citizen_report`。
- 公开地图只展示已通过审核且适合公开显示的事件。
- `provenance` 字段保留并扩展，用于展示线索来源、审核状态和备注。

## 7. 改造策略
- 保留后端 `events`、`sources`、`store`、`schemas` 主体结构。
- 删除或弱化 `markets`、`research`、`polymarket` 相关前端入口。
- 公开前端改为“一个地图页 + 一个提交入口 + 一个运营后台”。
- 地图组件继续使用现有 `MapView.tsx`，但替换配色、文案、图例和 popup 内容。
- 内部审核优先复用现有 dashboard 的 candidate queue 和 source audit 思路。
