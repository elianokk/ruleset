# 🎨 图标上传与订阅

[返回首页](../README.md)

图标均为1024px × 1024px的高清图标，订阅链接为：

> [https://raw.githubusercontent.com/elianokk/ruleset/main/icons/icons.json](https://raw.githubusercontent.com/elianokk/ruleset/main/icons/icons.json)

图片直接上传到 `icons/`。Actions 扫描 PNG、JPG、JPEG、WebP、GIF、SVG，按文件名生成图标条目；无需品牌目录或登记表。

[图标索引](https://raw.githubusercontent.com/elianokk/ruleset/main/icons/icons.json) 中保留以下字段：

| 字段 | 内容 |
| :---: | :---: |
| `name` | Ruleset Icons |
| `description` | 高清图标资源库，主要用于分享与学习交流，切勿用于商业用途。 |
| `author` | 当前 GitHub 账户名 |
| `repository` | 当前仓库的完整 HTTPS 链接 |
| `update_date` | 索引生成日期，UTC |
| `icons` | 图标名称、文件名与图片 URL |

例如 `icons/OpenAI.png` 自动生成名为 OpenAI 的条目。构建从 `GITHUB_REPOSITORY` 读取当前账户名和仓库名，拼成订阅链接、每张图标的图片链接及仓库链接；作者取账户名。改名后，下次构建自动更新。

图标 URL 可供客户端使用；JSON 索引是本仓库统一清单，具体导入入口按客户端要求选择。
