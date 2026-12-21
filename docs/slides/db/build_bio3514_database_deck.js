const path = require("node:path");
const pptxgen = require("pptxgenjs");

const ROOT = path.resolve(__dirname, "../../..");
const OUTPUT = path.join(__dirname, "bio3514-database-slides.pptx");
const ASSETS = path.join(__dirname, "assets");
const FONT_CN = "FangSong";
const FONT_LATIN = "Times New Roman";
const BODY = 14;
const TITLE = 36;
const C = {
  forest: "2D4A2B",
  deep: "14251B",
  ink: "1D2C23",
  sage: "7D8471",
  olive: "A4AC86",
  ivory: "FAF9F6",
  paper: "FFFEF9",
  fog: "EEF1E9",
  line: "D8DDD1",
  muted: "657067",
  amber: "A56A24",
  red: "8B3F36",
  white: "FFFFFF",
};

const pptx = new pptxgen();
pptx.layout = "LAYOUT_WIDE";
pptx.author = "鲁茸农布";
pptx.company = "上海交通大学";
pptx.subject = "BIO3514 数据库原理课程项目";
pptx.title = "TomatoTrace 温室番茄多源感知与证据溯源数据库";
pptx.lang = "zh-CN";
pptx.theme = {
  headFontFace: FONT_CN,
  bodyFontFace: FONT_CN,
  lang: "zh-CN",
};
pptx.defineSlideMaster({
  title: "DB_CONTENT",
  background: { color: C.ivory },
  objects: [
    {
      text: {
        text: "TomatoTrace / BIO3514",
        options: {
          x: 0.65,
          y: 7.05,
          w: 3.4,
          h: 0.18,
          fontFace: FONT_LATIN,
          fontSize: 9,
          color: C.muted,
          margin: 0,
        },
      },
    },
  ],
  slideNumber: {
    x: 12.3,
    y: 7.03,
    w: 0.35,
    h: 0.2,
    color: C.muted,
    fontFace: FONT_LATIN,
    fontSize: 9,
    align: "right",
    margin: 0,
  },
});

function runs(text, extra = {}) {
  const parts = String(text).match(/[A-Za-z0-9_.,:/%+×\-–—\s]+|[\u3400-\u9fff]+|./g) || [];
  return parts.map((part) => ({
    text: part,
    options: {
      ...extra,
      fontFace: /[A-Za-z0-9]/.test(part) ? FONT_LATIN : FONT_CN,
    },
  }));
}

function addText(slide, text, x, y, w, h, options = {}) {
  slide.addText(runs(text, options), {
    x,
    y,
    w,
    h,
    margin: 0,
    breakLine: false,
    fit: "shrink",
    valign: "mid",
    fontSize: BODY,
    color: C.ink,
    ...options,
  });
}

function addTitle(slide, title, subtitle = "", dark = false) {
  addText(slide, title, 0.7, 0.45, 11.9, 0.68, {
    fontSize: TITLE,
    bold: true,
    color: dark ? C.ivory : C.forest,
  });
  if (subtitle) {
    addText(slide, subtitle, 0.72, 1.15, 11.5, 0.4, {
      fontSize: 14,
      color: dark ? "C8D1C3" : C.muted,
    });
  }
}

function addCard(slide, x, y, w, h, fill = C.paper, line = C.line) {
  slide.addShape(pptx.ShapeType.rect, {
    x,
    y,
    w,
    h,
    fill: { color: fill },
    line: { color: line, width: 0.8 },
  });
}

function addSectionLabel(slide, text, x, y, color = C.forest) {
  const textWidth = Math.max(0.5, Math.min(4.2, 12.55 - x - 0.18));
  slide.addShape(pptx.ShapeType.ellipse, {
    x,
    y,
    w: 0.1,
    h: 0.1,
    fill: { color },
    line: { color, transparency: 100 },
  });
  addText(slide, text, x + 0.18, y - 0.08, textWidth, 0.3, {
    fontSize: BODY,
    bold: true,
    color,
  });
}

function addFooterNote(slide, text) {
  addText(slide, text, 0.7, 6.72, 11.5, 0.3, {
    fontSize: 11,
    color: C.muted,
  });
}

function addBulletRows(slide, items, x, y, width, rowHeight = 0.58) {
  items.forEach((item, index) => {
    const top = y + index * rowHeight;
    const textHeight = rowHeight - 0.02;
    const dotSize = 0.1;
    slide.addShape(pptx.ShapeType.ellipse, {
      x,
      y: top + (textHeight - dotSize) / 2,
      w: dotSize,
      h: dotSize,
      fill: { color: index === 0 ? C.forest : C.olive },
      line: { color: C.forest, transparency: 100 },
    });
    addText(slide, item, x + 0.2, top, width - 0.2, textHeight, {
      fontSize: BODY,
      color: C.ink,
    });
  });
}

