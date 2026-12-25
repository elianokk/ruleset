# 🎨 图标上传与订阅

[返回首页](../README.md)

复制下方链接即可订阅图标库。多数图标为 1024 × 1024 像素。

> [https://raw.githubusercontent.com/elianokk/ruleset/main/icons/icons.json](https://raw.githubusercontent.com/elianokk/ruleset/main/icons/icons.json)

将 PNG、JPG、JPEG、WebP、GIF 或 SVG 图片直接放在 `icons/` 下。GitHub Actions 按文件名生成订阅条目，并用条目总数更新首页。子目录中的图片不计入。

[图标索引](https://raw.githubusercontent.com/elianokk/ruleset/main/icons/icons.json) 的字段含义见下表。

| 字段 | 内容 |
| :---: | :---: |
| `name` | Ruleset Icons |
| `description` | 高清图标资源库，主要用于分享与学习交流，切勿用于商业用途。 |
| `author` | 当前 GitHub 账户名 |
| `repository` | 当前仓库的完整 HTTPS 链接 |
| `update_date` | 索引生成日期，UTC |
| `icons` | 图标名称、文件名与图片 URL |

例如，上传 `icons/YouTube.png` 后，清单会增加名为 YouTube 的条目。构建工具从 `GITHUB_REPOSITORY` 读取账户名和仓库名，生成作者字段、仓库地址和图片链接。

支持图标订阅的客户端可导入 JSON 清单。只需要一张图标时，复制该条目的 `url`。
