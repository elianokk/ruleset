# 🎨 图标上传与订阅

[返回首页](../README.md)

复制下方链接即可订阅图标库。多数图标为 1024 × 1024 像素。

> [https://raw.githubusercontent.com/elianokk/ruleset/main/icons/icons.json](https://raw.githubusercontent.com/elianokk/ruleset/main/icons/icons.json)

将 PNG、JPG、JPEG、WebP、GIF 或 SVG 图片直接放在 `icons/` 下。上传后可直接使用图片链接。图标订阅和首页数量由维护者单独更新，每日规则构建会保留整个图标目录。子目录中的图片不计入订阅。

[图标索引](https://raw.githubusercontent.com/elianokk/ruleset/main/icons/icons.json) 的字段含义见下表。

| 字段 | 内容 |
| :---: | :---: |
| `name` | Ruleset Icons |
| `description` | 高清图标资源库，主要用于分享与学习交流，切勿用于商业用途。 |
| `author` | 当前 GitHub 账户名 |
| `repository` | 当前仓库的完整 HTTPS 链接 |
| `update_date` | 索引生成日期，UTC |
| `icons` | 图标名称、文件名与图片 URL |

例如，上传 `icons/YouTube.png` 后，下一次图标索引更新会生成名为 YouTube 的条目。

支持图标订阅的客户端可导入 JSON 清单。只需要一张图标时，复制该条目的 `url`。
