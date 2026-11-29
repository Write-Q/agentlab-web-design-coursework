"use strict";

// 仅把模型生成的模拟过程画成时间线；不会执行其中描述的工具。
const demoGoals = {
  knowledge: "帮我根据一份示例活动手册，整理旧书交换的参与规则。",
  action: "帮我安排周末一天的活动。",
  collaboration: "帮我筹备一次读书分享会。",
  improvement: "我想学Python，帮我安排一下。"
};
const flowPhases = {
  understand: ["理解需求", "已有信息", "整理结果"],
  clarify: ["模拟澄清", "还缺少什么", "模型提出的问题"],
  user_reply: ["假设用户补充 · 模拟", "模拟回答的问题", "假设回复，不是真实用户信息"],
  context: ["整理上下文", "可用信息", "提供给模型的信息"],
  memory: ["记忆读写 · 模拟", "相关任务与偏好", "示例记忆的读取或保存"],
  plan: ["思考与规划", "目标与条件", "准备执行的计划"],
  think: ["思考下一步", "当前信息", "准备做什么"],
  tool_call: ["调用工具 · 模拟", "传入参数", "发出的请求"],
  rag: ["RAG 检索 · 模拟", "检索条件", "命中的示例资料"],
  tool_result: ["工具返回 · 模拟", "对应请求", "返回内容"],
  reflect: ["根据反馈调整", "收到的反馈", "怎样调整"],
  collaborate: ["角色协作 · 模拟", "交接的信息", "模拟角色的产物"],
  improve: ["复盘与改进 · 模拟", "已有过程与问题", "后续改进建议"],
  verify: ["核对条件", "要检查什么", "检查结论"],
  answer: ["给出结果", "结果依据", "本例模拟结果"]
};
let demoHistory = [];
let demoTurns = [];
let demoBusy = false;
let pendingGoal = "";
let requestError = "";
const demoInput = document.getElementById("mechanism-goal");
const demoButton = document.getElementById("mechanism-generate");
const demoStatus = document.getElementById("mechanism-status");
const newTopicButton = document.getElementById("mechanism-new-topic");
const topicButtons = document.querySelectorAll("[data-demo-topic]");

function flowText(tag, className, value) {
  const element = document.createElement(tag);
  element.className = className;
  element.textContent = value;
  return element;
}

function addFlowField(host, label, text) {
  const field = document.createElement("div");
  field.append(flowText("dt", "", label), flowText("dd", "", text));
  host.append(field);
}

function renderCoverage(rows, turnNumber, previousSteps) {
  const coverage = document.createElement("section");
  coverage.className = "flow-coverage";
  coverage.append(
    flowText("h3", "", "全体系对照 · 12项已说明"),
    flowText("p", "coverage-caption", "逐项区分：流程中已模拟、本例不需要、系统扩展。没有参与本例的机制也有具体说明。")
  );

  const table = document.createElement("table");
  table.className = "coverage-table";
  table.append(flowText("caption", "visually-hidden", "本例的十二项机制与步骤对应"));
  const headings = table.createTHead().insertRow();
  for (const label of ["机制", "本例状态", "如何体现 / 为什么未用"]) {
    const th = flowText("th", "", label);
    th.scope = "col";
    headings.append(th);
  }

  const body = table.createTBody();
  const labels = {demonstrated: "流程中已模拟", not_needed: "本例不需要", extension: "属于系统扩展"};
  for (const row of rows) {
    const tr = body.insertRow();
    tr.dataset.mechanism = row.id;
    const title = flowText("th", "", "");
    title.scope = "row";
    const link = flowText("a", "", row.title);
    link.href = "context.html#" + row.concept;
    title.append(link);

    const note = flowText("td", "", row.note);
    const refs = flowText("span", "coverage-refs", "");
    for (const stepNumber of row.step_numbers) {
      const anchor = flowText("a", "", "第" + (previousSteps + stepNumber) + "步");
      anchor.href = "#flow-step-" + turnNumber + "-" + stepNumber;
      refs.append(anchor);
    }
    note.append(refs);
    tr.append(title, flowText("td", "coverage-state is-" + row.status, labels[row.status]), note);
  }

  coverage.append(table);
  return coverage;
}

