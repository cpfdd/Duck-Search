# GEO Event Engine 开发转接文档

## 1. 文档目的

这份文档用于将当前 `geo-event-engine` 项目转交给下一位开发同事继续推进，重点覆盖：

- 项目定位与当前开发重点
- 本地启动方式
- 前后端关键入口文件
- 当前“武汉漂流鸭群线索地图”页面的实现现状
- 已知问题与建议接手顺序
- 打包交付说明


## 2. 项目路径与结构

- 项目根目录：`e:\Code\DuckSearch\DuckSearch\geo-event-engine`
- 后端目录：`backend`
- 前端目录：`frontend`
- 当前交接文档：`HANDOFF_开发转接文档.md`
- 原始项目总说明：`README.md`

核心目录：

```text
geo-event-engine/
  backend/
    app/
      main.py
      routers/
      services/
      data/
  frontend/
    src/
      pages/
        PublicDuckPage.tsx
        SubmitCluePage.tsx
      DuckEventTimeline.tsx
      App.tsx
      styles.css
      utils/
        clues.ts
        duckData.ts
        api.ts
  docs/
  scripts/
```


## 3. 项目定位

这个仓库原本是一个 GEO Event Engine 的 MVP，用于把公开文本线索整理成结构化地理事件信号，支持：

- GEO 事件 API
- 研究与市场分析
- 内部审核运营面板

当前这轮开发的主要焦点，不是通用首页，而是前端里的一个事件专题页：

- 页面名称：`武汉漂流鸭群线索地图`
- 页面性质：公众可见的 Event Engine 协作看板
- 目标：把事件直播、地图、公开线索、公众提交入口整合成一个专题式页面


## 4. 当前开发重点

当前主要开发页面：

- 页面文件：`frontend/src/pages/PublicDuckPage.tsx`
- 主要样式：`frontend/src/styles.css`
- 时间线组件：`frontend/src/DuckEventTimeline.tsx`
- 线索工具函数：`frontend/src/utils/clues.ts`
- 样本事件数据：`frontend/src/utils/duckData.ts`

当前页面已经做过较多定制，不再只是通用 demo 页面，主要包含：

- 首屏事件标题与摘要
- 顶部事件直播时间线
- “关键数字 / 搜寻态势 / 公众协作方式”概览区
- 实时线索地图工作区
- 右侧公开线索流
- 底部当前选中线索详情
- 搜寻重点与方法说明


## 5. 当前页面现状

### 5.1 已实现能力

#### 首屏

- 顶部事件直播组件位于首屏右侧
- 顶部直播可自动播放
- 时间线为倒序展示，最近时间在前
- 顶部直播自动播放已与右侧公开线索流解耦

#### 地图工作区

- 左侧为 Leaflet 地图
- 顶部提供 `类型`、`状态` 筛选
- 地图点位支持点击聚焦
- 右侧公开线索流与地图联动
- 底部有“当前选中线索”详情区

#### 公开线索流

- 不是无限长列表，当前已改为固定分页卡组
- 当前配置：每页 `3` 张卡
- 支持：
  - 上一页
  - 下一页
  - 页码按钮
  - 滚动播放线索
  - 停止滚动播放
- 已移除卡片上的冗余 tag

#### 数据

- 当前页面主要使用本地样本数据
- 样本文件：`frontend/src/utils/duckData.ts`
- 当前事件时间统一为 `2026`


### 5.2 当前交互逻辑

#### 顶部事件直播

- 自动播放只影响顶部直播自身
- 手动点击顶部时间线节点时，才会联动右侧线索流与地图

#### 右侧公开线索流

- 拥有自己的分页状态
- 拥有自己的自动播放状态
- 不再被顶部时间线自动播放强制驱动

#### 地图

- 点击地图点会选中对应线索
- 右侧线索卡 hover 会触发地图预览高亮
- 当前选中线索会驱动底部详情区更新


## 6. 当前关键文件说明

### 前端

- 路由入口：`frontend/src/App.tsx`
- 鸭群专题页：`frontend/src/pages/PublicDuckPage.tsx`
- 线索提交页：`frontend/src/pages/SubmitCluePage.tsx`
- 首屏时间线组件：`frontend/src/DuckEventTimeline.tsx`
- 全局样式：`frontend/src/styles.css`
- 鸭群样本数据：`frontend/src/utils/duckData.ts`
- 线索标签/时间等工具：`frontend/src/utils/clues.ts`
- 类型定义：`frontend/src/timelineTypes.ts`

