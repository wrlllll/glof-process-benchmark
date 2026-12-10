import React from "react";

import {
  DataComponent,
  DataTable,
  EvidenceChart,
  Section,
  SectionHeader,
  useDataApp,
  useDashboardTabs,
} from "../../data-app-public.jsx";
import processOverview from "../assets/process-overview.png";
import topographicComparison from "../assets/topographic-comparison.png";
import rasterAblation from "../assets/raster-ablation.png";
import massEntryViewer from "../assets/mass-entry-viewer.html?raw";
import processViewer from "../assets/process-viewer.html?raw";
import topographicViewer from "../assets/topographic-viewer.html?raw";
import tshoRolpaViewer from "../assets/tsho-rolpa-viewer.html?raw";
import "./dashboard.css";

const tabs = [
  { id: "research", label: "研究总览", filterIds: [] },
  { id: "simulation", label: "全过程仿真", filterIds: [] },
  { id: "contents", label: "研究内容", filterIds: [] },
  { id: "evidence", label: "评测证据", filterIds: [] },
];

const stageColors = ["#177d78", "#238a62", "#2773b8", "#b66a2c", "#a33f55"];
const simulationAssets = { mass: massEntryViewer, process: processViewer, pde: topographicViewer, reference: tshoRolpaViewer };
const benchmarkSpec = {
  type: "bar", x: "version", y: "samples", showXAxisLabel: false,
  showYAxisLabel: false, showLegend: false, startAtZero: true,
  colors: { samples: "var(--chart-1)" },
};
const arrivalSpec = {
  type: "horizontalBar", x: "label", y: "arrivalMaeS",
  showXAxisLabel: false, yLabel: "到达时间 MAE (s)", showYAxisLabel: true,
  showLegend: false, startAtZero: true, valueDecimals: 4,
  colors: { arrivalMaeS: "var(--chart-2)" },
};

function ProcessExplorer({ rows, onOpenSimulation }) {
  const [selectedId, setSelectedId] = React.useState("P2");
  const selected = rows.find((row) => row.stage === selectedId) ?? rows[0];
  return <div className="process-explorer" data-reviewed-rows>
    <div className="process-chain" role="tablist" aria-label="P0到P4全过程">
      {rows.map((row, index) => <React.Fragment key={row.stage}>
        <button type="button" role="tab" aria-selected={row.stage === selected.stage}
          className="process-node" style={{ "--stage-color": stageColors[index] }}
          onClick={() => setSelectedId(row.stage)}>
          <span>{row.stage}</span><strong>{row.name}</strong><small>{row.question}</small>
        </button>
        {index < rows.length - 1 && <span className="process-link" aria-hidden="true"><i />→</span>}
      </React.Fragment>)}
    </div>
    <div className="process-detail" style={{ "--stage-color": stageColors[selected.order] }}>
      <div className="process-detail-main">
        <span>{selected.stage} · 当前方法</span><h3>{selected.method}</h3>
        <p>{selected.currentRole}</p>
        <button type="button" onClick={onOpenSimulation}>进入全过程播放器</button>
      </div>
      <dl>
        <div><dt>输入</dt><dd>{selected.inputs}</dd></div>
        <div><dt>输出</dt><dd>{selected.outputs}</dd></div>
        <div><dt>边界</dt><dd>{selected.limitation}</dd></div>
      </dl>
    </div>
  </div>;
}

function ThesisLogic({ rows }) {
  return <div className="thesis-logic" data-reviewed-rows>
    {rows.map((row, index) => <React.Fragment key={row.contentId}>
      <article><span>{row.contentId}</span><strong>{row.title}</strong><p>{row.contribution}</p></article>
      {index < rows.length - 1 && <div className="logic-arrow" aria-hidden="true">→</div>}
    </React.Fragment>)}
  </div>;
}