function renderFlow() {
  const host = document.getElementById("flow-records");
  host.replaceChildren();
  document.getElementById("flow-welcome").hidden = Boolean(demoTurns.length || pendingGoal);
  let number = 0;
  for (const [turnIndex, turn] of demoTurns.entries()) {
    const turnStart = number;
    const section = document.createElement("section");
    section.className = "flow-turn";
    section.append(flowText("p", "flow-user", "你：" + turn.goal));
    const list = document.createElement("ol");
    list.className = "flow-timeline";
    for (const [stepIndex, step] of turn.data.steps.entries()) {
      const phase = flowPhases[step.phase];
      const item = document.createElement("li");
      item.className = "flow-step is-" + step.phase;
      item.dataset.phase = step.phase;
      item.id = "flow-step-" + (turnIndex + 1) + "-" + (stepIndex + 1);
      item.append(flowText("span", "flow-number", String(++number)));
      const body = document.createElement("div");
      body.className = "flow-body";
      const heading = document.createElement("div");
      heading.className = "flow-step-heading";
      heading.append(flowText("span", "flow-phase", phase[0]), flowText("h3", "", step.title));
      body.append(heading, flowText("p", "flow-reason", step.explanation));
      if (step.tool_name) body.append(flowText("p", "flow-tool", "工具：" + step.tool_name));
      else if (step.phase === "rag") body.append(flowText("p", "flow-tool", "模块：示例知识库检索 · 模拟"));
      const fields = document.createElement("dl");
      fields.className = "flow-data";
      addFlowField(fields, phase[1], step.input);
      addFlowField(fields, phase[2], step.output);
      body.append(fields);
      item.append(body);
      list.append(item);
    }
    section.append(list);
    if (turn.data.case.assumptions.length) {
      section.append(flowText("p", "flow-assumptions", "本例演示假设：" + turn.data.case.assumptions.join("；")));
    }
    section.append(renderCoverage(turn.data.coverage, turnIndex + 1, turnStart));
    host.append(section);
  }
  if (pendingGoal) {
    const pending = document.createElement("section");
    pending.className = "flow-pending";
    pending.append(flowText("p", "flow-user", "你：" + pendingGoal));
    pending.append(flowText("p", requestError ? "flow-error" : "flow-waiting",
      requestError || "正在等待模型生成处理过程；尚未发生下方任何模拟业务动作。"));
    host.append(pending);
  }
  document.getElementById("flow-count").textContent = number ? "已展开 " + number + " 步" : "处理过程";
}

function newDemoTopic() {
  if (demoBusy) return;
  demoHistory = [];
  demoTurns = [];
  pendingGoal = "";
  requestError = "";
  demoInput.value = "";
  demoInput.placeholder = "比如：帮我安排周末一天的活动……";
  demoStatus.textContent = "新话题：说出需求后，模型会模拟澄清与补充，一次展示完整流程。";
  for (const button of topicButtons) button.setAttribute("aria-pressed", "false");
  renderFlow();
}
for (const button of topicButtons) {
  button.addEventListener("click", () => {
    if (demoBusy) return;
    newDemoTopic();
    demoInput.value = demoGoals[button.dataset.demoTopic];
    button.setAttribute("aria-pressed", "true");
    demoStatus.textContent = "已填入示例需求，你可以修改后发送。";
    demoInput.focus();
  });
}
newTopicButton.addEventListener("click", () => {
  newDemoTopic();
  if (!demoBusy) demoInput.focus();
});

document.getElementById("mechanism-form").addEventListener("submit", async event => {
  event.preventDefault();
  const goal = demoInput.value.trim();
  if (demoBusy || !goal) return;
  demoBusy = true;
  demoButton.disabled = true;
  newTopicButton.disabled = true;
  pendingGoal = goal;
  requestError = "";
  demoStatus.textContent = "模型正在生成本次处理过程，完整返回后会按顺序展开。";
  renderFlow();
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 70000);
  try {
    const response = await fetch("/api/demo", {method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({goal, history: demoHistory}), signal: controller.signal});
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "生成失败，请稍后重试。");
    if (data.mode !== "model_generated_simulation" || data.needs_clarification === true
      || !Array.isArray(data.coverage) || data.coverage.length !== 12 || !data.case || !Array.isArray(data.case.assumptions)
      || !Array.isArray(data.steps) || !data.steps.length || data.steps.some(step => !flowPhases[step.phase]
        || typeof step.input !== "string" || typeof step.output !== "string")) throw new Error("返回的处理过程不完整。");
    demoTurns.push({goal, data});
    demoHistory.push({role: "user", content: goal}, {role: "assistant", content:
      (data.overview + "\n" + data.case.outcome + "\n以下为演示假设，不是用户实际资料：" + data.case.assumptions.join("；")).slice(0, 1500)});
    if (demoHistory.length > 6) demoHistory = demoHistory.slice(0, 2).concat(demoHistory.slice(-4));
    pendingGoal = "";
    demoInput.value = "";
    demoInput.placeholder = "可以修改需求，再生成一轮演示……";
    demoStatus.textContent = "整轮 " + data.steps.length + " 步已展开" + (data.clarification_simulated ? "，澄清与假设回复也已模拟" : "") + "；12项体系机制已逐一对照。";
    renderFlow();

  } catch (error) {
    requestError = (error.name === "AbortError" ? "请求超时，请稍后重试。" : error.message) + " 本次没有生成新结果。";
    demoStatus.textContent = requestError;
    renderFlow();
  } finally {
    clearTimeout(timeout);
    demoBusy = false;
    demoButton.disabled = false;
    newTopicButton.disabled = false;
  }
});
renderFlow();