function addMetric(slide, x, y, w, value, label, color = C.forest) {
  addCard(slide, x, y, w, 1.16, C.paper);
  addText(slide, value, x + 0.2, y + 0.12, w - 0.4, 0.52, {
    fontSize: 26,
    bold: true,
    color,
  });
  addText(slide, label, x + 0.2, y + 0.72, w - 0.4, 0.26, {
    fontSize: BODY,
    color: C.muted,
  });
}

function addPreparedImage(slide, fileName, x, y, w, h) {
  slide.addImage({
    path: path.join(ASSETS, fileName),
    x,
    y,
    w,
    h,
  });
}

function addProcessStep(slide, number, title, detail, x, y, w = 2.25) {
  addCard(slide, x, y, w, 1.25, C.paper);
  addText(slide, number, x + 0.16, y + 0.14, 0.38, 0.32, {
    fontSize: BODY,
    bold: true,
    color: C.amber,
  });
  addText(slide, title, x + 0.55, y + 0.12, w - 0.7, 0.34, {
    fontSize: 17,
    bold: true,
    color: C.forest,
  });
  addText(slide, detail, x + 0.16, y + 0.62, w - 0.32, 0.44, {
    fontSize: 11.5,
    color: C.muted,
  });
}

// 1. Title
{
  const slide = pptx.addSlide();
  slide.background = { color: C.deep };
  addPreparedImage(slide, "cover-plantdoc-032.png", 7.55, 0.15, 5.4, 7.2);
  slide.addShape(pptx.ShapeType.rect, {
    x: 0,
    y: 0,
    w: 7.55,
    h: 7.5,
    fill: { color: C.deep, transparency: 4 },
    line: { color: C.deep, transparency: 100 },
  });
  slide.addShape(pptx.ShapeType.rect, {
    x: 7.55,
    y: 5.65,
    w: 5.4,
    h: 1.7,
    fill: { color: C.deep, transparency: 10 },
    line: { color: C.deep, transparency: 100 },
  });
  addText(slide, "PLANTDOC-032 · 公共测试图像", 7.9, 5.86, 4.65, 0.32, {
    fontSize: 13,
    bold: true,
    color: C.olive,
  });
  addText(slide, "来源、许可与校验和可追溯", 7.9, 6.25, 4.65, 0.4, {
    fontSize: 20,
    bold: true,
    color: C.ivory,
  });
  addText(slide, "原始图像 ≠ 当前温室实拍", 7.9, 6.78, 4.65, 0.28, {
    fontSize: 12,
    color: "C8D2C4",
  });

  addText(slide, "TomatoTrace / 棚知", 0.78, 0.72, 5.8, 0.38, {
    fontSize: 17,
    bold: true,
    color: C.olive,
  });
  addText(slide, "温室番茄多源感知", 0.75, 1.28, 6.3, 0.76, {
    fontSize: 40,
    bold: true,
    color: C.ivory,
  });
  addText(slide, "与证据溯源数据库", 0.75, 2.08, 6.3, 0.76, {
    fontSize: 40,
    bold: true,
    color: C.ivory,
  });
  addText(slide, "BIO3514《数据库原理》课程项目", 0.8, 3.34, 6.0, 0.46, {
    fontSize: 20,
    color: "D7DED0",
  });
  addText(slide, "PostgreSQL 18.6 · 19 HTTP operations · 10 SQL queries", 0.8, 3.92, 6.0, 0.42, {
    fontSize: 14,
    color: C.olive,
  });
  addText(slide, "鲁茸农布 · 523434910013", 0.8, 6.45, 5.2, 0.32, {
    fontSize: 14,
    color: "BCC7B8",
  });
  addText(slide, "2026-12-21", 0.8, 6.78, 3.2, 0.24, {
    fontSize: 12.5,
    color: "BCC7B8",
  });

  slide.addNotes("大家好，我是鲁茸农布。温室收到一条通风建议时，我们需要知道：测的是哪个分区，读数是否完整，又是谁批准了风机申请？我的项目把这些问题落实到一套可查询、可追溯的数据库中。今天我会用一条湿度查询和一次纠错来说明设计。");
}

