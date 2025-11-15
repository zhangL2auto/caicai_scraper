"""
东方财富用户帖子增量更新爬虫
自动检测已有数据，只爬取新增内容
"""

import requests
import json
import os
from datetime import datetime
import time
from pathlib import Path
import glob

class EastMoneyUpdateScraper:
    """东方财富帖子增量更新爬虫"""
    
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
        
        # 保存目录
        self.save_dir = f"user_{user_id}_all_posts"
        if not os.path.exists(self.save_dir):
            os.makedirs(self.save_dir)
        
        self.all_posts = []
        self.existing_post_ids = set()
        self.new_posts = []
    
    def load_existing_data(self):
        """加载已有的数据文件"""
        print("正在检查已有数据...")
        
        # 查找最新的JSON文件
        json_files = glob.glob(os.path.join(self.save_dir, "all_posts_*.json"))
        
        if not json_files:
            print("✓ 未找到历史数据，将进行全量爬取")
            return False
        
        # 选择最新的文件
        latest_file = max(json_files, key=os.path.getmtime)
        
        try:
            with open(latest_file, 'r', encoding='utf-8') as f:
                self.all_posts = json.load(f)
            
            # 提取所有已有的帖子ID
            for post in self.all_posts:
                post_id = post.get('帖子ID')
                if post_id:
                    self.existing_post_ids.add(post_id)
            
            print(f"✓ 加载历史数据: {latest_file}")
            print(f"✓ 已有帖子数: {len(self.all_posts)} 篇")
            
            # 显示最新帖子的时间
            if self.all_posts:
                latest_time = max(post.get('发布时间', '') for post in self.all_posts)
                print(f"✓ 最新帖子时间: {latest_time}")
            
            return True
            
        except Exception as e:
            print(f"✗ 加载历史数据失败: {e}")
            return False
    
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
            
            # 检查是否已存在
            if post_id in self.existing_post_ids:
                return None
            
            guba_info = post.get('post_guba', {})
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
    
    def scrape_new_posts(self, post_type=1, max_pages=50):
        """
        爬取新增帖子
        
        Args:
            post_type: 1=主贴, 2=回复
            max_pages: 最多检查的页数
        """
        type_name = "主贴" if post_type == 1 else "回复"
        print(f"\n检查新增{type_name}...")
        
        page_num = 1
        new_count = 0
        consecutive_no_new = 0
        
        while page_num <= max_pages:
            data, posts = self.get_posts_page(page_num, 100, post_type)
            
            if not posts:
                break
            
            page_has_new = False
            
            for post in posts:
                post_info = self.extract_post_info(post)
                if post_info:
                    self.new_posts.append(post_info)
                    self.existing_post_ids.add(post_info['帖子ID'])
                    new_count += 1
                    page_has_new = True
            
            if page_has_new:
                print(f"  第 {page_num} 页: 发现 {len([p for p in posts if self.extract_post_info(p)])} 条新内容")
                consecutive_no_new = 0
            else:
                consecutive_no_new += 1
                # 连续3页没有新内容，说明已经检查完所有新增
                if consecutive_no_new >= 3:
                    print(f"  连续 {consecutive_no_new} 页无新内容，停止检查")
                    break
            
            page_num += 1
            time.sleep(0.3)
        
        print(f"✓ {type_name}检查完成，发现 {new_count} 条新内容")
        return new_count
    
    def merge_and_save(self):
        """合并新旧数据并保存"""
        if not self.new_posts:
            print("\n没有新增内容，无需更新")
            return
        
        print(f"\n正在合并数据...")
        
        # 合并新旧数据
        all_data = self.all_posts + self.new_posts
        
        # 按时间排序（最新的在前）
        all_data.sort(key=lambda x: x.get('发布时间', ''), reverse=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # 保存为JSON
        json_file = os.path.join(self.save_dir, f"all_posts_{timestamp}.json")
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(all_data, f, ensure_ascii=False, indent=2)
        print(f"✓ JSON文件: {json_file}")
        
        # 保存为CSV
        try:
            import csv
            csv_file = os.path.join(self.save_dir, f"all_posts_{timestamp}.csv")
            if all_data:
                keys = all_data[0].keys()
                with open(csv_file, 'w', encoding='utf-8-sig', newline='') as f:
                    writer = csv.DictWriter(f, fieldnames=keys)
                    writer.writeheader()
                    writer.writerows(all_data)
                print(f"✓ CSV文件: {csv_file}")
        except Exception as e:
            print(f"⚠ CSV保存失败: {e}")
        
        # 保存为纯文本
        txt_file = os.path.join(self.save_dir, f"all_posts_{timestamp}.txt")
        with open(txt_file, 'w', encoding='utf-8') as f:
            f.write(f"用户 {self.user_id} 的所有帖子\n")
            f.write(f"更新时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"共 {len(all_data)} 篇内容（本次新增 {len(self.new_posts)} 篇）\n")
            f.write("=" * 100 + "\n\n")
            
            for i, post in enumerate(all_data, 1):
                f.write(f"【{i}】 [{post.get('类型', '')}] {post.get('标题', '无标题') or '(无标题)'}\n")
                f.write(f"发布时间: {post.get('发布时间', '')}\n")
                f.write(f"股吧: {post.get('股吧名称', '')} ({post.get('股吧代码', '')})\n")
                f.write(f"阅读: {post.get('阅读数', 0)} | 评论: {post.get('评论数', 0)} | 点赞: {post.get('点赞数', 0)}\n")
                f.write(f"链接: {post.get('帖子链接', '')}\n")
                f.write(f"内容: {post.get('内容预览', '')}\n")
                f.write("-" * 100 + "\n\n")
        
        print(f"✓ TXT文件: {txt_file}")
        
        # 保存更新日志
        self.save_update_log(timestamp)
        
        self.print_summary(all_data)
    
    def save_update_log(self, timestamp):
        """保存更新日志"""
        log_file = os.path.join(self.save_dir, "update_log.txt")
        
        with open(log_file, 'a', encoding='utf-8') as f:
            f.write(f"\n{'='*80}\n")
            f.write(f"更新时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"新增内容: {len(self.new_posts)} 篇\n")
            f.write(f"总内容数: {len(self.all_posts) + len(self.new_posts)} 篇\n")
            
            if self.new_posts:
                f.write(f"\n新增内容列表:\n")
                for i, post in enumerate(self.new_posts[:20], 1):  # 只记录前20条
                    f.write(f"  {i}. [{post.get('类型')}] {post.get('标题') or '(无标题)'} - {post.get('发布时间')}\n")
                if len(self.new_posts) > 20:
                    f.write(f"  ... 还有 {len(self.new_posts) - 20} 条\n")
            
            f.write(f"{'='*80}\n")
        
        print(f"✓ 更新日志: {log_file}")
    
    def print_summary(self, all_data):
        """打印统计摘要"""
        print("\n" + "=" * 80)
        print("更新完成统计")
        print("=" * 80)
        
        print(f"本次新增: {len(self.new_posts)} 篇")
        print(f"总内容数: {len(all_data)} 篇")
        
        if self.new_posts:
            main_posts = len([p for p in self.new_posts if p.get('类型') == '主贴'])
            replies = len([p for p in self.new_posts if p.get('类型') == '回复'])
            print(f"  - 新增主贴: {main_posts} 篇")
            print(f"  - 新增回复: {replies} 篇")
            
            # 新增内容的时间范围
            times = [p.get('发布时间', '') for p in self.new_posts if p.get('发布时间')]
            if times:
                print(f"新增时间范围: {min(times)} 至 {max(times)}")
        
        print("=" * 80)
    
    def run(self):
        """运行增量更新爬虫"""
        print("=" * 80)
        print(f"增量更新用户 {self.user_id} 的帖子")
        print(f"保存目录: {self.save_dir}")
        print("=" * 80 + "\n")
        
        # 加载已有数据
        has_existing = self.load_existing_data()
        
        if not has_existing:
            print("\n首次运行，建议使用 scraper_deep.py 进行全量爬取")
            print("是否继续进行全量爬取? (需要较长时间)")
            return
        
        # 检查新增主贴
        main_new = self.scrape_new_posts(post_type=1, max_pages=10)
        
        # 检查新增回复
        reply_new = self.scrape_new_posts(post_type=2, max_pages=20)
        
        # 合并并保存
        if self.new_posts:
            self.merge_and_save()
        else:
            print("\n✓ 没有发现新内容，数据已是最新！")


def main():
    user_id = "4490346040458668"
    scraper = EastMoneyUpdateScraper(user_id)
    scraper.run()


if __name__ == "__main__":
    main()
