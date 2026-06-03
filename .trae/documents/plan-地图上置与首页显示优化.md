# 地图上置与首页显示优化

## Summary

- 目标是进一步重构首页，让地图成为导航之后的首屏核心视觉与核心交互区。
- 首页改版方向明确为：
  - 地图首屏
  - 地图高度提升到更高首屏强度
  - 非地图内容尽量分发到其他页面
  - 线索优先通过地图点位直接查看
  - 详细信息继续放在页面底部详情带
- 此次改造聚焦首页信息架构和地图显示优化，不新增新业务页面数量，也不改后端接口。

## Current State Analysis

### 当前首页结构

- 当前首页入口在 [PublicDuckPage.tsx](file:///c:/Users/16119/Desktop/geo-event-engine-handoff-20260601/frontend/src/pages/PublicDuckPage.tsx)。
- 当前页面顺序为：
  - 顶部导航 `PublicSiteNav`
  - 摘要卡 `DuckHeroSummary`
  - 指标区 `DuckMetricsStrip`
  - 地图区 `DuckMapBoard`
- 也就是说，地图当前仍然在首页中段，而不是首屏主视觉。

### 当前地图区结构

- 地图区实现集中在 [DuckMapBoard.tsx](file:///c:/Users/16119/Desktop/geo-event-engine-handoff-20260601/frontend/src/components/DuckMapBoard.tsx)。
- 当前地图区由三段组成：
  - 头部说明区：标题、筛选器、线索视图切换、图例、焦点横幅、统计摘要
  - 主工作区：左侧地图 + 右侧线索流
  - 底部详情带：`DuckClueDetail`
- 当前桌面端主工作区栅格是：
  - `grid-template-columns: minmax(0, 1.65fr) minmax(340px, 0.9fr)`
- 当前地图与线索流的最小高度都是 `620px`，定义在 [styles.css](file:///c:/Users/16119/Desktop/geo-event-engine-handoff-20260601/frontend/src/styles.css) 中的：
  - `.duck-map-wrap-integrated`
  - `.duck-clue-stream-panel`

### 当前首页与新需求的偏差

- 当前首屏前两块仍然是摘要和指标，地图不够靠前。
- 当前线索的主浏览入口仍然是右侧线索流，地图点位更多是配合高亮和 tooltip。
- 当前地图头部说明区信息较多，压缩了地图本体的视觉面积。
- 当前首页仍有一定量的非地图信息，和“地图优先”方向不完全一致。

## Assumptions & Decisions

### 已确认的产品决策

- 地图必须上移到导航下面，成为首页首屏核心。
- 首页结构选 `地图首屏`，而不是“地图+摘要并列”或“地图+浮层摘要”。
- 地图尺寸选 `更高首屏`，目标高度约在 `720-820px` 区间。
- 非地图内容采用 `尽量分页面` 的策略。
- 线索呈现采用 `点上弹出` 的方向。
- 线索详情继续使用 `底部详情带`，不改成独立详情页。

### 本次方案中的执行决策

- 首页继续保留顶部导航。
- 首页将重排为：
  - 顶部导航
  - 地图首屏
  - 精简版地图下方辅助信息（仅保留必要项，或进一步缩减）
- 右侧线索流不作为主入口继续强调；优先级下降，准备弱化为辅助模块或转移到地图下方。
- 地图点位交互增强，点击点位时要能直接看到线索摘要。
- 地图头部说明区将精简，优先把空间让给地图本体。

## Proposed Changes

### 1. 重排首页结构，让地图首屏上置

**文件**

- [PublicDuckPage.tsx](file:///c:/Users/16119/Desktop/geo-event-engine-handoff-20260601/frontend/src/pages/PublicDuckPage.tsx)

**改动**

- 调整首页渲染顺序，把 `DuckMapBoard` 上移到 `DuckHeroSummary` 和 `DuckMetricsStrip` 之前。
- 首页主顺序改为：
  - `PublicSiteNav`
  - `DuckMapBoard`
  - 精简后的 `DuckHeroSummary`
  - 可选保留或进一步压缩的 `DuckMetricsStrip`

**原因**

- 用户明确要求“把地图挪到最上面”。
- 当前首页最重要的是地图，不应再让摘要和指标抢首屏。

**实现方式**

- 直接调整 [PublicDuckPage.tsx](file:///c:/Users/16119/Desktop/geo-event-engine-handoff-20260601/frontend/src/pages/PublicDuckPage.tsx) 中组件顺序。
- 不引入新页面，仅通过首页结构重排实现首屏地图化。

### 2. 地图区改成“地图优先”的首屏版式

**文件**

- [DuckMapBoard.tsx](file:///c:/Users/16119/Desktop/geo-event-engine-handoff-20260601/frontend/src/components/DuckMapBoard.tsx)
- [styles.css](file:///c:/Users/16119/Desktop/geo-event-engine-handoff-20260601/frontend/src/styles.css)

**改动**

- 精简地图头部的说明性内容，减少地图上方的文案高度。
- 保留必要控件：
  - 类型筛选
  - 状态筛选
  - 当前节点聚焦摘要
  - 必要图例
- 弱化或后移以下内容：
  - 冗长的“图文一体工作区”说明
  - 线索视图的说明文案
  - 过多的统计摘要行

**原因**

- 当前地图上方信息层过厚，压缩了地图可视面积。
- 地图既然成为首屏，就应优先显示“地图本体 + 必要控件”，而不是一堆解释文案。

**实现方式**

- 将地图头部整理成更扁平的控制条。
- 让筛选器和节点聚焦信息尽量水平排列。
- 把说明性文字尽量删减或移走。

### 3. 提升地图尺寸，增强首屏视觉占比

**文件**

- [styles.css](file:///c:/Users/16119/Desktop/geo-event-engine-handoff-20260601/frontend/src/styles.css)

**改动**

- 提升首屏地图高度：
  - `.duck-map-wrap-integrated` 由当前 `620px` 提升到更高区间
  - 目标桌面端高度建议 `760px` 左右，最终允许在 `720-820px` 中选取
- 同步处理相邻区域高度，避免地图增高后布局失衡。

**原因**

- 用户明确要求地图尺寸“可能也要改下”并优化显示。
- 当前 `620px` 更像中段工作区，不像首页主视觉。

**实现方式**

- 首先仅通过 CSS 提升高度，不改地图逻辑。
- 移动端仍保持较保守的高度，避免挤爆视口。
- 桌面端高度提升优先，移动端继续采用上下结构。

### 4. 将线索主入口切换到地图点位

**文件**

- [DuckMapBoard.tsx](file:///c:/Users/16119/Desktop/geo-event-engine-handoff-20260601/frontend/src/components/DuckMapBoard.tsx)

**改动**

- 点击地图点位时，不仅高亮和联动底部详情，还要直接显示线索摘要。
- 摘要建议放在点位对应的 Leaflet popup 或增强版 tooltip 中。
- 弹出信息至少包含：
  - 标题
  - 类型
  - 核验状态
  - 时间或地点摘要
  - 可引导用户查看底部完整详情

**原因**

- 用户明确希望“线索能在地图的点上显示”。
- 这意味着地图不再只是一个配合右侧线索流的背景板，而是首页的第一阅读入口。

**实现方式**

- 基于现有 Leaflet marker 交互，在点位点击时挂载 popup 内容。
- popup 以摘要为主，不承载过长详情，完整信息仍落到底部详情带。

### 5. 弱化右侧线索流，重新定位为辅助浏览区

**文件**

- [DuckMapBoard.tsx](file:///c:/Users/16119/Desktop/geo-event-engine-handoff-20260601/frontend/src/components/DuckMapBoard.tsx)
- [DuckClueStream.tsx](file:///c:/Users/16119/Desktop/geo-event-engine-handoff-20260601/frontend/src/components/DuckClueStream.tsx)
- [styles.css](file:///c:/Users/16119/Desktop/geo-event-engine-handoff-20260601/frontend/src/styles.css)

**改动**

- 右侧线索流不再作为首页主入口强调。
- 设计上有两个可执行子方向，本次固定为：
  - 保留线索流，但视觉降级
  - 在桌面端仍可存在，但不抢地图面积
- 具体表现：
  - 缩小宽度占比
  - 简化说明文案
  - 将地图视为主视觉，线索流视为辅助浏览

**原因**

- 用户已经把线索的主呈现方式指定为“点上弹出”。
- 因此右侧线索流要从主浏览路径退到补充路径。

**实现方式**

- 调整 `duck-map-workspace` 的栅格比例，进一步偏向地图。
- 视情况将线索流从 `1.65fr / 0.9fr` 调整为更偏地图的比例，例如 `1.95fr / 0.7fr` 一类。
- 如仍显拥挤，可在后续第二步再考虑把线索流整体下移，但本次先不做额外结构膨胀。

### 6. 保留底部详情带，强化“点位 -> 详情”的阅读链路

**文件**

- [DuckClueDetail.tsx](file:///c:/Users/16119/Desktop/geo-event-engine-handoff-20260601/frontend/src/components/DuckClueDetail.tsx)
- [DuckMapBoard.tsx](file:///c:/Users/16119/Desktop/geo-event-engine-handoff-20260601/frontend/src/components/DuckMapBoard.tsx)

**改动**

- 维持底部详情带作为完整信息区。
- 优化文案或提示，让用户更清楚地知道：
  - 点位上看摘要
  - 底部看完整详情

**原因**

- 用户明确选择保留底部详情带。
- 这能避免把地图内 popup 做得过重，同时保留稳定的信息承接区。

**实现方式**

- 在 popup 或焦点摘要中增加“查看下方详情”的引导语。
- 底部详情带继续保留来源、可信度、建议动作等完整内容。

### 7. 继续压缩首页非地图内容

**文件**

- [DuckHeroSummary.tsx](file:///c:/Users/16119/Desktop/geo-event-engine-handoff-20260601/frontend/src/components/DuckHeroSummary.tsx)
- [DuckMetricsStrip.tsx](file:///c:/Users/16119/Desktop/geo-event-engine-handoff-20260601/frontend/src/components/DuckMetricsStrip.tsx)
- [PublicDuckPage.tsx](file:///c:/Users/16119/Desktop/geo-event-engine-handoff-20260601/frontend/src/pages/PublicDuckPage.tsx)

**改动**

- `DuckHeroSummary` 改成地图后的简版导语，而不是首页大首屏。
- `DuckMetricsStrip` 根据实际显示效果二选一：
  - 保留但下移到地图后
  - 或进一步缩为一行简版数据条

**原因**

- 用户要求“其他的要么打包给其他页面，要么就放下面”。
- 当前已有 `story` 与 `faq` 页面，因此首页应继续减负。

**实现方式**

- 首页只保留最低限度的导流和背景说明。
- 更完整的叙事、方法说明、FAQ 继续留在 `/story` 和 `/faq`。

### 8. 样式层按“首屏地图”重新整理视觉优先级

**文件**

- [styles.css](file:///c:/Users/16119/Desktop/geo-event-engine-handoff-20260601/frontend/src/styles.css)

**改动**

- 调整首页模块间距，使地图更靠近导航。
- 降低地图下方模块的视觉权重和卡片体积。
- 让地图容器的边框、阴影、内边距更符合“主视觉大板块”定位。

**原因**

- 仅靠改顺序不够，视觉优先级仍会受卡片体积和间距影响。

**实现方式**

- 缩小地图前的空白
- 控制地图后摘要区与指标区的高度
- 优先强化地图容器的沉浸感

## Planned File-Level Changes

### 主要修改文件

- `frontend/src/pages/PublicDuckPage.tsx`
- `frontend/src/components/DuckMapBoard.tsx`
- `frontend/src/components/DuckClueStream.tsx`
- `frontend/src/components/DuckClueDetail.tsx`
- `frontend/src/components/DuckHeroSummary.tsx`
- `frontend/src/components/DuckMetricsStrip.tsx`
- `frontend/src/styles.css`

### 不计划改动

- `frontend/src/pages/StoryPage.tsx`
- `frontend/src/pages/FaqPage.tsx`
- `frontend/src/pages/SubmitCluePage.tsx`
- `frontend/src/App.tsx`
- `frontend/src/utils/publicContent.ts`

这些文件已基本符合“内容分页面”的方向，本次不再扩范围。

## Verification

### 结构验收

- 首页打开后，导航下面直接看到地图主工作区。
- 摘要和指标不再占据地图之前的首屏。
- `/story`、`/faq` 继续承接阅读型内容，首页不重新膨胀。

### 交互验收

- 点击地图点位能直接看到线索摘要。
- 点击点位后底部详情带同步更新。
- 筛选器、地图高亮、点位聚焦仍保持可用。

### 显示验收

- 桌面端地图高度明显高于当前版本，接近首屏主视觉。
- 右侧线索流视觉弱于地图，不再喧宾夺主。
- 地图上方信息条更扁平，地图本体露出更多。

### 技术验收

- 相关 TS 文件诊断通过。
- `npm run build` 可通过。
- 浏览器手动验证首页无明显布局崩坏。

## Suggested Execution Order

1. 先调整首页组件顺序，让地图上置
2. 再精简 `DuckMapBoard` 的头部信息层
3. 提升地图高度并调栅格比例
4. 增加点位 popup 摘要显示
5. 弱化右侧线索流视觉
6. 压缩地图后的摘要和指标区
7. 做诊断、构建和浏览器验证