### 后端

- FastAPI 入口：`backend/app/main.py`
- 主要路由：
  - `backend/app/routers/events.py`
  - `backend/app/routers/sources.py`
  - `backend/app/routers/system.py`
  - `backend/app/routers/research.py`
  - `backend/app/routers/markets.py`
- 本地运行时 JSON 存储：`backend/app/services/runtime_store.py`


## 7. 本地启动方式

### 7.1 后端启动

在项目根目录执行：

```powershell
Set-Location 'E:\Code\DuckSearch\DuckSearch\geo-event-engine\backend'
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

常用检查地址：

- `http://127.0.0.1:8000/health`
- `http://127.0.0.1:8000/docs`


### 7.2 前端启动

标准方式：

```powershell
Set-Location 'E:\Code\DuckSearch\DuckSearch\geo-event-engine\frontend'
npm install
npm run dev
```

如果本机 Node 版本不满足要求，项目要求：

- Node：`^20.19.0 || >=22.12.0`
- npm：`>=10`

当前在这台机器上，曾使用过本地 Node 22 工具链作为兜底方案。


### 7.3 前后端约定

- 前端默认请求后端：`http://localhost:8000`
- 如需覆盖，查看前端环境变量：`frontend/.env.example`


## 8. 当前已知问题与注意事项

### 8.1 外部地图瓦片

- OpenStreetMap 瓦片偶发加载失败
- 这通常表现为底图部分空白或浏览器出现 `ERR_ABORTED`
- 不代表本地前端服务不可用

### 8.2 开发环境差异

- 这台机器原来的 Node / Python 环境不完全稳定
- 如果同事在另一台机器接手，建议优先使用：
  - Python 3.12+
  - Node 22+

### 8.3 当前页面仍是样本驱动

- 鸭群专题页目前主要基于前端本地样本数据
- 真正接入后端 API 前，还需要把 `duckData.ts` 的本地数据替换成接口驱动模式

### 8.4 公开线索流仍建议继续打磨

虽然当前已经修复若干问题，但右侧公开线索流仍建议继续做：

- 更标准的分页器样式
- 更清晰的“当前页 / 总页数”说明
- 更稳定统一的卡片高度
- 自动播放与翻页的更明确状态提示


## 9. 建议接手顺序

建议下一位开发同事按以下顺序继续：

1. 稳定公开线索流分页器与自动播放体验
2. 清理 `PublicDuckPage.tsx` 中偏大的组件内逻辑，拆分子组件
3. 评估将鸭群页面的数据从 `duckData.ts` 切换为后端接口
4. 打通 `/submit` 提交页与后端线索提交接口
5. 再继续做视觉精修，而不是继续堆功能


## 10. 建议拆分的前端子组件

当前 `PublicDuckPage.tsx` 已经偏大，建议后续拆分为：

- `DuckHeroSection`
- `DuckMetricsPanel`
- `DuckSearchStatusPanel`
- `DuckMapBoard`
- `DuckClueStream`
- `DuckClueDetail`

这样能降低单文件复杂度，方便多人协作。


## 11. 已完成的验证

最近这轮迭代已经多次验证：

- `frontend/src/pages/PublicDuckPage.tsx` 可通过 TypeScript 诊断
- `frontend/src/DuckEventTimeline.tsx` 可通过 TypeScript 诊断
- `frontend/src/styles.css` 无样式诊断问题
- 前端构建可通过：

```powershell
Set-Location 'E:\Code\DuckSearch\DuckSearch\geo-event-engine\frontend'
npm run build
```


## 12. 打包说明

本次交接建议打包内容包含：

- `backend`
- `frontend`
- `docs`
- `scripts`
- `.github`
- `.trae`
- `README.md`
- `.gitignore`
- `.python-version`
- 本文档 `HANDOFF_开发转接文档.md`

建议不包含：

- `.git`
- `dist`
- `node_modules`
- Python 虚拟环境
- 其他临时运行产物


## 13. 交接结论

当前项目已经从通用 GEO Event Engine MVP 延展出一个较完整的“武汉漂流鸭群线索地图”专题页雏形，具备：

- 事件直播
- 地图
- 公开线索流
- 详情联动
- 公众协作入口

但目前前端仍处于“高定制、持续迭代中”的状态，特别是 `PublicDuckPage.tsx` 的复杂度已经较高。下一位同事接手时，最重要的不是继续堆功能，而是：

- 先稳定交互
- 再拆组件
- 再接后端真实数据

