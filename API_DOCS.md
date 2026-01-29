# Doc2Txt API 文档

本文档描述了 Doc2Txt 服务的 API 接口。

## 基础信息

- **Base URL**: `http://localhost:8000`
- **交互式文档**: 访问 `http://localhost:8000/docs` 查看 Swagger UI。

## 接口列表

### 1. 上传文件

上传文件进行文本提取处理。

- **URL**: `/upload`
- **Method**: `POST`
- **Content-Type**: `multipart/form-data`

**参数**:

| 参数名 | 类型 | 必选 | 描述 |
| :--- | :--- | :--- | :--- |
| `file` | File | 是 | 要上传的文件。支持 `.docx`, `.pdf`, `.xlsx` 格式。 |

**响应示例**:

```json
{
  "id": 1,
  "filename": "example.docx",
  "status": "pending"
}
```

### 2. 获取文件列表

获取所有已上传文件的列表及其当前状态。

- **URL**: `/files`
- **Method**: `GET`

**响应示例**:

```json
[
  {
    "id": 1,
    "filename": "example.docx",
    "upload_time": "2023-10-27T10:00:00",
    "status": "completed",
    "result_path": "results/1.txt",
    "error_message": null
  },
  {
    "id": 2,
    "filename": "test.pdf",
    "upload_time": "2023-10-27T10:05:00",
    "status": "processing",
    "result_path": null,
    "error_message": null
  }
]
```

### 3. 查看文件状态

根据文件 ID 获取单个文件的详细状态。

- **URL**: `/files/{file_id}`
- **Method**: `GET`

**参数**:

| 参数名 | 位置 | 必选 | 描述 |
| :--- | :--- | :--- | :--- |
| `file_id` | Path | 是 | 文件的唯一 ID |

**响应示例**:

```json
{
  "id": 1,
  "filename": "example.docx",
  "upload_time": "2023-10-27T10:00:00",
  "status": "completed",
  "result_path": "results/1.txt",
  "error_message": null
}
```

### 4. 下载结果

下载处理完成的文本文件。

- **URL**: `/download/{file_id}`
- **Method**: `GET`

**参数**:

| 参数名 | 位置 | 必选 | 描述 |
| :--- | :--- | :--- | :--- |
| `file_id` | Path | 是 | 文件的唯一 ID |

**响应**:

- 成功：返回 `.txt` 文件流。
- 失败：
    - 404: 文件未找到
    - 400: 文件尚未处理完成