// 2. Users, questions, workflows
{
  const slide = pptx.addSlide("DB_CONTENT");
  addTitle(slide, "为谁解决什么问题", "两类用户面临同一个问题：这条建议依据什么，谁可以执行？");
  addCard(slide, 0.7, 1.65, 3.85, 1.15, C.paper);
  addSectionLabel(slide, "观测员", 0.98, 1.88, C.forest);
  addText(slide, "查看分区读数、图像和证据，不能批准设备申请", 0.98, 2.12, 3.25, 0.44, {
    fontSize: BODY,
  });
  addCard(slide, 0.7, 2.92, 3.85, 1.15, C.fog);
  addSectionLabel(slide, "管理员", 0.98, 3.15, C.amber);
  addText(slide, "查看导入批次，批准或拒绝申请，执行模拟动作", 0.98, 3.39, 3.25, 0.44, {
    fontSize: BODY,
  });

  addCard(slide, 4.85, 1.65, 7.75, 2.82, C.paper);
  addSectionLabel(slide, "六个核心业务问题", 5.12, 1.88, C.forest);
  const questions = [
    ["B1", "分区指标均值是多少？"],
    ["B2", "指定时间窗如何变化？"],
    ["B3", "最新图像与观察？"],
    ["B4", "建议用了哪些证据？"],
    ["B5", "纠错后如何追溯？"],
    ["B6", "哪些动作待处理？"],
  ];
  questions.forEach(([id, text], index) => {
    const x = 5.12 + (index % 2) * 3.65;
    const y = 2.26 + Math.floor(index / 2) * 0.66;
    addText(slide, id, x, y, 0.42, 0.28, { fontSize: 12, bold: true, color: C.amber });
    addText(slide, text, x + 0.48, y - 0.02, 2.88, 0.36, { fontSize: BODY });
  });

  const flows = [
    ["流程 1", "筛选分区 → 读取指标与图像 → 查看证据链"],
    ["流程 2", "提交纠错 → 新事件版本 → 旧证据 superseded"],
    ["流程 3", "创建动作 → 管理员批准 → 模拟执行与审计"],
  ];
  flows.forEach(([title, detail], index) => {
    const x = 0.7 + index * 4.05;
    addCard(slide, x, 4.75, 3.75, 1.25, index === 1 ? C.fog : C.paper);
    addText(slide, title, x + 0.2, 4.94, 1.1, 0.28, { fontSize: BODY, bold: true, color: C.forest });
    addText(slide, detail, x + 0.2, 5.30, 3.3, 0.48, { fontSize: BODY });
  });
  addFooterNote(slide, "观测员可以核查证据；审批权留给管理员。");
  slide.addNotes("系统面向两类人工用户。观测员负责查看分区、图像和证据，管理员才有权限批准申请。还有一个受限的服务角色，它可以按授权调用工具，但不能直接越过审批。整个过程围绕三个动作展开：读取事实、保存更正、审批操作。");
}

// 3. Data scope and provenance
{
  const slide = pptx.addSlide("DB_CONTENT");
  addTitle(slide, "数据从哪里来", "公共图像、模拟业务数据和整理后的知识片段分别登记来源。");
  addMetric(slide, 0.75, 1.65, 2.8, "96,768", "传感器读数 · 模拟");
  addMetric(slide, 3.78, 1.65, 2.8, "40", "PlantDoc 图像 · 公共");
  addMetric(slide, 6.81, 1.65, 2.8, "48", "知识片段 · 整理");
  addMetric(slide, 9.84, 1.65, 2.8, "40", "基础农事事件 · 模拟");
  addCard(slide, 0.75, 3.18, 5.9, 2.72, C.fog);
  addSectionLabel(slide, "来源与可追溯性", 1.03, 3.46, C.forest);
  addBulletRows(slide, [
    "PlantDoc 保存来源 URL、许可、尺寸与 SHA-256",
    "固定种子 20261102，14 天 × 5 分钟采样",
    "source_type 区分模拟、公共与派生记录",
    "重复导入同一快照保持幂等并输出批次报告",
  ], 1.03, 3.92, 4.95, 0.48);
  addPreparedImage(slide, "data-gallery.png", 6.9, 3.2, 5.55, 2.5);
  addFooterNote(slide, "公共图像来源：PlantDoc 测试集，CC BY 4.0。传感器数据由固定种子生成。");
  slide.addNotes("这里必须区分真实数据和模拟数据。四个分区各有六台设备，连续十四天每五分钟采样，二十四乘十四再乘二百八十八，正好是九万六千七百六十八条。四十张叶片图像来自 PlantDoc，不是温室实拍。知识片段是根据公开资料整理的教学摘要。");
}

