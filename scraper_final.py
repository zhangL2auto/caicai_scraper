"""
东方财富用户帖子完整爬虫
基于API: https://i.eastmoney.com/api/guba/postCenterList
"""

import requests
import json
import os
from datetime import datetime
import time
from bs4 import BeautifulSoup

class EastMoneyPostScraper:
    """东方财富帖子爬虫"""
    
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
        self.save_dir = f"user_{user_id}_posts"
        if not os.path.exists(self.save_dir):
            os.makedirs(self.save_dir)
        
        self.all_posts = []
    
    def get_posts_page(self, page_num=1, page_size=80, post_type=1):
        """
        获取指定页的帖子列表
        
        Args:
            page_num: 页码
            page_size: 每页数量（调大以减少请求次数）
            post_type: 1=主贴, 2=回复, 0=全部
        
        Returns:
            dict: 帖子数据
        """
        params = {
            'uid': self.user_id,
            'pagenum': page_num,
            'pagesize': page_size,
            'type': post_type,  # 1=主贴, 2=回复, 0=全部
            'filterType': 0,
            'onlyYt': 0,
            'callbackParam': '',
            '_': int(time.time() * 1000)  # 时间戳
        }
        
        try:
            print(f"正在获取第 {page_num} 页...")
            response = self.session.get(self.api_url, headers=self.headers, params=params, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                if data.get('re'):
                    posts = data.get('result', [])
                    print(f"✓ 第 {page_num} 页获取成功，共 {len(posts)} 篇帖子")
                    return data
                else:
                    print(f"✗ 第 {page_num} 页返回失败")
                    return None
            else:
                print(f"✗ 第 {page_num} 页请求失败: {response.status_code}")
                return None
                
        except Exception as e:
            print(f"✗ 第 {page_num} 页出错: {e}")
            return None
    
    def get_post_detail(self, post_id, stockbar_code):
        """
        获取帖子详细内容
        
        Args:
            post_id: 帖子ID
            stockbar_code: 股吧代码
        """
        try:
            # 帖子详情URL
            detail_url = f"https://guba.eastmoney.com/news,{stockbar_code},{post_id}.html"
            
            response = self.session.get(detail_url, headers=self.headers, timeout=30)
            response.encoding = response.apparent_encoding
            
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'html.parser')
                
                # 提取帖子内容
                content_div = soup.find('div', class_='stockcodec')
                content = content_div.get_text(strip=True) if content_div else ""
                
                return {
                    'url': detail_url,
                    'content': content,
                    'html': response.text
                }
            
            return None
            
        except Exception as e:
            print(f"获取帖子详情失败: {e}")
            return None
    
    def extract_post_info(self, post):
        """
        提取帖子关键信息
        
        Args:
            post: 帖子原始数据
        
        Returns:
            dict: 整理后的帖子信息
        """
        try:
            guba_info = post.get('post_guba', {})
            
            post_info = {
                '帖子ID': post.get('post_id'),
                '标题': post.get('post_title', ''),
                '发布时间': post.get('post_publish_time', ''),
                '阅读数': post.get('post_read_count', 0),
                '评论数': post.get('post_comment_count', 0),
                '点赞数': post.get('post_like_count', 0),
                'IP属地': post.get('post_ip', ''),
                '股吧名称': guba_info.get('stockbar_name', ''),
                '股吧代码': guba_info.get('stockbar_code', ''),
                '帖子类型': '主贴' if post.get('post_type') == 0 else '其他',
                '内容预览': post.get('post_content', '')[:200],
                '帖子链接': f"https://guba.eastmoney.com/news,{guba_info.get('stockbar_code', '')},{post.get('post_id')}.html"
            }
            
            return post_info
        except Exception as e:
            print(f"提取帖子信息出错: {e}")
            return {}
    
    def scrape_all_posts(self, max_pages=None, page_size=80, post_type=1):
        """
        爬取所有帖子
        
        Args:
            max_pages: 最大页数，None表示爬取所有
            page_size: 每页数量
            post_type: 1=主贴, 2=回复, 0=全部
        """
        page_num = 1
        consecutive_empty = 0  # 连续空页计数
        
        while True:
            if max_pages and page_num > max_pages:
                print(f"\n已达到最大页数限制: {max_pages}")
                break
            
            # 获取当前页数据
            data = self.get_posts_page(page_num, page_size, post_type)
            
            if not data:
                consecutive_empty += 1
                if consecutive_empty >= 3:  # 连续3次失败则停止
                    print(f"\n连续3次请求失败，爬取结束")
                    break
                print(f"  重试中...")
                time.sleep(2)
                continue
            
            consecutive_empty = 0  # 重置计数
            posts = data.get('result', [])
            
            if not posts or len(posts) == 0:
                print(f"\n第 {page_num} 页没有数据，爬取结束")
                break
            
            # 提取并保存帖子信息
            for post in posts:
                post_info = self.extract_post_info(post)
                if post_info:
                    self.all_posts.append(post_info)
            
            # 检查是否还有下一页
            # 如果返回的帖子数少于请求的数量，说明已经是最后一页
            if len(posts) < page_size:
                print(f"\n已爬取所有帖子，共 {page_num} 页")
                break
            
            # 检查API返回的hasmore字段
            has_more = data.get('hasmore', True)
            if not has_more:
                print(f"\nAPI指示无更多数据，共 {page_num} 页")
                break
            
            page_num += 1
            
            # 礼貌延迟，避免请求过快
            time.sleep(0.5)
        
        print(f"\n✓ 爬取完成！共获取 {len(self.all_posts)} 篇帖子")
    
    def save_results(self):
        """保存结果到文件"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # 保存为JSON
        json_file = os.path.join(self.save_dir, f"posts_{timestamp}.json")
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(self.all_posts, f, ensure_ascii=False, indent=2)
        print(f"✓ JSON文件已保存: {json_file}")
        
        # 保存为CSV (易于Excel打开)
        try:
            import csv
            csv_file = os.path.join(self.save_dir, f"posts_{timestamp}.csv")
            if self.all_posts:
                keys = self.all_posts[0].keys()
                with open(csv_file, 'w', encoding='utf-8-sig', newline='') as f:
                    writer = csv.DictWriter(f, fieldnames=keys)
                    writer.writeheader()
                    writer.writerows(self.all_posts)
                print(f"✓ CSV文件已保存: {csv_file}")
        except Exception as e:
            print(f"⚠ CSV保存失败: {e}")
        
        # 保存为纯文本（易于阅读）
        txt_file = os.path.join(self.save_dir, f"posts_{timestamp}.txt")
        with open(txt_file, 'w', encoding='utf-8') as f:
            f.write(f"用户 {self.user_id} 的帖子列表\n")
            f.write(f"爬取时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"共 {len(self.all_posts)} 篇帖子\n")
            f.write("=" * 100 + "\n\n")
            
            for i, post in enumerate(self.all_posts, 1):
                f.write(f"【{i}】 {post.get('标题', '无标题')}\n")
                f.write(f"发布时间: {post.get('发布时间', '')}\n")
                f.write(f"股吧: {post.get('股吧名称', '')} ({post.get('股吧代码', '')})\n")
                f.write(f"阅读: {post.get('阅读数', 0)} | 评论: {post.get('评论数', 0)} | 点赞: {post.get('点赞数', 0)}\n")
                f.write(f"链接: {post.get('帖子链接', '')}\n")
                f.write(f"内容预览: {post.get('内容预览', '')}\n")
                f.write("-" * 100 + "\n\n")
        
        print(f"✓ TXT文件已保存: {txt_file}")
        
        # 生成摘要
        self.print_summary()
    
    def print_summary(self):
        """打印摘要统计"""
        if not self.all_posts:
            return
        
        print("\n" + "=" * 80)
        print("爬取摘要统计")
        print("=" * 80)
        
        total_posts = len(self.all_posts)
        total_reads = sum(post.get('阅读数', 0) for post in self.all_posts)
        total_comments = sum(post.get('评论数', 0) for post in self.all_posts)
        total_likes = sum(post.get('点赞数', 0) for post in self.all_posts)
        
        print(f"帖子总数: {total_posts}")
        print(f"总阅读数: {total_reads:,}")
        print(f"总评论数: {total_comments:,}")
        print(f"总点赞数: {total_likes:,}")
        print(f"平均阅读: {total_reads // total_posts if total_posts > 0 else 0}")
        
        # 最热门的帖子
        if self.all_posts:
            hot_post = max(self.all_posts, key=lambda x: x.get('阅读数', 0))
            print(f"\n最热门帖子:")
            print(f"  标题: {hot_post.get('标题', '')}")
            print(f"  阅读: {hot_post.get('阅读数', 0):,}")
            print(f"  链接: {hot_post.get('帖子链接', '')}")
        
        print("=" * 80)
    
    def run(self, max_pages=None, include_replies=False):
        """
        运行爬虫
        
        Args:
            max_pages: 最大页数，None表示爬取所有
            include_replies: 是否同时爬取回复（会增加爬取时间）
        """
        print("=" * 80)
        print(f"开始爬取用户 {self.user_id} 的帖子")
        print(f"保存目录: {self.save_dir}")
        print("=" * 80 + "\n")
        
        # 爬取主贴
        print("【1/2】爬取主贴...")
        self.scrape_all_posts(max_pages=max_pages, post_type=1)
        
        # 可选：爬取回复
        if include_replies:
            print("\n【2/2】爬取回复...")
            before_count = len(self.all_posts)
            self.scrape_all_posts(max_pages=max_pages, post_type=2)
            replies_count = len(self.all_posts) - before_count
            print(f"✓ 额外获取 {replies_count} 条回复")
        else:
            print("\n【2/2】跳过回复爬取（如需爬取回复，请设置 include_replies=True）")
        
        # 保存结果
        if self.all_posts:
            self.save_results()
        else:
            print("\n⚠ 没有获取到任何帖子")


def main():
    # 用户ID
    user_id = "4490346040458668"
    
    # 创建爬虫实例
    scraper = EastMoneyPostScraper(user_id)
    
    # 运行爬虫
    # max_pages=None 表示爬取所有页，可以设置数字限制页数
    # include_replies=True 会同时爬取用户的回复（更全面但更慢）
    # include_replies=False 只爬取主贴（更快）
    scraper.run(max_pages=None, include_replies=True)


if __name__ == "__main__":
    main()
