import assert from "node:assert/strict";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import { dirname, resolve } from "node:path";
import React from "react";
import { renderToString } from "react-dom/server";
import { createServer } from "vite";

const __dirname = dirname(fileURLToPath(import.meta.url));
const projectRoot = resolve(__dirname, "..");

function createLocalStorage(initialValue = null) {
  const store = new Map();
  if (initialValue) {
    store.set("exam-review-auth", JSON.stringify(initialValue));
  }
  return {
    getItem: (key) => store.get(key) || null,
    setItem: (key, value) => store.set(key, String(value)),
    removeItem: (key) => store.delete(key),
  };
}

async function renderApp(auth = null) {
  const localStorage = createLocalStorage(auth);
  globalThis.localStorage = localStorage;
  globalThis.window = {
    location: { hash: "" },
    history: { replaceState: () => {} },
    setTimeout,
    localStorage,
  };

  const server = await createServer({
    root: projectRoot,
    configFile: false,
    appType: "custom",
    optimizeDeps: { noDiscovery: true },
    server: { middlewareMode: true },
  });
  try {
    const { default: App } = await server.ssrLoadModule("/src/App.jsx");
    return renderToString(React.createElement(App));
  } finally {
    await server.close();
  }
}

test("未登录时渲染登录页", async () => {
  const html = await renderApp();
  assert.match(html, /登录账号/);
  assert.match(html, /公考复习系统/);
});

test("已登录时渲染个人工作台", async () => {
  const html = await renderApp({
    token: "test-token",
    user: { username: "页面测试用户", email: "page-test@example.com" },
  });
  assert.match(html, /学习看板/);
  assert.match(html, /备考档案/);
  assert.match(html, /页面测试用户/);
  assert.match(html, /重新生成 AI 计划/);
  assert.match(html, /近期公告提醒/);
  assert.match(html, /问 AI 教练/);
});

test("已登录时可渲染关键业务导航", async () => {
  const html = await renderApp({
    token: "test-token",
    user: { username: "导航测试用户", email: "nav-test@example.com" },
  });
  assert.match(html, /岗位管理/);
  assert.match(html, /素材库/);
  assert.match(html, /模考复盘/);
  assert.match(html, /面试训练/);
  assert.match(html, /学习复盘/);
});
