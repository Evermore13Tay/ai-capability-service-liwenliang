# AI Capability Service - Li Wenliang

一个最小独立后端服务，用于统一调用模型能力。

## Features

- `POST /v1/capabilities/run`
- 已实现 `text_summary`
- 支持 `SiliconFlow` 真模型调用
- 未配置 API Key 时自动回退到本地 mock，总能本地运行
- 统一成功/失败响应结构
- 请求日志与 `elapsed_ms`
- `pytest` 最小测试

## Tech Stack

- Python 3.11+
- FastAPI
- httpx
- pytest

## Quick Start

### 1. 安装依赖

```powershell
cd D:\TEST_AI
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e .[dev]
```

### 2. 配置环境变量

```powershell
Copy-Item .env.example .env
```

`.env` 示例：

```env
APP_ENV=dev
LOG_LEVEL=INFO
CAPABILITY_PROVIDER=auto
SILICONFLOW_API_KEY=your-siliconflow-key
SILICONFLOW_MODEL=Pro/zai-org/GLM-5
SILICONFLOW_BASE_URL=https://api.siliconflow.cn/v1
REQUEST_TIMEOUT_SECONDS=60
```

说明：

- `CAPABILITY_PROVIDER=auto`：有 `SILICONFLOW_API_KEY` 就走真模型，否则走本地 mock
- `CAPABILITY_PROVIDER=siliconflow`：强制走 SiliconFlow
- `CAPABILITY_PROVIDER=mock`：强制走本地 mock

### 3. 启动服务

```powershell
uvicorn main:app --host 0.0.0.0 --port 8000
```

服务启动后：

- Health Check: `GET http://127.0.0.1:8000/healthz`
- Main API: `POST http://127.0.0.1:8000/v1/capabilities/run`

## Example curl

```bash
curl -X POST "http://127.0.0.1:8000/v1/capabilities/run" \
  -H "Content-Type: application/json" \
  -d '{
    "capability": "text_summary",
    "input": {
      "text": "Long text content that should be summarized into a concise result.",
      "max_length": 120
    },
    "request_id": "demo-request-001"
  }'
```

## Run Tests

```powershell
pytest
```

## Implementation Notes

- 输入参数使用 `Pydantic` 校验
- 错误统一映射为题目要求的结构
- `request_id` 未传入时自动生成
- `elapsed_ms` 在响应中返回并写入日志
- 对 SiliconFlow 上游错误做了包装，避免直接暴露底层异常

## Git Init And Submission

### 初始化本地仓库

```powershell
git init
git add .
git commit -m "feat: implement capability service assignment"
```

### 关联远程仓库

```powershell
git remote add origin https://github.com/<your-github-username>/ai-capability-service-liwenliang.git
git branch -M main
git push -u origin main
```

### 添加协作者

在 GitHub 仓库设置里添加协作者：`@IslandDancerJL`

### 打包 zip

```powershell
git archive --format=zip --output ..\ai-capability-service-liwenliang.zip HEAD
```

提交时发送：

- GitHub 仓库链接
- `ai-capability-service-liwenliang.zip`