function ResearchTab({ shell }) {
  const stages = shell.reviewedRows("process_stages", ["order"]);
  const contents = shell.reviewedRows("research_content", ["order"]);
  return <>
    <SectionHeader id="research-title" as="h1" title="我们在研究什么" />
    <div className="research-thesis">
      <span>博士研究主线</span>
      <h2>研究模型怎样连接局部灾害链阶段，以及错误如何传播</h2>
      <p>P0—P4提供实验设施；局部链Benchmark与独立、接续、纠正对照形成研究核心。R012已启动契约与接口核查，标签资格和实际输入包未完成，尚无正式跨阶段模型结果。</p>
    </div>
    <Section id="process-section" title="灾害全过程" spacing="section">
      <DataComponent variant="card" id="process-chain" queryId="process_stages" kind="custom"
        title="P0—P4 过程链" description="点击阶段查看它解决的问题、输入输出、当前方法与适用边界。"
        displayRows={stages} sourceRows={stages}>
        <ProcessExplorer rows={stages} onOpenSimulation={() => shell.exploreDashboard?.("simulation", {})} />
      </DataComponent>
    </Section>
    <Section id="thesis-logic-section" title="研究内容如何连接" spacing="section">
      <DataComponent variant="plain" id="thesis-logic" queryId="research_content" kind="custom"
        title="研究内容逻辑" displayRows={contents} sourceRows={contents}>
        <ThesisLogic rows={contents} />
      </DataComponent>
    </Section>
    <div className="simulation-callout">
      <img src={processOverview} alt="P0到P4全过程仿真总览" />
      <div><span>已经可以直接观察</span><h2>191帧 P0—P4 同步全过程</h2>
        <p>查看质量体边界、涌浪、湖内传播、坝顶漫流和侵蚀响应如何沿同一时间轴变化。</p>
        <button type="button" onClick={() => shell.exploreDashboard?.("simulation", {})}>打开全过程仿真</button>
      </div>
    </div>
  </>;
}

function SimulationWorkspace({ rows }) {
  const [selectedId, setSelectedId] = React.useState("mass");
  const selected = rows.find((row) => row.id === selectedId) ?? rows[0];
  return <div className="simulation-workspace" data-reviewed-rows>
    <nav className="simulation-selector" aria-label="选择仿真查看器">
      {rows.map((row) => <button type="button" key={row.id} aria-pressed={row.id === selected.id}
        onClick={() => setSelectedId(row.id)}>
        <span>{row.kind}</span><strong>{row.title}</strong><small>{row.frames}</small>
      </button>)}
    </nav>
    <div className="simulation-stage">
      <div className="simulation-stage-head">
        <div><span>{selected.kind} · {selected.frames}</span><h2>{selected.title}</h2></div>
        <p>{selected.coverage}</p>
      </div>
      <iframe key={selected.id} srcDoc={simulationAssets[selected.id]} title={selected.title}
        loading="eager" allowFullScreen />
      <div className="simulation-caption"><p><strong>你在观察：</strong>{selected.meaning}</p>
        <p><strong>解释边界：</strong>{selected.boundary}</p></div>
    </div>
  </div>;
}

function SimulationTab({ shell }) {
  const simulations = shell.reviewedRows("simulations", ["id"]);
  const stages = shell.reviewedRows("process_stages", ["order"]);
  return <>
    <SectionHeader id="simulation-title" as="h1" title="全过程仿真" />
    <p className="page-intro">这里展示的是实际已生成的仿真与参考查看器。播放器内部可拖动时间、播放帧并观察过程变量。</p>
    <DataComponent variant="plain" id="simulation-workspace" queryId="simulations" kind="custom"
      title="仿真工作区" displayRows={simulations} sourceRows={simulations}>
      <SimulationWorkspace rows={simulations} />
    </DataComponent>
    <Section id="simulation-semantics" title="四个查看器分别代表什么" spacing="section">
      <div className="simulation-meaning-grid">
        <article><span>入湖原型</span><strong>回答“质量体如何进入湖中”</strong><p>可调质量体沿坡运动并形成排水和动量代理；当前只解决直观观察，不作为定量涌浪模型。</p></article>
        <article><span>全过程</span><strong>回答“流程如何连接”</strong><p>P0—P4弱耦合链在统一时间轴上连续驱动，适合观察状态、接口与反事实。</p></article>
        <article><span>二维物理场</span><strong>回答“P2是否真的在算空间场”</strong><p>动画绑定SWE2D求解网格，显示bathymetry、自由面与速度，不是示意动画。</p></article>
        <article><span>参考案例</span><strong>回答“真实数据长什么样”</strong><p>Tsho Rolpa开放测深和过程线用于数据接入与held-out设计，尚不是完整场址模拟。</p></article>
      </div>
    </Section>
    <DataComponent variant="card" id="process-detail" queryId="process_stages" kind="table"
      title="P0—P4方法与输出" displayRows={stages} sourceRows={stages}>
      <DataTable rows={stages} rowKey="stage" searchable={false} caption="P0到P4方法与输出"
        columns={[{ field: "stage", label: "阶段" }, { field: "name", label: "过程" },
          { field: "method", label: "当前方法" }, { field: "outputs", label: "核心输出" },
          { field: "limitation", label: "解释边界" }]} />
    </DataComponent>
  </>;
}

