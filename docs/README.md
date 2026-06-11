# AI Play Game

通用型 AI 代玩游戏平台，采用「视觉感知为主 + 内存/日志辅助」混合架构。

## 文档阅读指南

| 你是… | 建议阅读 |
|-------|----------|
| **策划 / 产品设计** | 工作区唯一 Plan：`.cursor/plans/AI代玩游戏-策划框架.plan.md`（日常主入口，可用 Plans 白底视图） |
| **策划深读 / 评审** | [AI代玩游戏-策划设计案.md](./AI代玩游戏-策划设计案.md) 第 1–11 章（Preview 模式） |
| **开发 / Agent** | 策划详案 **附录 C** + 代码目录 `core/`、`games/`、`ui/` |

### 文档关系

- **唯一长期 Plan（策划框架）**：`.cursor/plans/AI代玩游戏-策划框架.plan.md` — 策划日常阅读入口，全面、策划语言
- **docs 策划详案**：第 1–11 章与 Plan 同步 + Agent 用的技术附录 C
- **同步规则**：架构/模块/交互变更 → Plan 与详案上篇同步；仅实现细节变更 → 可只改附录 C

---

## 架构

```
感知层 → 认知层 → 执行层
   ↑                    ↓
   └──── 编排控制层 ─────┘
```

- **感知**：窗口截图、场景检测、OCR、可选内存读取、状态融合
- **认知**：规则引擎、任务规划器、LLM 兜底、失败恢复
- **执行**：键鼠模拟、动作队列、干跑模式
- **控制**：WebSocket 实时推送、熔断、用户接管检测

## 快速开始

### 1. 安装 Python 依赖

```bash
cd e:\AI项目开发\cursor-AIPlayGame
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### 2. 启动引擎

```bash
python main.py
```

API 文档：http://127.0.0.1:8765/docs

### 3. 启动桌面控制台（可选）

```bash
cd ui
npm install
npm run electron:dev
```

## 添加新游戏

1. 复制 `games/_template/` 为 `games/<your_game>/`
2. 编辑 `profile.yaml`：窗口匹配、ROI、规则
3. 可选：编写 `adapter.py` 继承 `GenericAdapter`
4. 在 `games/repository.json` 注册

## 合规提示

- 默认禁用内存读取
- 在线竞技类游戏存在封号风险
- 建议仅用于单机/休闲场景
