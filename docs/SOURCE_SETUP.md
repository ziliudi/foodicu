# FOODICU 信息源配置

FOODICU 面向中文用户，当前只将微博、抖音、传统新闻网站、知乎纳入信息来源范围。小红书、哔哩哔哩、微信公众号、快手明确排除。

## 当前自动采集源

中国新闻网官方 RSS 目录公开列出了以下频道：
- 生活：https://www.chinanews.com.cn/rss/life.xml
- 社会：https://www.chinanews.com.cn/rss/society.xml
- 健康：https://www.chinanews.com.cn/rss/jk.xml
- 即时新闻：https://www.chinanews.com.cn/rss/scroll-news.xml
- 要闻导读：https://www.chinanews.com.cn/rss/importnews.xml
- 国内新闻：https://www.chinanews.com.cn/rss/china.xml

采集器仅保留命中中文食品安全关键词的标题和摘要，不会把整条综合新闻流全部塞入数据库。

中国食品安全网是专业中文媒体，但当前 GitHub Actions 运行环境无法验证其 robots.txt，因此暂时停用。采集器采用 fail-closed：无法验证许可时跳过，不绕过限制。

微博、抖音和知乎待官方/授权 API 或合规数据服务接入。抖音只允许文字元数据和事件线索，不采集、下载、保存、归档、播放、解析、截图、转码或 OCR 视频。

## 保存范围

只保存标题、来源、原始 URL、发布时间、首次发现时间、短摘要、证据类型、主题标签和事件 ID。新记录默认标记为 unverified。不会镜像全文或保存媒体文件。

## 证据分类

- eyewitness_or_user_claim：社交平台用户线索，不等于事实确认。
- newsroom_report：传统媒体报道。
- expert_or_community_analysis：知乎分析，与新闻事实分开。

## 运行与测试

    python -m pip install -r requirements.txt
    python -m unittest discover -s tests -v
    python scripts/collect.py