function ResearchContents({ rows, onOpenSimulation, onOpenEvidence }) {
  return <div className="content-stack" data-reviewed-rows>
    {rows.map((row) => <article key={row.contentId}>
      <div className="content-index"><span>{row.contentId}</span><b>{String(row.order).padStart(2, "0")}</b></div>
      <div className="content-body"><h2>{row.title}</h2><h3>{row.coreQuestion}</h3><p>{row.work}</p>
        <div className="content-contribution"><span>贡献 / 创新点</span><p>{row.contribution}</p></div>
        <small>主要产物：{row.deliverable}</small></div>
    </article>)}
    <div className="content-actions"><button type="button" onClick={onOpenSimulation}>查看仿真</button>
      <button type="button" onClick={onOpenEvidence}>查看评测证据</button></div>
  </div>;
}

function ContentsTab({ shell }) {
  const contents = shell.reviewedRows("research_content", ["order"]);
  return <>
    <SectionHeader id="contents-title" as="h1" title="研究内容" />
    <p className="page-intro">三部分沿证据链连接：P0—P4底座提供过程与标签，Benchmark检验任务有效性，模型评测给出能力剖面与过程诊断。</p>
    <DataComponent variant="plain" id="research-contents" queryId="research_content" kind="custom"
      title="研究内容与贡献" displayRows={contents} sourceRows={contents}>
      <ResearchContents rows={contents} onOpenSimulation={() => shell.exploreDashboard?.("simulation", {})}
        onOpenEvidence={() => shell.exploreDashboard?.("evidence", {})} />
    </DataComponent>
  </>;
}

function ResultTable({ id, title, queryId, rows }) {
  return <DataComponent variant="card" id={id} queryId={queryId} kind="table" title={title}
    displayRows={rows} sourceRows={rows}>
    <DataTable rows={rows} rowKey="variant" searchable={false} caption={title} columns={[
      { field: "label", label: "输入设置" },
      { field: "peakMaeM", label: "峰值 MAE (m)", renderCell: (value) => Number(value).toFixed(6) },
      { field: "arrivalMaeS", label: "到达 MAE (s)", renderCell: (value) => Number(value).toFixed(4) },
      { field: "transmissionF1", label: "透射 F1", renderCell: (value) => Number(value).toFixed(3) },
    ]} />
  </DataComponent>;
}

function EvidenceTab({ shell }) {
  const r033 = shell.reviewedRows("r033", ["variant"]);
  const r034 = shell.reviewedRows("r034", ["variant"]);
  const benchmarks = shell.reviewedRows("benchmarks", ["runId"]);
  return <>
    <SectionHeader id="evidence-title" as="h1" title="评测证据" />
    <p className="page-intro">不是展示“最好看的结果”，而是检查任务是否真正需要空间、地形和时间信息，以及当前结论能说到哪里。</p>
    <div className="evidence-hero"><img src={rasterAblation} alt="R034栅格遮蔽结果" />
      <div><span>当前最重要的负结果</span><h2>动态必要，但bathymetry尚未显示为必要模态</h2>
        <p>这意味着当前任务仍可利用末帧传播状态捷径。下一版先做早截止和地形成对反事实，再运行多模态模型。</p></div></div>
    <Section columns={2} id="ablation-charts" title="到达时间误差" spacing="section">
      <EvidenceChart id="r033-ablation" queryId="r033" title="R033 · 工程特征消融"
        description="源区几何改善到达预测，完整工程空间特征出现小样本过拟合。"
        spec={arrivalSpec} rows={r033} sourceRows={r033} height={300} />
      <EvidenceChart id="r034-ablation" queryId="r034" title="R034 · 原始栅格遮蔽"
        description="遮蔽动态显著恶化；遮蔽地形没有稳定恶化。"
        spec={{ ...arrivalSpec, colors: { arrivalMaeS: "var(--chart-4)" } }} rows={r034} sourceRows={r034} height={300} />
    </Section>
    <Section columns={2} id="ablation-tables" title="精确指标" spacing="continuation">
      <ResultTable id="r033-result-table" title="R033 测试指标" queryId="r033" rows={r033} />
      <ResultTable id="r034-result-table" title="R034 测试指标" queryId="r034" rows={r034} />
    </Section>
    <EvidenceChart id="benchmark-growth" queryId="benchmarks" title="Benchmark规模演进"
      description="从结构化过程任务逐步扩展到空间场、跨地形任务与栅格审计。"
      spec={benchmarkSpec} rows={benchmarks} sourceRows={benchmarks} height={280} />
  </>;
}

export function DashboardContent({ initialView = {} }) {
  const shell = useDataApp();
  const { activeTabId } = useDashboardTabs(tabs);
  const tab = initialView.tab ?? (tabs.some((item) => item.id === activeTabId) ? activeTabId : "research");
  return <article className="page research-app">
    {tab === "research" && <ResearchTab shell={shell} />}
    {tab === "simulation" && <SimulationTab shell={shell} />}
    {tab === "contents" && <ContentsTab shell={shell} />}
    {tab === "evidence" && <EvidenceTab shell={shell} />}
  </article>;
}