// 4. Conceptual model
{
 const slide=pptx.addSlide('DB_CONTENT');
 addTitle(slide,'关系模型：23 张表与 3 个视图','分区把传感器观测、巡检会话和农事记录联系起来。');
 slide.addImage({path:path.join(ASSETS,'core.png'),x:.72,y:1.75,w:11.83,h:2.386});
 const info=[['观测','设备与采样时间共同标识一条读数。'],['纠错','一条原始事件最多有一个直接纠错后继。'],['审批','申请可关联同分区证据，最多执行一次。']];
 info.forEach(([key,detail],i)=>{const x=.78+4.03*i;addText(slide,key,x,4.52,3.54,.42,{bold:true,fontSize:21,color:C.forest});addText(slide,detail,x,5.08,3.52,.83,{fontSize:17});});
 addFooterNote(slide,'简图展示业务主线。完整 ER 图及 220 条字段记录见设计附件。');
  slide.addNotes("先看图中间的分区。一条路径从分区连接到设备和读数，另一条路径连接到会话和每次回答使用的证据版本。农事事件能指向它更正的前一条记录，部分唯一索引保证最多只有一个直接后继。申请可以不绑定证据；一旦绑定，复合外键要求证据与申请来自同一区域。执行表对申请号加唯一约束，防止一次申请产生多条执行记录。");
}
// 5. Normalization
{
 const slide=pptx.addSlide('DB_CONTENT');
 addTitle(slide,'核心关系满足第三范式（3NF）','按本项目声明的依赖，以下各决定因素都是候选键。');
 const data=[['关系表','候选键','由完整键决定的属性（节选）'],['zone','greenhouse_id, zone_code','name, crop_stage, source_type'],['device','zone_id, device_code','metric, unit, status'],['sensor_reading','device_id, observed_at','value, quality_flag, source_type'],['knowledge_chunk','document_id, chunk_index','section, content, search_tokens']];
 slide.addTable(data.map((row,i)=>row.map(t=>({text:t,options:{bold:i===0,fill:i===0?C.forest:(i%2?C.fog:C.paper),color:i===0?C.white:C.ink,fontFace:i===0?FONT_CN:FONT_LATIN}}))),{x:.74,y:1.79,w:11.82,h:3.26,colW:[2.68,4.5,4.64],rowH:.65,margin:[.06,.12,.06,.12],fontSize:16,border:{type:'solid',color:C.line,pt:.65},valign:'middle',autoPage:false});
 addText(slide,'读数表只存设备编号，不重复保存指标与单位。',.80,5.36,11.65,.42,{fontSize:20,bold:true,color:C.forest});
 addText(slide,'证据账本另存当时使用的 JSONB 快照，纠错时追加新版本，保留原始依据。',.80,5.99,11.6,.46,{fontSize:16});
  slide.addNotes("第三范式要求对每一个非平凡函数依赖，决定因素是超键，或者右侧属性是主属性。以读数为例，设备号本身不能确定某次湿度，还需要观测时间。组合起来就能确定读数和质量标记。指标、单位保存在设备表，不需要在九万多行中反复维护。证据里的 JSONB 是有意保存的历史快照：它要回答的是当时看到了什么，而不是今天的值。");
}


// 6. Import and evolution
{
  const slide = pptx.addSlide("DB_CONTENT");
  addTitle(slide, "导入、来源版本与模式演进", "写入前核对六个输入文件的长度与摘要，清单相同时复用已有批次。");
  const steps = [
    ["1", "读取", "manifest + SHA-256"],
    ["2", "解析", "字段映射与类型"],
    ["3", "校验", "唯一键与业务范围"],
    ["4", "写入", "事务与冲突处理"],
    ["5", "报告", "输入、成功与重复"],
  ];
  steps.forEach((step, index) => {
    addProcessStep(slide, step[0], step[1], step[2], 0.72 + index * 2.46, 1.72, 2.2);
    if (index < steps.length - 1) {
      slide.addShape(pptx.ShapeType.line, {
        x: 2.94 + index * 2.46,
        y: 2.32,
        w: 0.2,
        h: 0,
        line: { color: C.sage, width: 1.4, endArrowType: "triangle" },
      });
    }
  });
  addCard(slide, 0.75, 3.55, 5.75, 2.2, C.fog);
  addSectionLabel(slide, "幂等与失败策略", 1.02, 3.82, C.forest);
  addBulletRows(slide, [
    "同一 snapshot 重复导入返回已有批次",
    "摘要不一致时报告文件名并停止",
    "事务失败则回滚，修正后可重试",
  ], 1.02, 4.26, 4.95, 0.48);
  addCard(slide, 6.78, 3.55, 5.72, 2.2, C.paper);
  addSectionLabel(slide, "模式演进", 7.05, 3.82, C.amber);
  addBulletRows(slide, [
    "迁移 001–008 可从空库顺序重建",
    "证据版本以 (session_id, audit_version) 唯一",
    "旧事件与旧证据保留，不把历史数据改写为当前状态",
  ], 7.05, 4.26, 4.9, 0.48);
  addFooterNote(slide, "原始快照、人工整理数据与派生结果保持可区分；来源不可用时仍能重建核心功能。");
  slide.addNotes("重复导入时，系统先对照清单文件名和摘要。实测第二次初始化识别到了原批次，新增图片数为零。八次迁移中，第六次限制纠错分支，第八次把会话、证据和申请的分区一致性落实成复合外键。");
}

