# AgentLab · 纯前端版

直接打开 `dist/index.html` 可浏览。按学习通「网站系统模拟发布教学」使用 Baby Web Server 2.7.2 发布。

1. 在 Baby Web Server 打开 Settings → General。
2. Listen on port 填 `8080`，Web Pages 选项目内的 `dist` 文件夹，Default Page 填 `index.html`。
3. 保存并点 Start，访问 http://127.0.0.1:8080/ 。演示结束点 Stop。

- 六个 HTML 页面共用一份 `dist/whale-girl.css`。
- `dist/site.js` 处理首页图片热区、资料筛选和三道自测题。
- 实验页用 JavaScript 逐步播放预设案例，并保留十二项机制对照。
- 图像与音频在 `dist/assets`，SVG 动画内嵌在认识 Agent 页和实验页。
