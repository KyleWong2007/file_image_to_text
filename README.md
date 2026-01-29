# 文件转文本工具 (File to Text Converter)

这是一个基于Dify AI平台的文档转文本工具，支持将PDF、Word文档和Excel表格转换为纯文本格式。该工具能够提取文档中的文本内容，并通过AI技术识别和描述图片内容。

## 功能特性

- 支持多种文件格式：PDF、DOCX、XLSX
- 智能识别文档中的图片并生成描述
- 提供Web界面和API接口
- 支持异步处理大文件
- 文件状态跟踪

## 技术栈

- Python 3.8+
- FastAPI
- SQLAlchemy
- Dify AI API
- PyMuPDF (for PDF processing)
- python-docx (for Word documents)
- openpyxl (for Excel files)

## 环境要求

- Python 3.8+
- Dify API账户（免费）

## 安装与部署

### 1. 克隆项目

```bash
git clone <your-repo-url>
cd fileImg2txt
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 配置环境变量

在运行应用前，需要配置Dify API密钥。请创建 `.env` 文件或设置系统环境变量：

```bash
export DIFY_API_KEY="your_dify_api_key_here"
```

或者在项目根目录创建 `.env` 文件：
```
DIFY_API_KEY=your_dify_api_key_here
```

### 4. 启动应用

```bash
python main.py
```

或者使用启动脚本：
```bash
chmod +x start.sh
./start.sh
```

应用将在 `http://localhost:8000` 上运行。

## API 接口

- `POST /upload`: 上传文件进行处理
- `GET /files`: 获取文件列表
- `GET /files/{file_id}`: 查看文件处理状态
- `GET /download/{file_id}`: 下载处理后的文本文件

## 使用方法

1. 访问 `http://localhost:8000` 打开Web界面
2. 选择要转换的文件（支持PDF、DOCX、XLSX格式）
3. 等待处理完成
4. 下载转换后的文本文件

## Docker 部署

如果要使用Docker部署：

```bash
docker build -t file-img2txt .
docker run -p 8000:8000 -e DIFY_API_KEY="your_dify_api_key_here" file-img2txt
```

## 注意事项

- 请确保你的Dify API密钥具有文件上传和工作流执行权限
- 图片处理功能依赖于Dify AI模型，处理时间可能会稍长
- 建议对大文件进行预处理以提高性能

## 贡献

欢迎提交Issue和Pull Request来改进此项目。

## 许可证

[MIT License]