// 7. Q1: exact zone filter and window
{
 const slide=pptx.addSlide('DB_CONTENT');
 addTitle(slide,'东棚北区两天的平均湿度是多少？','Q1 按分区、指标和单位汇总。只对质量标记为 valid 的读数求均值。');
 addText(slide,'73.232%',.77,1.93,4.48,.88,{fontSize:48,bold:true,color:C.forest});
 addText(slide,'576 条有效记录，共 576 条',.80,2.95,4.6,.43,{fontSize:17,bold:true});
 addText(slide,'2026 年 10 月 31 日至 11 月 1 日，每 5 分钟采样一次。',.80,3.58,4.35,.96,{fontSize:17});
 addText(slide,'共返回 6 行，每个指标一行。',.80,4.89,4.5,.67,{fontSize:17,color:C.forest});
 addCard(slide,5.51,1.77,7.05,4.35,C.deep,C.deep);
 slide.addText(["SELECT d.metric, d.unit,", "       COUNT(*) AS valid_count,", "       ROUND(AVG(sr.value), 3) AS mean", "FROM sensor_reading sr", "JOIN device d ON d.id = sr.device_id", "WHERE d.zone_id = 'zone-east-north'", "  AND sr.observed_at BETWEEN :start AND :end", "  AND sr.quality_flag = 'valid'", "GROUP BY d.metric, d.unit", "ORDER BY d.metric;"].join('\n'),{x:5.82,y:1.97,w:6.59,h:3.92,fontFace:FONT_LATIN,fontSize:16,margin:0,color:C.ivory,paraSpaceAfter:3,align:'left'});
 addFooterNote(slide,'右侧节选有效读数聚合逻辑。完整 Q1 另用 FILTER 保留总数与极值，Q2–Q10 见报告第 7 章。');
  slide.addNotes("以东棚北区两天的湿度为例。SQL 先用设备号关联设备和读数，限定分区、时间，再选择有效记录，最后按指标和单位聚合。完整查询还保留总数，避免把缺失误当成零。两天一共五百七十六条有效读数，均值是百分之七十三点二三二。总览显示十四天均值，所以两个值不必一样。");
}


// 8. Workflows and transactions
{
  const slide = pptx.addSlide("DB_CONTENT");
  addTitle(slide, "核心业务流程与事务边界", "管理员批准后才能模拟执行。若第二步写入失败，事务撤回第一步。");
  const states = ["proposed", "validated", "approved", "simulated"];
  addSectionLabel(slide, "动作状态机", 0.78, 1.62, C.forest);
  states.forEach((state, index) => {
    const x = 0.78 + index * 2.05;
    addCard(slide, x, 2.05, 1.65, 0.52, index === 2 ? C.forest : C.fog);
    addText(slide, state, x + 0.08, 2.17, 1.49, 0.24, {
      fontSize: 11,
      bold: true,
      color: index === 2 ? C.ivory : C.ink,
      align: "center",
    });
    if (index < states.length - 1) {
      slide.addShape(pptx.ShapeType.line, {
        x: x + 1.67,
        y: 2.31,
        w: 0.34,
        h: 0,
        line: { color: C.sage, width: 1.4, endArrowType: "triangle" },
      });
    }
  });
  addText(slide,"仅模拟，未连接真实设备",9.35,2.04,3.1,.55,{fontSize:14,color:C.forest});
  const flows = [
    ["读取流程", "分区筛选 → 指标/图像 → 关联证据 → 详情"],
    ["写入流程", "创建动作申请 → 校验状态 → FOR UPDATE → 审批"],
    ["纠错流程", "填写纠正原因 → 新事件 v2 → 旧证据 superseded"],
  ];
  flows.forEach(([title, detail], index) => {
    const x = 0.78 + index * 4.05;
    addCard(slide, x, 3.08, 3.72, 1.48, index === 1 ? C.fog : C.paper);
    addText(slide, title, x + 0.22, 3.30, 1.4, 0.3, { fontSize: 17, bold: true, color: C.forest });
    addText(slide, detail, x + 0.22, 3.75, 3.18, 0.5, { fontSize: BODY });
  });
  addCard(slide, 0.78, 4.95, 11.75, 1.12, C.fog);
  addBulletRows(slide, [
    "两步写入失败时，第一步申请随事务回滚",
    "重复批准返回幂等结果并保留审计",
    "纠错不能改变原分区；触发器拒绝跨区改写",
  ], 1.05, 5.12, 10.8, 0.28);
  slide.addNotes("申请不会直接驱动设备。审批接口锁住申请行，检查角色和当前状态，写入批准人及审计记录。假如重复批准，返回已有状态。模拟执行也会检查批准状态。测试中我们先创建申请，再故意写入一条未批准的执行记录，第二步触发约束失败，回滚后第一条申请也不存在。");
}

