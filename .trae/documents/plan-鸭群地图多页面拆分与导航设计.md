# 鸭群地图多页面拆分与导航设计

## Summary

- 目标是把当前高度集中的 `PublicDuckPage.tsx` 改造成以地图为核心的多页面前台结构。
- 信息架构采用 `4 页结构`：
  - 地图主页：保留地图为核心，保留少量叙事
  - 事件经过页：承接完整时间线和事件脉络
  - FAQ 页：承接常见问题、可信度说明、如何提供线索
  - 提交线索页：保留现有提交表单
- 全站新增顶部导航栏，用户可以在四个页面之间切换。
- 这次改造同时完成两层拆分：
  - 页面层拆分：把不适合继续压在地图首页的信息移到独立页面
  - 组件层拆分：把 `PublicDuckPage.tsx` 中的 UI 和交互块拆成可维护组件

## Current State Analysis

### 现有路由与结构

- 当前前台入口仅在 [App.tsx](file:///c:/Users/16119/Desktop/geo-event-engine-handoff-20260601/frontend/src/App.tsx) 里做了非常轻量的 `pathname` 判断。
- 当前可用前台路由只有：
  - `/` -> `PublicDuckPage`
  - `/submit` -> `SubmitCluePage`
- `dashboard` 路由已被下掉，前台现在只剩地图页和提交页。

### 现有页面问题

- [PublicDuckPage.tsx](file:///c:/Users/16119/Desktop/geo-event-engine-handoff-20260601/frontend/src/pages/PublicDuckPage.tsx) 同时承担了：
  - 首屏叙事
  - 事件直播时间线
  - 关键数字
  - 搜寻态势
  - 协作说明
  - 地图初始化与地图联动逻辑
  - 线索流分页与自动播放
  - 当前线索详情
  - 搜寻重点
  - 方法说明
- 该文件已经同时混合了：
  - 常量数据
  - 视图布局
  - 地图副作用
  - 线索筛选与联动状态
  - 若干局部子卡片组件
- 提交页 [SubmitCluePage.tsx](file:///c:/Users/16119/Desktop/geo-event-engine-handoff-20260601/frontend/src/pages/SubmitCluePage.tsx) 已经是独立页面，可以直接保留。

### 与文档的一致性

- 交接文档建议继续拆分 `PublicDuckPage.tsx`，并已给出候选子组件方向。
- PRD 明确存在“公开首页 / 地图页”“线索提交页或弹窗”等模块。
- 当前没有现成 `FAQ/QA` 页面，也没有全站导航栏，需要本次新增。

## Assumptions & Decisions

### 已确认的产品决策

- `QA` 按 `FAQ 页` 理解，并作为独立公众页面存在。
- 页面结构采用 `4 页结构`，而不是 3 页或 5 页。
- 地图必须放在主页面，且是最重要内容。
- 主页面保留少量叙事，而不是保留当前完整的大首屏。
- 最上方增加统一导航栏。

### 本次方案中的默认决策

- 继续沿用当前不引入 `react-router` 的轻量路由模式，仍基于 `window.location.pathname` 分页。
- 顶部导航包含 4 个入口：
  - `线索地图`
  - `事件经过`
  - `常见问题`
  - `提交线索`
- 推荐新增的前台路由：
  - `/` -> 地图主页
  - `/story` -> 事件经过页
  - `/faq` -> FAQ 页
  - `/submit` -> 提交线索页
- FAQ 页内容面向公众，不承载运营后台逻辑。
- 事件经过页不做复杂交互，优先复用现有时间线数据和部分说明文案。

## Proposed Changes

### 1. 调整前台路由入口

**文件**

- [App.tsx](file:///c:/Users/16119/Desktop/geo-event-engine-handoff-20260601/frontend/src/App.tsx)

**改动**

- 扩展 `pathname` 判断，支持 `/story` 和 `/faq`。
- 首页 `/` 继续挂地图主页。
- `/submit` 保持不变。

**原因**

- 当前项目没有使用路由库，直接在 `App.tsx` 扩展最小成本、风险最低。
- 这次目标是信息架构重组，不是路由体系重建。

**实现方式**

- `App.tsx` 改为按 4 个前台页面进行判断。
- 为后续组件抽离保留清晰入口，避免继续向 `PublicDuckPage.tsx` 堆内容。

### 2. 新增全站导航栏

**文件**

- 新增 `frontend/src/components/PublicSiteNav.tsx`
- 更新 `frontend/src/styles.css`

**改动**

- 做一个站点级顶部导航栏，供所有前台页面复用。
- 导航栏至少包含：
  - 站点标题或简短品牌标题
  - 四个页面链接
  - 当前页高亮
- 导航栏在地图主页、事件经过页、FAQ 页、提交页统一展示。

**原因**

- 用户已明确要求“最上方做个导航栏”。
- 多页面结构如果没有统一导航，会造成信息散落和返回成本高。

**实现方式**

- 用普通 `<a href>` 链接，不引入新依赖。
- 样式建议采用现有深色纪实风格，桌面端横向展示，移动端允许折行或横向滚动。
- 当前页高亮根据 `window.location.pathname` 判定。

### 3. 地图主页瘦身，保留地图主工作区

**文件**

- [PublicDuckPage.tsx](file:///c:/Users/16119/Desktop/geo-event-engine-handoff-20260601/frontend/src/pages/PublicDuckPage.tsx)
- 新增多个地图页子组件到 `frontend/src/components/`

**主页面最终保留内容**

- 顶部导航栏
- 简化版首屏摘要
- 少量叙事信息：
  - 一句事件摘要
  - 状态条
  - 精简版关键数字或简版时间线二选一并存，推荐都保留但压缩
- 地图工作区：
  - 地图
  - 筛选器
  - 线索视图切换
  - 图例
  - 时间节点聚焦横条
  - 右侧线索流
  - 底部当前线索详情

**从地图主页移出的内容**

- 完整事件经过叙事
- 方法说明
- FAQ/可信度解释/如何提供线索的详细文案
- 可选移出“搜寻重点”长文说明，仅保留精简引导

**原因**

- 主页的职责应回到“快速理解事件 + 立即看地图 + 立即参与”。
- 地图交互最重，必须把首屏之外的阅读型内容移出，降低页面认知负担。

**实现方式**

- 保留地图相关状态和副作用在地图主页。
- 删除不再属于首页的信息块 JSX，转移到新页面。
- 首页顶部 CTA 调整为跨页导流：
  - `提交线索`
  - `查看地图` 或锚点
  - `查看事件经过`
  - `查看常见问题`

### 4. 新增“事件经过页”

**文件**

- 新增 `frontend/src/pages/StoryPage.tsx`
- 可复用 [DuckEventTimeline.tsx](file:///c:/Users/16119/Desktop/geo-event-engine-handoff-20260601/frontend/src/DuckEventTimeline.tsx)

**承载内容**

- 顶部导航栏
- 页面标题与事件背景摘要
- 完整事件时间线
- 每个关键节点的详细叙事
- 适量保留当前的 `searchStatus` / 节点说明内容

**原因**

- 当前完整时间线叙事对于理解事件很重要，但不应继续与地图主工作区争夺首页空间。
- 事件页能承接“了解事件经过”入口，形成更顺畅的信息层级。

**实现方式**

- 复用现有 `eventTimeline` 数据，避免重复造数。
- 事件页优先做“阅读体验”，不强绑定地图联动逻辑。
- 页面内可保留一个返回地图或前往提交页的行动按钮。

### 5. 新增“FAQ 页”

**文件**

- 新增 `frontend/src/pages/FaqPage.tsx`
- 可新增 `frontend/src/utils/publicContent.ts` 或同类内容模块

**承载内容**

- 顶部导航栏
- FAQ 标题与说明
- 若干面向公众的问题卡片，建议包括：
  - 这张地图的信息从哪里来？
  - 为什么有的线索标记为待核验？
  - 为什么地图上的点不等于鸭群实时位置？
  - 我发现疑似鸭群后应该怎么做？
  - 提交线索需要哪些信息？
  - 为什么有些区域显示为疑似滞留区？

**原因**

- 这是用户明确要求的 `QA` 承载页。
- 该页可以吸收当前首页中的“方法说明”“可信度解释”“公众协作说明”等阅读型内容。

**实现方式**

- 采用折叠卡或卡片列表都可，优先简单可维护。
- FAQ 内容初版直接基于当前首页文案和 PRD 文案整理，不需要接后端。
- CTA 保持清晰：
  - 去地图看线索
  - 去提交页报线索

### 6. 保留并整理“提交线索页”

**文件**

- [SubmitCluePage.tsx](file:///c:/Users/16119/Desktop/geo-event-engine-handoff-20260601/frontend/src/pages/SubmitCluePage.tsx)
- 更新 `frontend/src/styles.css`

**改动**

- 将提交页纳入统一导航结构。
- 保留现有表单交互和 API 提交逻辑。
- 根据 FAQ 与地图页的导流关系，补充返回地图、查看 FAQ 的快捷入口。

**原因**

- 提交页已经具备功能，没必要重做。
- 当前最有价值的是把它纳入新的多页面信息架构。

**实现方式**

- 页面结构上方插入统一导航栏。
- 如有需要，仅做轻量文案微调和行动入口补充。

### 7. 把首页大文件拆成可维护组件

**文件**

- 新增建议组件目录：`frontend/src/components/`
- 推荐新增组件：
  - `PublicSiteNav.tsx`
  - `DuckHeroSummary.tsx`
  - `DuckMetricsStrip.tsx`
  - `DuckMapBoard.tsx`
  - `DuckMapFilters.tsx`
  - `DuckMapLegend.tsx`
  - `DuckClueStream.tsx`
  - `DuckClueDetail.tsx`
  - `DuckFaqList.tsx`
  - `DuckStoryTimelineSection.tsx`

**改动**

- 将 `PublicDuckPage.tsx` 中纯展示块与强交互块拆开。
- 其中地图联动状态仍可暂时保留在页面层，由页面把状态和回调下发给子组件。

**原因**

- 当前主页面复杂度过高，继续在单文件上做多页面改造风险大。
- 先组件化，再扩路由，后续才方便继续接 API 和做视觉调整。

**实现方式**

- 第一阶段不要过度抽象 hook，只先做结构性组件拆分。
- 组件职责边界建议：
  - 页面层：拥有状态、过滤、联动逻辑
  - 子组件层：负责渲染和触发回调

### 8. 抽离前台静态内容常量

**文件**

- 新增 `frontend/src/utils/publicContent.ts`

**改动**

- 把以下静态内容从 `PublicDuckPage.tsx` 抽出：
  - `heroMetricHighlights`
  - `heroMetricFacts`
  - `searchStatus`
  - `searchFocus`
  - `methodCards`
  - `eventTimeline`
  - FAQ 文案集合

**原因**

- 多页面后，首页、事件页、FAQ 页会复用这些内容。
- 抽离后可以减少页面文件长度，也更利于后续内容编辑。

**实现方式**

- 保持类型明确，必要时给 FAQ 和故事段落定义简单类型。
- 由各页面按需导入，而不是每页再复制一份文案。

### 9. 样式改造为“页面级 + 组件级”组织

**文件**

- [styles.css](file:///c:/Users/16119/Desktop/geo-event-engine-handoff-20260601/frontend/src/styles.css)

**改动**

- 新增导航栏样式
- 新增事件页、FAQ 页的页面容器样式
- 对地图主页做布局收缩，减少首屏非地图内容占比
- 为新增组件补齐样式

**原因**

- 现有样式主要围绕单页结构设计，多页面后需要新的布局层次。

**实现方式**

- 继续使用当前单一 `styles.css`，避免这次改造同时引入样式体系迁移。
- 命名上保持 `duck-` 前缀一致。

## Planned File-Level Changes

### 新增文件

- `frontend/src/components/PublicSiteNav.tsx`
- `frontend/src/components/DuckHeroSummary.tsx`
- `frontend/src/components/DuckMetricsStrip.tsx`
- `frontend/src/components/DuckMapBoard.tsx`
- `frontend/src/components/DuckClueStream.tsx`
- `frontend/src/components/DuckClueDetail.tsx`
- `frontend/src/components/DuckStoryTimelineSection.tsx`
- `frontend/src/components/DuckFaqList.tsx`
- `frontend/src/pages/StoryPage.tsx`
- `frontend/src/pages/FaqPage.tsx`
- `frontend/src/utils/publicContent.ts`

### 修改文件

- `frontend/src/App.tsx`
- `frontend/src/pages/PublicDuckPage.tsx`
- `frontend/src/pages/SubmitCluePage.tsx`
- `frontend/src/styles.css`

### 暂不处理

- `frontend/src/InternalDashboard.tsx`
- `frontend/src/MapView.tsx`
- `frontend/src/EventCard.tsx`
- `frontend/src/EventTimeline.tsx`
- `frontend/src/ObjectIcon.tsx`

这些文件与本次前台多页面改造没有直接耦合，先不纳入，避免范围膨胀。

## Verification

### 功能验收

- 访问 `/` 时：
  - 能看到顶部导航
  - 地图仍是页面核心区域
  - 地图、筛选、线索流、线索详情联动正常
- 访问 `/story` 时：
  - 能看到事件经过页
  - 时间线和事件背景可正常阅读
- 访问 `/faq` 时：
  - 能看到 FAQ 页
  - 至少包含一组公众常见问题与回答
- 访问 `/submit` 时：
  - 能看到统一导航
  - 原表单提交能力不退化

### 体验验收

- 从任一前台页面都能通过导航到达其他前台页面。
- 首页首屏不再出现过重的长文说明块。
- “了解事件经过”和“常见问题”不再依赖地图页长滚动查找。

### 技术验收

- `App.tsx`、`PublicDuckPage.tsx`、`SubmitCluePage.tsx`、新增页面文件的 TypeScript 诊断通过。
- `npm run build` 可通过。
- 手工浏览四个前台路由时无明显白屏或导航断链。

## Suggested Execution Order

1. 先抽静态内容到 `publicContent.ts`
2. 再加 `PublicSiteNav` 和新路由
3. 新建 `StoryPage` 与 `FaqPage`
4. 瘦身 `PublicDuckPage`，只保留地图相关和少量叙事
5. 拆地图页子组件
6. 更新 `SubmitCluePage` 接入统一导航
7. 补样式并做整体验证
