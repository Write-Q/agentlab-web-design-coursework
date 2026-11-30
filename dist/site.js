"use strict";

// 一张图的三个区域分别链接到不同页面；按实际显示宽度缩放原始坐标。
function setupImageMap() {
  const image = document.querySelector('img[usemap="#learning-map"]');
  if (!image) return;
  const areas = document.querySelectorAll('#learning-map area');
  function resizeAreas() {
    if (!image.naturalWidth) return;
    const ratio = image.clientWidth / image.naturalWidth;
    for (const area of areas) {
      area.coords = area.dataset.coords.split(',').map(n => Math.round(Number(n) * ratio)).join(',');
    }
  }
  image.addEventListener('load', resizeAreas);
  window.addEventListener('resize', resizeAreas);
  if (image.complete && image.naturalWidth) resizeAreas();
}

// 资料页：只在关键词和分类同时匹配时显示条目。
function setupResourceFilter() {
  const input = document.getElementById('resource-search');
  if (!input) return;
  const cards = document.querySelectorAll('[data-resource-category]');
  const buttons = document.querySelectorAll('[data-resource-filter]');
  let category = 'all';
  function showResources() {
    const keyword = input.value.trim().toLowerCase();
    let count = 0;
    for (const card of cards) {
      const matches = (category === 'all' || card.dataset.resourceCategory === category)
        && card.dataset.resourceText.toLowerCase().includes(keyword);
      card.hidden = !matches;
      if (matches) count++;
    }
    for (const group of document.querySelectorAll('[data-resource-group]')) {
      group.hidden = [...group.querySelectorAll('[data-resource-category]')].every(card => card.hidden);
    }
    document.getElementById('resource-count').textContent = '找到 ' + count + ' 项资源';
    document.getElementById('resource-empty').hidden = count !== 0;
  }
  input.addEventListener('input', showResources);
  for (const button of buttons) {
    button.addEventListener('click', () => {
      category = button.dataset.resourceFilter;
      for (const item of buttons) item.setAttribute('aria-pressed', String(item === button));
      showResources();
    });
  }
  showResources();
}

// 实验页：用当前下标控制案例显示哪一步。
function setupCasePlayer() {
  const list = document.getElementById('case-steps');
  if (!list) return;
  const steps = [...list.children];
  const progress = document.getElementById('case-progress');
  const controls = document.getElementById('case-controls');
  const back = document.getElementById('case-back');
  const next = document.getElementById('case-next');
  let current = 0;

  function showStep() {
    steps.forEach((step, index) => { step.hidden = index !== current; });
    progress.textContent = '第 ' + (current + 1) + ' / ' + steps.length + ' 步';
    back.disabled = current === 0;
    next.textContent = current === steps.length - 1 ? '重新开始' : '下一步';
  }

  back.addEventListener('click', () => {
    current--;
    showStep();
    if (current === 0) next.focus();
  });
  next.addEventListener('click', () => {
    current = (current + 1) % steps.length;
    showStep();
  });
  list.parentElement.classList.add('is-playing');
  showStep();
  progress.hidden = false;
  controls.hidden = false;
}

// 实验页：收集选择、逐题比较，再显示得分与解释。
function setupQuiz() {
  const form = document.getElementById('quiz-form');
  if (!form) return;
  const correct = [1, 0, 1];
  const explanations = [
    '真实系统中的工具请求由外部程序执行，发出请求不等于执行成功。',
    '偏好可以作为记忆，工具状态要依据当前调用的结果。',
    '流程、工具请求、资料片段与业务结果均为预设的教学示例。'
  ];
  form.addEventListener('submit', event => {
    event.preventDefault();
    const result = document.getElementById('quiz-result');
    const answers = [];
    for (let i = 0; i < correct.length; i++) {
      const selected = form.querySelector('input[name="q' + i + '"]:checked');
      if (!selected) { result.textContent = '请完成全部题目。'; return; }
      answers.push(Number(selected.value));
    }
    let score = 0;
    for (let i = 0; i < correct.length; i++) if (answers[i] === correct[i]) score++;
    result.replaceChildren();
    const heading = document.createElement('h3');
    heading.textContent = '答对 ' + score + ' / 3 题';
    result.append(heading);
    for (let i = 0; i < correct.length; i++) {
      const paragraph = document.createElement('p');
      paragraph.textContent = (answers[i] === correct[i] ? '✓' : '再想想') + ' 第' + (i + 1) + '题：' + explanations[i];
      result.append(paragraph);
    }
  });
}
setupImageMap();
setupResourceFilter();
setupCasePlayer();
setupQuiz();
