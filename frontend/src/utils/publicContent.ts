import type { DuckTimelineItem } from "../DuckEventTimeline";

export const heroMetricHighlights = [
  { value: "2 万余只", label: "冲走数量", note: "暴雨中被洪水冲散，仍在持续搜寻" },
  { value: "超 70 万元", label: "直接损失", note: "3 万余只麻鸭中大批即将出栏个体受损" }
];

export const heroMetricFacts = [
  { label: "发生时间", value: "2026 年 5 月 26 日凌晨" },
  { label: "当前状态", value: "跨区域联合搜寻中" }
];

export const searchStatus = [
  { label: "下游最远线索", value: "池州约 360 公里", note: "5 月 29 日 15:30" },
  { label: "关键目击", value: "幸福湾朱家河", note: "5 月 29 日中午" },
  { label: "已找回", value: "2000 余只", note: "截至 5 月 28 日" },
  { label: "事件起点", value: "东西湖柏泉街道", note: "5 月 26 日凌晨" }
];

export const searchFocus = [
  "沿府澴河、汉北河和长江沿线出现的大规模麻鸭聚集点。",
  "桥墩背水区、滩涂、芦苇荡、回水湾等可能停留区域。",
  "带有时间、位置、照片或视频的现场目击信息。"
];

export const methodCards = [
  {
    title: "时间线校准",
    detail: "先用新华社等公开报道确认时间节点、地点锚点和搜寻进展，避免页面变成碎片化传闻集合。"
  },
  {
    title: "公众线索汇聚",
    detail: "把群众目击、无人机画面、沿河照片和地点描述转成可筛选、可复核的线索卡片。"
  },
  {
    title: "人工核验发布",
    detail: "疑似区域不会直接被当成事实展示，只有经过人工判断和后续核验，才会升级为高可信线索。"
  }
];

export const eventTimeline: DuckTimelineItem[] = [
  {
    id: "duck_timeline_09",
    time: "5 月 31 日 - 6 月 1 日",
    title: "事件持续登上热搜，理赔与救助同步推进",
    detail: "新华社等权威媒体持续跟进，农业保险理赔小组已联系黄胜利，将进行预赔付和灾后救助补偿。",
    relatedEventIds: ["evt_duck_recovered", "evt_duck_happy_bay"]
  },
  {
    id: "duck_timeline_08",
    time: "5 月 30 日",
    title: "鸭群已漂流 4 天，鄂州湾子湖再现新线索",
    detail: "三位村民反映在鄂州湾子湖附近看到成群麻鸭，黄胜利前往现场查证，搜寻范围继续扩大。",
    relatedEventIds: ["evt_duck_reed_bed", "evt_duck_bridge_backwater", "evt_duck_recovered"]
  },
  {
    id: "duck_timeline_07",
    time: "5 月 29 日 15:30",
    title: "安徽池州出现下游 360 公里外落单鸭",
    detail: "池州市贵池区长江江段巡护队员张明浩发现一只落单鸭子并留存影像，说明线索外扩到更远下游。",
    relatedEventIds: ["evt_duck_chizhou_single"]
  },
  {
    id: "duck_timeline_06",
    time: "5 月 29 日中午",
    title: "幸福湾朱家河出现关键目击锚点",
    detail: "武汉市民邝先生在长江新区幸福湾朱家河水域发现成群疑似走失麻鸭，并用无人机拍下关键画面。",
    relatedEventIds: ["evt_duck_happy_bay"]
  },
  {
    id: "duck_timeline_05",
    time: "5 月 28 日",
    title: "已找回 2000 余只，媒体确认鸭主人身份",
    detail: "媒体找到黄胜利并确认事件背景；截至当天已找回 2000 余只麻鸭，黄胜利因操劳过度发烧卧床。",
    relatedEventIds: ["evt_duck_recovered"]
  },
  {
    id: "duck_timeline_04",
    time: "5 月 27 日",
    title: "漂流鸭群视频网上传播，引发广泛关注",
    detail: "视频扩散后，事件从地方突发事故演变为全国性公共关注话题，公众线索开始迅速积累。",
    relatedEventIds: ["evt_duck_origin", "evt_duck_happy_bay"]
  },
  {
    id: "duck_timeline_03",
    time: "5 月 26 日下午",
    title: "府河大桥附近出现成群漂流麻鸭",
    detail: "市民在府河大桥附近拍到大批鸭子在湍急水流中漂流，成为公众最早看到的直观扩散画面。",
    relatedEventIds: ["evt_duck_bridge_backwater"]
  },
  {
    id: "duck_timeline_02",
    time: "5 月 26 日上午 9 时",
    title: "黄胜利下水抢救，被多方合力救起",
    detail: "黄胜利为抢救鸭子被困水中，后被消防、公安和村民联手救起，事件开始进入应急救援视野。",
    relatedEventIds: ["evt_duck_origin"]
  },
  {
    id: "duck_timeline_01",
    time: "5 月 26 日凌晨",
    title: "暴雨冲垮鸭棚，鸭群被洪水冲散",
    detail: "武汉遭遇短时强降雨，府澴河水位暴涨并超警戒线 2.2 米，黄胜利养殖场鸭棚被洪水淹没。",
    relatedEventIds: ["evt_duck_origin"]
  }
];

export type FaqItem = {
  question: string;
  answer: string;
};

export const faqItems: FaqItem[] = [
  {
    question: "这张地图的信息从哪里来？",
    answer:
      "页面整合公开报道、群众目击、水域位置描述和人工判断后的结构化线索。地图不是单一来源，而是把多类信息转成可浏览、可复核的线索点。"
  },
  {
    question: "为什么有的线索标记为“待核验”？",
    answer:
      "待核验表示它已经进入线索池，但还没有经过足够的交叉验证。这样做是为了区分“有人报告过”与“已经基本确认”这两类信息。"
  },
  {
    question: "地图上的点是不是鸭群的实时位置？",
    answer:
      "不是。地图上的点代表事件起点、目击线索、疑似滞留区或回收进展，是帮助理解空间分布的线索锚点，不等于实时追踪定位。"
  },
  {
    question: "如果我发现疑似鸭群，应该怎么做？",
    answer:
      "优先记录具体地点、发现时间、鸭群规模，以及是否有照片、视频或无人机画面；如果条件允许，再通过页面提交线索补充给我们。"
  },
  {
    question: "提交线索时最重要的信息是什么？",
    answer:
      "最重要的是时间、地点和描述。若能提供图片链接、数量估计、周边水域环境和可回访联系方式，会显著提升线索的可核验性。"
  },
  {
    question: "为什么有些区域显示为疑似滞留区？",
    answer:
      "疑似滞留区通常是根据水流变缓、地形遮蔽、回水湾、芦苇荡或桥墩背水区等特征推断出来的高概率停留区域，用于指导优先搜索。"
  }
];
