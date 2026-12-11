# 图标上传与订阅

[返回首页](../README.md)

图片直接上传到 `icons/`。Actions 扫描 PNG、JPG、JPEG、WebP、GIF、SVG，按文件名生成图标条目；无需品牌目录或登记表。

[图标索引](https://raw.githubusercontent.com/elianokk/ruleset/main/icons/icons.json) 中保留以下字段：

| 字段 | 内容 |
| --- | --- |
| `name` | Ruleset Icons |
| `description` | 高清图标资源库，主要用于分享与学习交流，切勿用于商业用途。 |
| `author` | 当前 GitHub 账户名 |
| `repository` | 当前仓库的完整 HTTPS 链接 |
| `update_date` | 索引生成日期，UTC |
| `icons` | 图标名称、文件名与图片 URL |

例如 `icons/OpenAI.png` 自动生成名为 OpenAI 的条目。账户或仓库改名后，下一次构建使用当前 `GITHUB_REPOSITORY` 更新作者、仓库及订阅地址。

图标 URL 可供客户端使用；JSON 索引是本仓库统一清单，具体导入入口按客户端要求选择。