// 9. Architecture and API
{
  const slide = pptx.addSlide("DB_CONTENT");
  addTitle(slide, "架构、API 与职责边界", "React 不直连数据库；Flask 执行业务与权限；PostgreSQL 是唯一权威存储");
  const architectureNodes = [
    [0.75, 2.05, 2.1, "React", "页面 · 筛选"],
    [3.45, 2.05, 2.3, "Nginx", "静态文件 + API 代理"],
    [6.35, 2.05, 2.55, "Waitress + Flask", "JWT · 校验 · 业务规则"],
    [9.55, 2.05, 2.95, "PostgreSQL 18.6", "约束 · 事务 · 索引"],
  ];
  architectureNodes.forEach(([x, y, w, title, detail]) => {
    const databaseNode = title === "PostgreSQL 18.6";
    addCard(slide, x, y, w, 1.35, databaseNode ? C.forest : C.paper, databaseNode ? C.forest : C.line);
    addText(slide, title, x + 0.18, y + 0.2, w - 0.36, 0.36, {
      fontSize: 17,
      bold: true,
      color: databaseNode ? C.ivory : C.forest,
    });
    addText(slide, detail, x + 0.18, y + 0.76, w - 0.36, 0.38, {
      fontSize: 11.5,
      color: databaseNode ? "D5DDCF" : C.muted,
    });
  });
  [2.92, 5.82, 8.97].forEach((x) => {
    slide.addShape(pptx.ShapeType.line, {
      x,
      y: 2.72,
      w: 0.38,
      h: 0,
      line: { color: C.sage, width: 1.6, endArrowType: "triangle" },
    });
  });
  addCard(slide, 0.75, 4.15, 3.55, 1.35, C.fog);
  addText(slide, "接口契约", 1.02, 4.37, 1.2, 0.3, { fontSize: 17, bold: true, color: C.forest });
  addText(slide, "OpenAPI、JSON 字段、状态码与权限示例", 1.02, 4.82, 2.95, 0.36, { fontSize: BODY });
  addCard(slide, 4.62, 4.15, 3.55, 1.35, C.fog);
  addText(slide, "一致性边界", 4.89, 4.37, 1.4, 0.3, { fontSize: 17, bold: true, color: C.forest });
  addText(slide, "动作审批与证据版本由数据库事务保证", 4.89, 4.82, 2.95, 0.36, { fontSize: BODY });
  addCard(slide, 8.49, 4.15, 4.0, 1.35, C.fog);
  addText(slide, "其他客户端", 8.76, 4.37, 1.4, 0.3, { fontSize: 17, bold: true, color: C.forest });
  addText(slide, "助手调用 API，导入脚本走维护连接", 8.76, 4.82, 3.35, 0.36, { fontSize: BODY });
  addText(slide, "19 个 HTTP 操作", 0.85, 6.38, 2.4, 0.32, { fontSize: BODY, bold: true, color: C.forest });
  addText(slide, "JWT 三角色", 4.85, 6.38, 2.2, 0.32, { fontSize: BODY, bold: true, color: C.forest });
  addText(slide, "分页 · 稳定排序 · 双筛选", 8.1, 6.38, 4.1, 0.32, { fontSize: BODY, bold: true, color: C.forest });
  addFooterNote(slide, "Nginx 转发请求。Flask 通过 psycopg 发送参数化 SQL，PostgreSQL 执行查询。");
  slide.addNotes("前端由 React 和 Vite 构建，浏览器访问 Nginx。它将 API 路径原样转发给 Waitress 承载的 Flask 服务。Flask 负责角色检查与输入校验，通过 psycopg 发出参数化 SQL。数据库执行查询，并在并发访问时保证约束与事务。离线导入脚本是另一条维护路径。");
}

// 10. UI and end-to-end flow
{
  const slide = pptx.addSlide("DB_CONTENT");
  addTitle(slide, "页面如何落到数据库", "筛选条件、详情、写入与错误状态都由 API 和数据库结果驱动");
  addPreparedImage(slide, "window.png", 0.72, 2.10, 6.2, 3.617);
  addCard(slide, 7.18, 1.62, 5.32, 4.8, C.fog);
  addSectionLabel(slide, "四类业务页面", 7.46, 1.92, C.forest);
  addBulletRows(slide, [
    "图像库：按来源和标签组合筛选",
    "详情页：查看图像来源与许可",
    "统计页：核对趋势、均值与缺测",
    "维护页：查批次、审批申请和纠错",
  ], 7.46, 2.36, 4.62, 0.76);
  addFooterNote(slide, "两天共 576 条，分两次请求读取，避免单次 500 条上限截断曲线。");
  slide.addNotes("左侧是实际页面。接口每次最多返回五百条，两天数据有五百七十六条，我们把曲线分两次按日读取，并让旁边的统计栏采用相同窗口。这样窗口末尾的七十六条就不会丢失。对象详情可以从图像列表进入，另有操作审批和导入批次查询页面。");
}

