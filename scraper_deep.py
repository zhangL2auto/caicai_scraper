"""
东方财富用户帖子完整爬虫 - 深度版本
尝试获取用户的所有历史帖子，包括很久以前的内容
"""

import requests
import json
import os
from datetime import datetime
import time
from bs4 import BeautifulSoup

class EastMoneyDeepScraper:
    """东方财富帖子深度爬虫"""
    
    def __init__(self, user_id):
        self.user_id = user_id
        self.api_url = "https://i.eastmoney.com/api/guba/postCenterList"
        
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'application/json, text/javascript, */*; q=0.01',
            'Referer': f'https://i.eastmoney.com/{user_id}',
            'X-Requested-With': 'XMLHttpRequest',
        }
        
        self.session = requests.Session()
        self.session.trust_env = False
        
        # 创建保存目录
        self.save_dir = f"user_{user_id}_all_posts"
        if not os.path.exists(self.save_dir):
            os.makedirs(self.save_dir)
        
        self.all_posts = []
        self.seen_post_ids = set()  # 用于去重
    
    def get_posts_page(self, page_num=1, page_size=100, post_type=1):
        """获取指定页的帖子列表"""
        params = {
            'uid': self.user_id,
            'pagenum': page_num,
            'pagesize': page_size,
            'type': post_type,
            'filterType': 0,
            'onlyYt': 0,
            'callbackParam': '',
            '_': int(time.time() * 1000)
        }
        
        try:
            response = self.session.get(self.api_url, headers=self.headers, params=params, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                if data.get('re'):
                    posts = data.get('result', [])
                    return data, posts
            return None, []
                
        except Exception as e:
            print(f"✗ 第 {page_num} 页出错: {e}")
            return None, []
    
    def extract_post_info(self, post):
        """提取帖子关键信息"""
        try:
            post_id = post.get('post_id')
            
            # 去重
            if post_id in self.seen_post_ids:
                return None
            self.seen_post_ids.add(post_id)
            
            guba_info = post.get('post_guba', {})
            
            # 判断是主贴还是回复
            is_reply = post.get('datatype', 0) != 0
            
            post_info = {
                '帖子ID': post_id,
                '类型': '回复' if is_reply else '主贴',
                '标题': post.get('post_title', ''),
                '发布时间': post.get('post_publish_time', ''),
                '阅读数': post.get('post_read_count', 0),
                '评论数': post.get('post_comment_count', 0),
                '点赞数': post.get('post_like_count', 0),
                'IP属地': post.get('post_ip', ''),
                '股吧名称': guba_info.get('stockbar_name', ''),
                '股吧代码': guba_info.get('stockbar_code', ''),
                '内容预览': post.get('post_content', '')[:300],
                '帖子链接': f"https://guba.eastmoney.com/news,{guba_info.get('stockbar_code', '')},{post_id}.html"
            }
            
            return post_info
        except Exception as e:
            print(f"提取帖子信息出错: {e}")
            return None
    
    def scrape_all_posts_aggressive(self, post_type=1, max_attempts=200):
        """
        激进式爬取 - 尝试爬取大量页面
        
        Args:
            post_type: 1=主贴, 2=回复
            max_attempts: 最多尝试的页数
        """
        type_name = "主贴" if post_type == 1 else "回复"
        print(f"\n开始爬取{type_name}（激进模式，最多尝试 {max_attempts} 页）...")
        
        page_num = 1
        consecutive_empty = 0
        posts_count = 0
        
        while page_num <= max_attempts:
            print(f"正在获取第 {page_num} 页...", end=' ')
            
            data, posts = self.get_posts_page(page_num, 100, post_type)
            
            if not posts or len(posts) == 0:
                consecutive_empty += 1
                print(f"空 (连续空页: {consecutive_empty})")
                
                # 连续5页为空则停止
                if consecutive_empty >= 5:
                    print(f"连续 {consecutive_empty} 页为空，停止爬取")
                    break
            else:
                consecutive_empty = 0
                valid_posts = 0
                
                for post in posts:
                    post_info = self.extract_post_info(post)
                    if post_info:
                        self.all_posts.append(post_info)
                        valid_posts += 1
                
                posts_count += valid_posts
                print(f"✓ 获取 {valid_posts} 篇新内容 (累计: {posts_count})")
            
            page_num += 1
            time.sleep(0.3)  # 减少延迟以加快速度
        
        print(f"✓ {type_name}爬取完成，共 {posts_count} 篇")
    
    def save_results(self):
        """保存结果到文件"""
        if not self.all_posts:
            print("没有数据可保存")
            return
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # 按时间排序（最新的在前）
        self.all_posts.sort(key=lambda x: x.get('发布时间', ''), reverse=True)
        
        # 保存为JSON
        json_file = os.path.join(self.save_dir, f"all_posts_{timestamp}.json")
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(self.all_posts, f, ensure_ascii=False, indent=2)
        print(f"✓ JSON文件: {json_file}")
        
        # 保存为CSV
        try:
            import csv
            csv_file = os.path.join(self.save_dir, f"all_posts_{timestamp}.csv")
            keys = self.all_posts[0].keys()
            with open(csv_file, 'w', encoding='utf-8-sig', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=keys)
                writer.writeheader()
                writer.writerows(self.all_posts)
            print(f"✓ CSV文件: {csv_file}")
        except Exception as e:
            print(f"⚠ CSV保存失败: {e}")
        
        # 保存为纯文本
        txt_file = os.path.join(self.save_dir, f"all_posts_{timestamp}.txt")
        with open(txt_file, 'w', encoding='utf-8') as f:
            f.write(f"用户 {self.user_id} 的所有帖子\n")
            f.write(f"爬取时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"共 {len(self.all_posts)} 篇内容\n")
            f.write("=" * 100 + "\n\n")
            
            for i, post in enumerate(self.all_posts, 1):
                f.write(f"【{i}】 [{post.get('类型', '')}] {post.get('标题', '无标题') or '(无标题)'}\n")
                f.write(f"发布时间: {post.get('发布时间', '')}\n")
                f.write(f"股吧: {post.get('股吧名称', '')} ({post.get('股吧代码', '')})\n")
                f.write(f"阅读: {post.get('阅读数', 0)} | 评论: {post.get('评论数', 0)} | 点赞: {post.get('点赞数', 0)}\n")
                f.write(f"链接: {post.get('帖子链接', '')}\n")
                f.write(f"内容: {post.get('内容预览', '')}\n")
                f.write("-" * 100 + "\n\n")
        
        print(f"✓ TXT文件: {txt_file}")
        
        self.print_summary()
    
    def print_summary(self):
        """打印统计摘要"""
        if not self.all_posts:
            return
        
        print("\n" + "=" * 80)
        print("统计摘要")
        print("=" * 80)
        
        total = len(self.all_posts)
        main_posts = len([p for p in self.all_posts if p.get('类型') == '主贴'])
        replies = len([p for p in self.all_posts if p.get('类型') == '回复'])
        
        total_likes = sum(post.get('点赞数', 0) for post in self.all_posts)
        total_comments = sum(post.get('评论数', 0) for post in self.all_posts)
        
        print(f"总内容数: {total} 篇")
        print(f"  - 主贴: {main_posts} 篇")
        print(f"  - 回复: {replies} 篇")
        print(f"总点赞数: {total_likes:,}")
        print(f"总评论数: {total_comments:,}")
        
        # 时间范围
        if self.all_posts:
            times = [p.get('发布时间', '') for p in self.all_posts if p.get('发布时间')]
            if times:
                print(f"时间范围: {min(times)} 至 {max(times)}")
        
        # 活跃股吧
        guba_count = {}
        for post in self.all_posts:
            guba = post.get('股吧名称', '')
            if guba:
                guba_count[guba] = guba_count.get(guba, 0) + 1
        
        if guba_count:
            print(f"\n最活跃的股吧（前5）:")
            for guba, count in sorted(guba_count.items(), key=lambda x: x[1], reverse=True)[:5]:
                print(f"  {guba}: {count} 篇")
        
        print("=" * 80)
    
    def run(self):
        """运行深度爬虫"""
        print("=" * 80)
        print(f"深度爬取用户 {self.user_id} 的所有历史帖子")
        print(f"保存目录: {self.save_dir}")
        print("=" * 80)
        
        # 爬取主贴
        self.scrape_all_posts_aggressive(post_type=1, max_attempts=200)
        
        # 爬取回复
        self.scrape_all_posts_aggressive(post_type=2, max_attempts=200)
        
        # 保存结果
        print(f"\n{'='*80}")
        print(f"爬取完成！共获取 {len(self.all_posts)} 篇内容")
        print(f"{'='*80}\n")
        
        if self.all_posts:
            self.save_results()
        else:
            print("⚠ 没有获取到任何内容")


def main():
    user_id = "4490346040458668"
    scraper = EastMoneyDeepScraper(user_id)
    scraper.run()


if __name__ == "__main__":
    main()
