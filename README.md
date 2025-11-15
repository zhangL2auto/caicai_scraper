# 东方财富用户帖子爬虫工具

## 文件说明

### 1. get.py
基础网页下载工具，用于下载单个网页内容。

**使用方法：**
```powershell
python get.py
```

### 2. scraper_deep.py
**深度全量爬虫** - 首次使用，爬取用户所有历史帖子

**功能：**
- 爬取指定用户的所有主贴和回复
- 自动翻页，直到获取所有历史数据
- 保存为JSON、CSV、TXT三种格式
- 生成详细统计报告

**使用方法：**
```powershell
python scraper_deep.py
```

**输出文件：**
- `all_posts_YYYYMMDD_HHMMSS.json` - JSON格式数据
- `all_posts_YYYYMMDD_HHMMSS.csv` - CSV格式（可用Excel打开）
- `all_posts_YYYYMMDD_HHMMSS.txt` - 纯文本格式（易读）

### 3. scraper_update.py
**增量更新爬虫** - 日常使用，只爬取新增内容

**功能：**
- 自动读取上次保存的数据
- 只爬取新增的帖子（避免重复）
- 合并新旧数据并保存
- 生成更新日志

**使用方法：**
```powershell
python scraper_update.py
```

或直接双击运行：
```
更新帖子.bat
```

**特点：**
- 快速：只检查前几页的新内容
- 智能：自动去重，避免重复数据
- 便捷：保留所有历史更新记录

## 使用流程

### 首次使用
1. 运行 `scraper_deep.py` 进行全量爬取
2. 等待爬取完成（约1-2分钟）
3. 查看 `user_*_all_posts` 目录下的结果文件

### 日常更新
1. 运行 `scraper_update.py` 或双击 `更新帖子.bat`
2. 程序自动检查新内容
3. 如有新内容，自动合并并保存

## 输出目录

所有数据保存在：`user_4490346040458668_all_posts/`

包含：
- 数据文件（JSON/CSV/TXT）
- 更新日志（update_log.txt）

## 依赖安装

```powershell
pip install requests beautifulsoup4
```