// 11. Verification and performance
{
  const slide = pptx.addSlide("DB_CONTENT");
  addTitle(slide, "正确性与性能证据", "真实测试、执行计划、分页边界、事务回滚与恢复核对");
  addMetric(slide, 0.75, 1.62, 2.8, "90", "Python 测试通过");
  addMetric(slide, 3.78, 1.62, 2.8, "9", "前端测试通过");
  addMetric(slide, 6.81, 1.62, 2.8, "19", "HTTP 操作");
  addMetric(slide, 9.84, 1.62, 2.8, "1/1", "live E2E 通过");
  slide.addChart(
    pptx.ChartType.bar,
    [{
      name: "执行时间",
      labels: ["传感器窗口聚合", "质量汇总"],
      values: [4.325, 20.893],
    }],
    {
      x: 0.82,
      y: 3.15,
      w: 5.95,
      h: 2.55,
      barDir: "bar",
      chartColors: [C.olive],
      showLegend: false,
      showTitle: true,
      title: "EXPLAIN (ANALYZE, BUFFERS) · ms",
      titleFontFace: FONT_LATIN,
      titleFontSize: 14,
      titleColor: C.ink,
      showValue: true,
      dataLabelFormatCode: "0.000",
      dataLabelPosition: "outEnd",
      dataLabelFontFace: FONT_LATIN,
      dataLabelFontSize: 10,
      catAxisLabelFontFace: FONT_CN,
      valAxisLabelFontFace: FONT_LATIN,
      catAxisLabelFontSize: 10,
      valAxisLabelFontSize: 9.5,
      valGridLine: { color: "DDE2D8", size: 0.5 },
      catGridLine: { style: "none" },
    },
  );
  addCard(slide, 7.05, 3.15, 5.45, 2.65, C.fog);
  addSectionLabel(slide, "验证覆盖", 7.35, 3.45, C.forest);
  addBulletRows(slide, [
    "重复时间戳、图像哈希和导入快照被唯一约束处理",
    "NULL、0、缺测、离线和冲突保持不同语义",
    "重复审批幂等；非法状态与跨区纠错被拒绝",
    "备份恢复后核心行数与代表性查询一致",
  ], 7.35, 3.92, 4.75, 0.44);
  addFooterNote(slide, "柱图来自 11 月留存的执行计划，单位为毫秒。联调单独运行，不重复计入 90 项测试。");
  slide.addNotes("这次有九十项 Python 常规测试和九项前端测试通过。实时 HTTP 测试单独运行，通过了一项。左边是此前留存的两份执行计划，窗口查询只扫描目标时间段，而质量汇总需要检查全部采样记录。两者任务不同，所以不能用这两个时间直接推出索引加速倍数。恢复验证则额外核对了十条查询。");
}

// 12. Results, limits, contribution
{
  const slide = pptx.addSlide();
  slide.background = { color: C.deep };
  addTitle(slide, "结果、局限与个人贡献", "数据库是权威事实层，界面和模型都只是受控客户端", true);
  addCard(slide, 0.75, 1.72, 3.72, 3.95, "1B2E22", "3A5039");
  addCard(slide, 4.8, 1.72, 3.72, 3.95, "1B2E22", "3A5039");
  addCard(slide, 8.85, 1.72, 3.72, 3.95, "1B2E22", "3A5039");
  addSectionLabel(slide, "已完成", 1.05, 2.03, C.olive);
  addText(slide, "数据 · API\n页面 · 恢复", 1.05, 2.5, 2.7, 0.95, {
    fontSize: 25,
    bold: true,
    color: C.ivory,
  });
  addText(slide, "10 条 SQL 已核验，初始快照与恢复库的结果行数一致。", 1.05, 3.72, 2.75, 0.82, {
    fontSize: BODY,
    color: "C8D2C4",
  });
  addSectionLabel(slide, "局限", 5.1, 2.03, C.olive);
  addText(slide, "单机 · 模拟\n明确边界", 5.1, 2.5, 2.7, 0.95, {
    fontSize: 25,
    bold: true,
    color: C.ivory,
  });
  addText(slide, "未测试分布式部署；传感器与动作是模拟数据；公共图像不是本温室实拍", 5.1, 3.72, 2.75, 0.9, {
    fontSize: BODY,
    color: "C8D2C4",
  });
  addSectionLabel(slide, "个人贡献", 9.15, 2.03, C.olive);
  addText(slide, "独立实现\n完整闭环", 9.15, 2.5, 2.7, 0.95, {
    fontSize: 25,
    bold: true,
    color: C.ivory,
  });
  addText(slide, "模型、导入、查询、后端、React、测试、部署、报告与 Slides 均由本人完成", 9.15, 3.72, 2.8, 0.95, {
    fontSize: BODY,
    color: "C8D2C4",
  });
  addText(slide, "现场演示：组合筛选 → 详情与证据 → 写入与权限 → 重复/非法请求 → 恢复证据", 0.95, 5.95, 11.25, 0.4, {
    fontSize: BODY,
    color: "D5DDCF",
    align: "center",
  });

  slide.addNotes("这是一人项目，我负责建模、数据库脚本、接口、前端、验证和演示材料。生成式 AI 辅助检查和编辑，结果通过数据库与网页实测核验。系统目前只验证了单机环境，不控制真实设备，也不把公开图像的观察当成临床或农艺诊断。");
}

// 13. Deployment
{
 const slide=pptx.addSlide('DB_CONTENT');
 addTitle(slide,'本机部署与现场演示','先验证数据库与接口，再演示查询、权限和纠错。无需公网服务器。');
 const steps=[['01','准备数据','安装依赖并构建前端，启动课程专用的 PostgreSQL，执行初始化脚本。'],['02','启动服务','Waitress 在 8000 端口启动 Flask。Nginx 在 8080 端口提供网页并转发接口请求。'],['03','验证操作','登录后筛选图像、创建风机申请，先验证观测员被拒，再切换管理员批准并模拟。']];
 steps.forEach(([num,t,body],i)=>{const y=1.86+i*1.03;addText(slide,num,.81,y,.66,.47,{fontSize:18,bold:true,color:C.amber});addText(slide,t,1.52,y,2.06,.47,{fontSize:19,bold:true,color:C.forest});addText(slide,body,3.8,y-.06,8.48,.67,{fontSize:16});});
 addText(slide,'本机入口  http://127.0.0.1:8080',.80,5.25,11.75,.48,{fontSize:22,color:C.forest,bold:true});
 addText(slide,'源码：tomato-trace-source.zip     版本：v1.2.0-bio3514     固定提交号：见 RELEASE.json',.80,5.97,11.87,.48,{fontSize:15,color:C.ink});
 addFooterNote(slide,'依赖、启动和恢复命令见 README。备用演示视频时长 2 分 16 秒。');
  slide.addNotes("现场采用原生部署。数据库、Waitress 和 Nginx 提前启动，浏览器只需访问本机的八零八零端口。复现从源码归档开始，先安装依赖并构建前端，初始化数据库后再启动服务。演示时我会以观测员和管理员依次操作同一条申请，并展示一条纠错前后的记录。");
}
// 14. Sources
{
 const slide=pptx.addSlide('DB_CONTENT');
 addTitle(slide,'数据来源与参考资料','图片来自公开数据集，温室读数和设备操作是模拟数据。');
 const refs=[['PlantDoc 测试集（CC BY 4.0）','https://github.com/pratikkayal/PlantDoc-Dataset'],['PostgreSQL 18 文档','https://www.postgresql.org/docs/18/'],['Flask-RESTful 接口文档','https://flask-restful.readthedocs.io/'],['React 官方文档','https://react.dev/'],['Nginx 反向代理','https://nginx.org/en/docs/http/ngx_http_proxy_module.html'],['加州大学番茄病虫害指南','https://ipm.ucanr.edu/agriculture/tomato/'],['宾州州立大学番茄栽培资料','https://extension.psu.edu/tomatoes']];
 refs.forEach(([t,u],i)=>{const y=1.76+i*.65;addText(slide,t,.81,y,4.52,.40,{fontSize:16,bold:true,color:C.forest});slide.addText(u,{x:5.22,y,w:7.3,h:.4,fontSize:14.5,margin:0,fontFace:FONT_LATIN,color:C.ink,hyperlink:{url:u}})});
 addFooterNote(slide,'每张图像的原始路径、许可、版本与校验值见 data/raw/plantdoc/manifest.csv。');
  slide.addNotes("这里列出图像、数据库、开发框架以及农业知识来源。图像可以根据清单追溯到公开文件，完整资料见报告末页。下面进入现场操作。");
}

pptx.writeFile({ fileName: OUTPUT }).then(() => {
  process.stdout.write(`${OUTPUT}\n`);
});
